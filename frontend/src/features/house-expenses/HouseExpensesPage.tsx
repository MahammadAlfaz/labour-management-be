import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { PrimaryButton, TextInput } from '../../components/form'
import { PlusIcon } from '../../components/icons'
import { ApiError } from '../../lib/apiClient'
import { CategoryIcon } from './categoryIcons'
import {
  useAllHouseExpenseCategories,
  useCreateHouseExpenseCategory,
  useHouseExpenseSummary,
  useHouseExpenses,
} from './useHouseExpenses'
import CategoryExpenseSheet from './CategoryExpenseSheet'

function money(value: string | number | null | undefined) {
  return `₹${Number(value ?? 0).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`
}

export default function HouseExpensesPage() {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null)
  const [addingCategory, setAddingCategory] = useState(false)
  const [newCategory, setNewCategory] = useState('')
  const [newCategoryError, setNewCategoryError] = useState<string | null>(null)
  const createCategoryMutation = useCreateHouseExpenseCategory()
  const [searchParams, setSearchParams] = useSearchParams()
  // Captured once at mount, independent of the param-clearing effect below,
  // so the banner doesn't vanish the instant the URL is cleaned up.
  const [sharedResult] = useState(() => searchParams.get('shared'))

  useEffect(() => {
    if (sharedResult === null) return
    // Clear the query param so a refresh doesn't keep re-showing the banner.
    setSearchParams(
      (params) => {
        params.delete('shared')
        return params
      },
      { replace: true }
    )
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const { data: summary } = useHouseExpenseSummary()
  const { data: pending } = useHouseExpenses('pending')
  const categories = useAllHouseExpenseCategories()

  const pendingCountByCategory = useMemo(() => {
    const map: Record<string, number> = {}
    pending?.forEach((e) => {
      map[e.category] = (map[e.category] ?? 0) + 1
    })
    return map
  }, [pending])

  return (
    <div className="flex flex-col gap-4 p-4">
      {sharedResult === '1' && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
          Shared photo received — check "Pending approval" in its category to review it.
        </div>
      )}
      {sharedResult === '0' && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          Couldn't process that shared photo. Try again, or add the expense manually.
        </div>
      )}
      {sharedResult === 'duplicate' && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          Skipped — this looks like the same payment you already shared, so it wasn't added again.
        </div>
      )}

      <div>
        <p className="text-sm font-medium text-brand-600">TOOLS</p>
        <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">House expenses</h2>
        <p className="mt-1 text-sm text-slate-600">
          Track material and contractor costs for the house separately from site accounts.
        </p>
      </div>

      {summary && (
        <dl className="grid grid-cols-2 gap-2">
          <div className="col-span-2 rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Total house cost</dt>
            <dd className="mt-1 text-2xl font-bold text-slate-900">{money(summary.grand_total)}</dd>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Material & other expenses</dt>
            <dd className="mt-1 font-semibold text-slate-900">{money(summary.total_approved)}</dd>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Labour cost (attendance)</dt>
            <dd className="mt-1 font-semibold text-slate-900">
              {money(Number(summary.site_labour_cost) + Number(summary.site_travel_cost))}
            </dd>
          </div>
          <div className="col-span-2 rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Awaiting approval</dt>
            <dd className="mt-1 font-semibold text-slate-900">
              {summary.pending_count} ({money(summary.total_pending)})
            </dd>
          </div>
        </dl>
      )}

      <ul className="grid grid-cols-2 gap-3">
        {categories.map((category) => {
          return (
            <li key={category}>
              <button
                type="button"
                onClick={() => setSelectedCategory(category)}
                className="relative w-full cursor-pointer rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm transition-colors active:bg-slate-50"
              >
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-100 text-slate-600">
                  <CategoryIcon category={category} className="h-5 w-5" />
                </span>
                <p className="mt-2 font-semibold text-slate-900">{category}</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {money(summary?.by_category[category])}
                </p>
                {pendingCountByCategory[category] > 0 && (
                  <span className="absolute top-2 right-2 rounded-full bg-amber-500 px-2 py-0.5 text-xs font-medium text-white">
                    {pendingCountByCategory[category]} pending
                  </span>
                )}
              </button>
            </li>
          )
        })}

        <li>
          {addingCategory ? (
            <div className="flex h-full flex-col justify-center gap-2 rounded-2xl border border-dashed border-slate-300 p-3">
              <TextInput
                autoFocus
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value)}
                placeholder="Category name"
              />
              {newCategoryError && <p className="text-xs text-rose-600">{newCategoryError}</p>}
              <PrimaryButton
                disabled={createCategoryMutation.isPending}
                onClick={async () => {
                  const trimmed = newCategory.trim()
                  if (!trimmed) {
                    setNewCategoryError('Enter a category name.')
                    return
                  }
                  setNewCategoryError(null)
                  try {
                    const created = await createCategoryMutation.mutateAsync(trimmed)
                    setNewCategory('')
                    setAddingCategory(false)
                    setSelectedCategory(created)
                  } catch (err) {
                    setNewCategoryError(err instanceof ApiError ? err.message : 'Could not save the category.')
                  }
                }}
              >
                {createCategoryMutation.isPending ? 'Saving…' : 'Add'}
              </PrimaryButton>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setAddingCategory(true)}
              className="flex h-full min-h-24 w-full cursor-pointer flex-col items-center justify-center gap-1 rounded-2xl border border-dashed border-slate-300 text-slate-500 transition-colors active:bg-slate-50"
            >
              <PlusIcon className="h-6 w-6" />
              <span className="text-sm font-medium">New category</span>
            </button>
          )}
        </li>
      </ul>

      {selectedCategory && (
        <CategoryExpenseSheet category={selectedCategory} onClose={() => setSelectedCategory(null)} />
      )}
    </div>
  )
}
