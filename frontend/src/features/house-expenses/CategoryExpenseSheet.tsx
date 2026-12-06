import { useState } from 'react'
import BottomSheet from '../../components/BottomSheet'
import EmptyState from '../../components/EmptyState'
import { DangerButton, Field, PrimaryButton, SecondaryButton, Select, TextInput } from '../../components/form'
import PhotoUploader from '../../components/PhotoUploader'
import { ClipboardIcon, PlusIcon } from '../../components/icons'
import { ApiError } from '../../lib/apiClient'
import { todayIso } from '../../lib/date'
import { CategoryIcon } from './categoryIcons'
import type { HouseExpense, HouseExpenseSource } from './api'
import {
  useAllHouseExpenseCategories,
  useApproveHouseExpense,
  useCreateHouseExpense,
  useHouseExpenseSummary,
  useHouseExpenses,
  useRejectHouseExpense,
  useRemoveHouseExpensePhoto,
  useUpdateHouseExpense,
  useUploadHouseExpensePhoto,
} from './useHouseExpenses'

const CUSTOM_CATEGORY_VALUE = '__custom__'

function money(value: string | number | null | undefined) {
  return `₹${Number(value ?? 0).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`
}

const SOURCE_LABELS: Record<HouseExpenseSource, string> = {
  whatsapp_import: 'Imported from WhatsApp',
  site_import: 'Imported from a Site record',
  shared_photo: 'Shared from phone',
  manual: 'Manual entry',
}

