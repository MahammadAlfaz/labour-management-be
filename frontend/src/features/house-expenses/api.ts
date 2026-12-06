import { apiFetch, apiUpload } from '../../lib/apiClient'

export type HouseExpenseStatus = 'pending' | 'approved' | 'rejected'
export type HouseExpenseSource = 'manual' | 'whatsapp_import' | 'site_import' | 'shared_photo'

export const HOUSE_EXPENSE_CATEGORIES = [
  'Structural material',
  'Electrical & plumbing',
  'Finishing',
  'Labour & transport',
] as const

export interface HouseExpense {
  id: string
  category: string
  amount: string
  expense_date: string
  note: string | null
  vendor: string | null
  photo_url: string | null
  status: HouseExpenseStatus
  source: HouseExpenseSource
  created_by: string
  created_at: string
  approved_by: string | null
  approved_at: string | null
  transaction_id: string | null
}

export interface HouseExpenseSummary {
  total_approved: string
  total_pending: string
  by_category: Record<string, string>
  pending_count: number
  site_labour_cost: string
  site_travel_cost: string
  grand_total: string
}

export interface HouseExpenseCreateInput {
  category: string
  amount: string
  expense_date: string
  note?: string
  vendor?: string
}

export interface HouseExpenseUpdateInput {
  category?: string
  amount?: string
  expense_date?: string
  note?: string
  vendor?: string
}

export function listHouseExpenseCategories() {
  return apiFetch<string[]>('/house-expenses/categories')
}

export function createHouseExpenseCategory(name: string) {
  return apiFetch<string>('/house-expenses/categories', {
    method: 'POST',
    body: JSON.stringify({ name }),
  })
}

export function listHouseExpenses(status?: HouseExpenseStatus) {
  const query = status ? `?status=${status}` : ''
  return apiFetch<HouseExpense[]>(`/house-expenses${query}`)
}

export function getHouseExpenseSummary() {
  return apiFetch<HouseExpenseSummary>('/house-expenses/summary')
}

export function createHouseExpense(input: HouseExpenseCreateInput) {
  return apiFetch<HouseExpense>('/house-expenses', {
    method: 'POST',
    body: JSON.stringify(input),
  })
}

export function updateHouseExpense(id: string, input: HouseExpenseUpdateInput) {
  return apiFetch<HouseExpense>(`/house-expenses/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(input),
  })
}

export function approveHouseExpense(id: string) {
  return apiFetch<HouseExpense>(`/house-expenses/${id}/approve`, { method: 'POST' })
}

export function rejectHouseExpense(id: string) {
  return apiFetch<HouseExpense>(`/house-expenses/${id}/reject`, { method: 'POST' })
}

export function uploadHouseExpensePhoto(id: string, file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return apiUpload<HouseExpense>(`/house-expenses/${id}/photo`, formData)
}

export function removeHouseExpensePhoto(id: string) {
  return apiFetch<HouseExpense>(`/house-expenses/${id}/photo`, { method: 'DELETE' })
}
