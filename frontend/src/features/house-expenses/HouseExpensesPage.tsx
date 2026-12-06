import { useState } from 'react'
import EmptyState from '../../components/EmptyState'
import { Field, PrimaryButton, SecondaryButton, Select, TextInput } from '../../components/form'
import { ApiError } from '../../lib/apiClient'
import { todayIso } from '../../lib/date'
import { HOUSE_EXPENSE_CATEGORIES, type HouseExpense } from './api'
import {
  useApproveHouseExpense,
  useCreateHouseExpense,
  useHouseExpenseSummary,
  useHouseExpenses,
  useRejectHouseExpense,
  useUpdateHouseExpense,
} from './useHouseExpenses'

const CUSTOM_CATEGORY_VALUE = '__custom__'

function money(value: string | number | null | undefined) {
  return `₹${Number(value ?? 0).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`
}

export default function HouseExpensesPage() {
  const [categoryChoice, setCategoryChoice] = useState<string>(HOUSE_EXPENSE_CATEGORIES[0])
  const [customCategory, setCustomCategory] = useState('')
  const [amount, setAmount] = useState('')
  const [expenseDate, setExpenseDate] = useState(todayIso())
  const [vendor, setVendor] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState<string | null>(null)

  const { data: summary } = useHouseExpenseSummary()
  const { data: pending } = useHouseExpenses('pending')
  const { data: approved, isLoading: approvedLoading } = useHouseExpenses('approved')
  const createMutation = useCreateHouseExpense()

  const isCustom = categoryChoice === CUSTOM_CATEGORY_VALUE

  async function addExpense() {
    setError(null)
    const category = isCustom ? customCategory.trim() : categoryChoice
    if (!category) {
      setError('Enter a category.')
      return
    }
    if (!amount || Number(amount) <= 0) {
      setError('Enter an amount greater than zero.')
      return
    }
    try {
      await createMutation.mutateAsync({
        category,
        amount,
        expense_date: expenseDate,
        vendor: vendor.trim() || undefined,
        note: note.trim() || undefined,
      })
      setAmount('')
      setVendor('')
      setNote('')
      if (isCustom) setCustomCategory('')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save the expense.')
    }
  }

  return (
    <div className="flex flex-col gap-4 p-4">
      <div>
        <p className="text-sm font-medium text-brand-600">TOOLS</p>
        <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">House expenses</h2>
        <p className="mt-1 text-sm text-slate-600">
          Track material and contractor costs for the house separately from site accounts.
        </p>
      </div>

      {summary && (
        <dl className="grid grid-cols-2 gap-2">
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Total spent</dt>
            <dd className="mt-1 font-semibold text-lg text-slate-900">{money(summary.total_approved)}</dd>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <dt className="text-xs text-slate-500">Awaiting approval</dt>
            <dd className="mt-1 font-semibold text-slate-900">
              {summary.pending_count} ({money(summary.total_pending)})
            </dd>
          </div>
          {Object.entries(summary.by_category).map(([category, total]) => (
            <div key={category} className="rounded-xl border border-slate-200 bg-white p-3">
              <dt className="text-xs text-slate-500">{category}</dt>
              <dd className="mt-1 font-semibold text-slate-900">{money(total)}</dd>
            </div>
          ))}
        </dl>
      )}

      <div className="flex flex-col gap-3 rounded-xl bg-slate-50 p-3">
        <p className="font-medium text-slate-800">Add expense</p>
        <Field label="Category" htmlFor="house-expense-category">
          <Select
            id="house-expense-category"
            value={categoryChoice}
            onChange={(e) => setCategoryChoice(e.target.value)}
          >
            {HOUSE_EXPENSE_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
            <option value={CUSTOM_CATEGORY_VALUE}>Other (custom)</option>
          </Select>
        </Field>
        {isCustom && (
          <Field label="Custom category" htmlFor="house-expense-custom-category">
            <TextInput
              id="house-expense-custom-category"
              value={customCategory}
              onChange={(e) => setCustomCategory(e.target.value)}
              placeholder="e.g. Permits & fees"
            />
          </Field>
        )}
        <div className="grid grid-cols-2 gap-3">
          <Field label="Amount" htmlFor="house-expense-amount">
            <TextInput
              id="house-expense-amount"
              type="number"
              inputMode="decimal"
              min="0.01"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="0.00"
            />
          </Field>
          <Field label="Date" htmlFor="house-expense-date">
            <TextInput
              id="house-expense-date"
              type="date"
              value={expenseDate}
              onChange={(e) => setExpenseDate(e.target.value)}
            />
          </Field>
        </div>
        <Field label="Vendor (optional)" htmlFor="house-expense-vendor">
          <TextInput
            id="house-expense-vendor"
            value={vendor}
            onChange={(e) => setVendor(e.target.value)}
            placeholder="e.g. Sri Hardware Store"
          />
        </Field>
        <Field label="Note (optional)" htmlFor="house-expense-note">
          <TextInput
            id="house-expense-note"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="e.g. 20 cement bags"
          />
        </Field>
        {error && <p className="text-sm text-rose-600">{error}</p>}
        <PrimaryButton onClick={addExpense} disabled={createMutation.isPending} className="w-full">
          {createMutation.isPending ? 'Saving…' : 'Add expense'}
        </PrimaryButton>
      </div>

      {pending && pending.length > 0 && (
        <div>
          <h3 className="text-sm font-medium text-slate-700">Pending approval</h3>
          <ul className="mt-2 flex flex-col gap-2">
            {pending.map((expense) => (
              <PendingExpenseRow key={expense.id} expense={expense} />
            ))}
          </ul>
        </div>
      )}

      <div>
        <h3 className="text-sm font-medium text-slate-700">Approved history</h3>
        {approvedLoading && <p className="mt-2 text-sm text-slate-500">Loading…</p>}
        {approved && approved.length === 0 && <EmptyState message="No approved expenses yet." />}
        {approved && approved.length > 0 && (
          <ul className="mt-2 flex flex-col gap-2">
            {approved.map((expense) => (
              <li key={expense.id} className="rounded-xl border border-slate-200 bg-white p-3 text-sm">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium text-slate-900">
                      {expense.category} · {expense.expense_date}
                    </p>
                    {expense.vendor && <p className="text-slate-600">{expense.vendor}</p>}
                    {expense.note && <p className="truncate text-slate-500">{expense.note}</p>}
                  </div>
                  <span className="shrink-0 font-semibold text-emerald-700">{money(expense.amount)}</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

function PendingExpenseRow({ expense }: { expense: HouseExpense }) {
  const [editing, setEditing] = useState(false)
  const isPresetCategory = (HOUSE_EXPENSE_CATEGORIES as readonly string[]).includes(expense.category)
  const [categoryChoice, setCategoryChoice] = useState(isPresetCategory ? expense.category : CUSTOM_CATEGORY_VALUE)
  const [customCategory, setCustomCategory] = useState(isPresetCategory ? '' : expense.category)
  const [amount, setAmount] = useState(expense.amount)
  const [expenseDate, setExpenseDate] = useState(expense.expense_date)
  const [vendor, setVendor] = useState(expense.vendor ?? '')
  const [note, setNote] = useState(expense.note ?? '')
  const [error, setError] = useState<string | null>(null)

  const approveMutation = useApproveHouseExpense()
  const rejectMutation = useRejectHouseExpense()
  const updateMutation = useUpdateHouseExpense()
  const busy = approveMutation.isPending || rejectMutation.isPending || updateMutation.isPending
  const isCustom = categoryChoice === CUSTOM_CATEGORY_VALUE

  async function saveEdit() {
    setError(null)
    const category = isCustom ? customCategory.trim() : categoryChoice
    if (!category) {
      setError('Enter a category.')
      return
    }
    if (!amount || Number(amount) <= 0) {
      setError('Enter an amount greater than zero.')
      return
    }
    try {
      await updateMutation.mutateAsync({
        id: expense.id,
        input: {
          category,
          amount,
          expense_date: expenseDate,
          vendor: vendor.trim(),
          note: note.trim(),
        },
      })
      setEditing(false)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save the changes.')
    }
  }

  if (editing) {
    return (
      <li className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
        <div className="flex flex-col gap-3">
          <Field label="Category" htmlFor={`edit-category-${expense.id}`}>
            <Select
              id={`edit-category-${expense.id}`}
              value={categoryChoice}
              onChange={(e) => setCategoryChoice(e.target.value)}
            >
              {HOUSE_EXPENSE_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
              <option value={CUSTOM_CATEGORY_VALUE}>Other (custom)</option>
            </Select>
          </Field>
          {isCustom && (
            <Field label="Custom category" htmlFor={`edit-custom-category-${expense.id}`}>
              <TextInput
                id={`edit-custom-category-${expense.id}`}
                value={customCategory}
                onChange={(e) => setCustomCategory(e.target.value)}
              />
            </Field>
          )}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Amount" htmlFor={`edit-amount-${expense.id}`}>
              <TextInput
                id={`edit-amount-${expense.id}`}
                type="number"
                inputMode="decimal"
                min="0.01"
                step="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
            </Field>
            <Field label="Date" htmlFor={`edit-date-${expense.id}`}>
              <TextInput
                id={`edit-date-${expense.id}`}
                type="date"
                value={expenseDate}
                onChange={(e) => setExpenseDate(e.target.value)}
              />
            </Field>
          </div>
          <Field label="Vendor (optional)" htmlFor={`edit-vendor-${expense.id}`}>
            <TextInput id={`edit-vendor-${expense.id}`} value={vendor} onChange={(e) => setVendor(e.target.value)} />
          </Field>
          <Field label="Note (optional)" htmlFor={`edit-note-${expense.id}`}>
            <TextInput id={`edit-note-${expense.id}`} value={note} onChange={(e) => setNote(e.target.value)} />
          </Field>
          {error && <p className="text-sm text-rose-600">{error}</p>}
          <div className="flex gap-2">
            <PrimaryButton onClick={saveEdit} disabled={updateMutation.isPending} className="flex-1">
              {updateMutation.isPending ? 'Saving…' : 'Save'}
            </PrimaryButton>
            <SecondaryButton onClick={() => setEditing(false)} disabled={updateMutation.isPending} className="flex-1">
              Cancel
            </SecondaryButton>
          </div>
        </div>
      </li>
    )
  }

  return (
    <li className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium text-slate-900">
            {expense.category} · {expense.expense_date}
          </p>
          {expense.vendor && <p className="text-slate-600">{expense.vendor}</p>}
          {expense.note && <p className="truncate text-slate-500">{expense.note}</p>}
          <p className="mt-0.5 text-xs text-slate-400">
            {expense.source === 'whatsapp_import' ? 'Imported from WhatsApp' : 'Manual entry'}
          </p>
        </div>
        <span className="shrink-0 font-semibold text-slate-900">{money(expense.amount)}</span>
      </div>
      <div className="mt-2 flex gap-2">
        <PrimaryButton onClick={() => approveMutation.mutate(expense.id)} disabled={busy} className="flex-1">
          Approve
        </PrimaryButton>
        <SecondaryButton onClick={() => setEditing(true)} disabled={busy} className="flex-1">
          Edit
        </SecondaryButton>
        <SecondaryButton onClick={() => rejectMutation.mutate(expense.id)} disabled={busy} className="flex-1">
          Reject
        </SecondaryButton>
      </div>
    </li>
  )
}