export default function CategoryExpenseSheet({
  category,
  onClose,
}: {
  category: string
  onClose: () => void
}) {
  const [addingExpense, setAddingExpense] = useState(false)
  const [amount, setAmount] = useState('')
  const [expenseDate, setExpenseDate] = useState(todayIso())
  const [vendor, setVendor] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState<string | null>(null)

  const { data: summary } = useHouseExpenseSummary()
  const { data: pendingAll } = useHouseExpenses('pending')
  const { data: approvedAll, isLoading: approvedLoading } = useHouseExpenses('approved')
  const createMutation = useCreateHouseExpense()

  const pending = pendingAll?.filter((e) => e.category === category) ?? []
  const approved = approvedAll?.filter((e) => e.category === category) ?? []
  const totalCost = summary?.by_category[category] ?? '0'

  async function addExpense() {
    setError(null)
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
      setAddingExpense(false)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save the expense.')
    }
  }

  return (
    <BottomSheet title={category} onClose={onClose}>
      <div className="flex flex-col gap-4">
        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-600">
            <CategoryIcon category={category} className="h-5 w-5" />
          </span>
          <div>
            <p className="text-xs text-slate-500">Total cost</p>
            <p className="mt-0.5 text-xl font-bold text-slate-900">{money(totalCost)}</p>
          </div>
        </div>

        {addingExpense ? (
          <div className="flex flex-col gap-3 rounded-xl bg-slate-50 p-3">
            <p className="font-medium text-slate-800">Add expense</p>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Amount" htmlFor="category-expense-amount">
                <TextInput
                  id="category-expense-amount"
                  type="number"
                  inputMode="decimal"
                  min="0.01"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder="0.00"
                  autoFocus
                />
              </Field>
              <Field label="Date" htmlFor="category-expense-date">
                <TextInput
                  id="category-expense-date"
                  type="date"
                  value={expenseDate}
                  onChange={(e) => setExpenseDate(e.target.value)}
                />
              </Field>
            </div>
            <Field label="Vendor (optional)" htmlFor="category-expense-vendor">
              <TextInput
                id="category-expense-vendor"
                value={vendor}
                onChange={(e) => setVendor(e.target.value)}
                placeholder="e.g. Sri Hardware Store"
              />
            </Field>
            <Field label="Note (optional)" htmlFor="category-expense-note">
              <TextInput
                id="category-expense-note"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="e.g. 20 cement bags"
              />
            </Field>
            {error && <p className="text-sm text-rose-600">{error}</p>}
            <div className="flex gap-2">
              <PrimaryButton onClick={addExpense} disabled={createMutation.isPending} className="flex-1">
                {createMutation.isPending ? 'Saving…' : 'Save'}
              </PrimaryButton>
              <SecondaryButton
                onClick={() => setAddingExpense(false)}
                disabled={createMutation.isPending}
                className="flex-1"
              >
                Cancel
              </SecondaryButton>
            </div>
          </div>
        ) : (
          <PrimaryButton onClick={() => setAddingExpense(true)} className="flex w-full items-center justify-center gap-2">
            <PlusIcon className="h-5 w-5" />
            Add expense
          </PrimaryButton>
        )}

        {pending.length > 0 && (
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
          {approved.length === 0 && !approvedLoading && (
            <EmptyState message="No approved expenses in this category yet." />
          )}
          {approved.length > 0 && (
            <ul className="mt-2 flex flex-col gap-2">
              {approved.map((expense) => (
                <ApprovedExpenseRow key={expense.id} expense={expense} />
              ))}
            </ul>
          )}
        </div>
      </div>
    </BottomSheet>
  )
}

function ExpensePhoto({ expense }: { expense: HouseExpense }) {
  const uploadPhotoMutation = useUploadHouseExpensePhoto()
  const removePhotoMutation = useRemoveHouseExpensePhoto()

  return (
    <PhotoUploader
      photoUrl={expense.photo_url}
      onUpload={(file) => uploadPhotoMutation.mutateAsync({ id: expense.id, file })}
      onRemove={() => removePhotoMutation.mutateAsync(expense.id)}
      isUploading={uploadPhotoMutation.isPending}
      isRemoving={removePhotoMutation.isPending}
      label="bill photo"
      PlaceholderIcon={ClipboardIcon}
    />
  )
}

function ExpenseEditForm({ expense, onDone }: { expense: HouseExpense; onDone: () => void }) {
  const categories = useAllHouseExpenseCategories()
  const isKnownCategory = categories.includes(expense.category)
  const [categoryChoice, setCategoryChoice] = useState(isKnownCategory ? expense.category : CUSTOM_CATEGORY_VALUE)
  const [customCategory, setCustomCategory] = useState(isKnownCategory ? '' : expense.category)
  const [amount, setAmount] = useState(expense.amount)
  const [expenseDate, setExpenseDate] = useState(expense.expense_date)
  const [vendor, setVendor] = useState(expense.vendor ?? '')
  const [note, setNote] = useState(expense.note ?? '')
  const [error, setError] = useState<string | null>(null)

  const updateMutation = useUpdateHouseExpense()
  const isCustom = categoryChoice === CUSTOM_CATEGORY_VALUE

  async function saveEdit() {
    setError(null)
    const newCategory = isCustom ? customCategory.trim() : categoryChoice
    if (!newCategory) {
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
          category: newCategory,
          amount,
          expense_date: expenseDate,
          vendor: vendor.trim(),
          note: note.trim(),
        },
      })
      onDone()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save the changes.')
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <Field label="Category" htmlFor={`edit-category-${expense.id}`}>
        <Select
          id={`edit-category-${expense.id}`}
          value={categoryChoice}
          onChange={(e) => setCategoryChoice(e.target.value)}
        >
          {categories.map((c) => (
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
        <SecondaryButton onClick={onDone} disabled={updateMutation.isPending} className="flex-1">
          Cancel
        </SecondaryButton>
      </div>
    </div>
  )
}

function ApprovedExpenseRow({ expense }: { expense: HouseExpense }) {
  const [editing, setEditing] = useState(false)
  const rejectMutation = useRejectHouseExpense()

  if (editing) {
    return (
      <li className="rounded-xl border border-slate-200 bg-white p-3 text-sm">
        <ExpenseEditForm expense={expense} onDone={() => setEditing(false)} />
      </li>
    )
  }

  return (
    <li className="rounded-xl border border-slate-200 bg-white p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium text-slate-900">{expense.expense_date}</p>
          {expense.vendor && <p className="text-slate-600">{expense.vendor}</p>}
          {expense.note && <p className="truncate text-slate-500">{expense.note}</p>}
        </div>
        <span className="shrink-0 font-semibold text-emerald-700">{money(expense.amount)}</span>
      </div>
      <div className="mt-2 border-t border-slate-100 pt-2">
        <ExpensePhoto expense={expense} />
      </div>
      <div className="mt-2 flex gap-2">
        <SecondaryButton onClick={() => setEditing(true)} disabled={rejectMutation.isPending} className="flex-1">
          Edit
        </SecondaryButton>
        <DangerButton
          onClick={() => rejectMutation.mutate(expense.id)}
          disabled={rejectMutation.isPending}
          className="flex-1"
        >
          {rejectMutation.isPending ? 'Removing…' : 'Remove'}
        </DangerButton>
      </div>
    </li>
  )
}

function PendingExpenseRow({ expense }: { expense: HouseExpense }) {
  const [editing, setEditing] = useState(false)
  const approveMutation = useApproveHouseExpense()
  const rejectMutation = useRejectHouseExpense()
  const busy = approveMutation.isPending || rejectMutation.isPending

  if (editing) {
    return (
      <li className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
        <ExpenseEditForm expense={expense} onDone={() => setEditing(false)} />
      </li>
    )
  }

  return (
    <li className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium text-slate-900">{expense.expense_date}</p>
          {expense.vendor && <p className="text-slate-600">{expense.vendor}</p>}
          {expense.note && <p className="truncate text-slate-500">{expense.note}</p>}
          <p className="mt-0.5 text-xs text-slate-400">
            {SOURCE_LABELS[expense.source]}
          </p>
        </div>
        <span className="shrink-0 font-semibold text-slate-900">{money(expense.amount)}</span>
      </div>
      <div className="mt-2 border-t border-amber-100 pt-2">
        <ExpensePhoto expense={expense} />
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
