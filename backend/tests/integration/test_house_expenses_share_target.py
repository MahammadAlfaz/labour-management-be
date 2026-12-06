import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token, create_refresh_token
from app.main import app
from app.modules.admins.repository import AdminRepository

FAKE_JPEG = b"\xff\xd8\xff\xe0fake jpeg bytes for testing"


@pytest.fixture
async def admin(mongo_db):
    return await AdminRepository().create(
        google_sub="google-share-1", email="share@example.com", name="Share Tester"
    )


@pytest.fixture(autouse=True)
def mock_extraction(monkeypatch):
    async def fake_generate(**kwargs):
        return (
            '{"amount": 500, "vendor": "Test Vendor", "date": "2026-12-01", '
            '"category": "Finishing", "note": "test note", "confidence": "high"}'
        )

    monkeypatch.setattr(
        "app.modules.house_expenses.extraction.generate_content_from_image", fake_generate
    )
    # The real image pipeline needs a real decodable image; bypass it for this test.
    async def fake_upload_image(**kwargs):
        return {"path": "house_expenses/test.jpg", "url": "https://example.com/test.jpg"}

    monkeypatch.setattr("app.modules.house_expenses.service.process_image", lambda raw: raw)
    monkeypatch.setattr("app.modules.house_expenses.service.upload_image", fake_upload_image)


async def _post_share(cookies: dict[str, str]):
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", cookies=cookies, follow_redirects=False
    ) as client:
        return await client.post(
            "/house-expenses/share-target",
            files={"photo": ("bill.jpg", FAKE_JPEG, "image/jpeg")},
        )


async def test_share_with_valid_access_token_succeeds(admin):
    access_token = create_access_token(admin.id, admin.email)

    response = await _post_share({"access_token": access_token})

    assert response.status_code == 303
    assert "shared=1" in response.headers["location"]


async def test_share_with_expired_access_token_falls_back_to_refresh_token(admin):
    refresh_token = create_refresh_token(admin.id)

    response = await _post_share({"refresh_token": refresh_token})

    assert response.status_code == 303
    assert "shared=1" in response.headers["location"]
    # A refresh happened, so a fresh access_token cookie must be issued.
    assert "access_token" in response.cookies


async def test_share_with_no_valid_cookies_redirects_to_login():
    response = await _post_share({})

    assert response.status_code == 303
    assert response.headers["location"].endswith("/")


async def test_share_with_garbage_cookies_redirects_to_login():
    response = await _post_share({"access_token": "not-a-real-token", "refresh_token": "also-fake"})

    assert response.status_code == 303
    assert response.headers["location"].endswith("/")


async def test_resharing_the_same_transaction_id_is_flagged_as_a_duplicate(admin, monkeypatch):
    async def fake_generate_with_transaction_id(**kwargs):
        return (
            '{"amount": 500, "vendor": "Test Vendor", "date": "2026-12-01", '
            '"category": "Finishing", "note": "test note", "confidence": "high", '
            '"transaction_id": "SAME-ID-123"}'
        )

    monkeypatch.setattr(
        "app.modules.house_expenses.extraction.generate_content_from_image",
        fake_generate_with_transaction_id,
    )
    access_token = create_access_token(admin.id, admin.email)

    first = await _post_share({"access_token": access_token})
    assert "shared=1" in first.headers["location"]

    second = await _post_share({"access_token": access_token})

    assert second.status_code == 303
    assert "shared=duplicate" in second.headers["location"]
