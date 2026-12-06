import { useMemo } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  approveHouseExpense,
  createHouseExpense,
  createHouseExpenseCategory,
  getHouseExpenseSummary,
  HOUSE_EXPENSE_CATEGORIES,
  listHouseExpenseCategories,
  listHouseExpenses,
  rejectHouseExpense,
  removeHouseExpensePhoto,
  updateHouseExpense,
  uploadHouseExpensePhoto,
  type HouseExpenseCreateInput,
  type HouseExpenseStatus,
  type HouseExpenseUpdateInput,
} from './api'

export function useHouseExpenses(status?: HouseExpenseStatus) {
  return useQuery({
    queryKey: ['house-expenses', status ?? 'all'],
    queryFn: () => listHouseExpenses(status),
  })
}

export function useHouseExpenseCategoryList() {
  return useQuery({
    queryKey: ['house-expenses', 'categories'],
    queryFn: listHouseExpenseCategories,
  })
}

/** Preset categories, plus any explicitly-created custom category, plus
 * any category that's merely been used by an existing expense record --
 * so a category always shows up everywhere once it's real by either
 * definition, instead of needing to be retyped via "Other" each time. */
export function useAllHouseExpenseCategories() {
  const { data: pending } = useHouseExpenses('pending')
  const { data: approved } = useHouseExpenses('approved')
  const { data: customCategories } = useHouseExpenseCategoryList()

  return useMemo(() => {
    const set = new Set<string>(HOUSE_EXPENSE_CATEGORIES)
    customCategories?.forEach((c) => set.add(c))
    pending?.forEach((e) => set.add(e.category))
    approved?.forEach((e) => set.add(e.category))
    return Array.from(set)
  }, [pending, approved, customCategories])
}

export function useHouseExpenseSummary() {
  return useQuery({
    queryKey: ['house-expenses', 'summary'],
    queryFn: getHouseExpenseSummary,
  })
}

function useInvalidateHouseExpenses() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['house-expenses'] })
}

export function useCreateHouseExpenseCategory() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (name: string) => createHouseExpenseCategory(name),
    onSuccess: invalidate,
  })
}

export function useCreateHouseExpense() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (input: HouseExpenseCreateInput) => createHouseExpense(input),
    onSuccess: invalidate,
  })
}

export function useUpdateHouseExpense() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: ({ id, input }: { id: string; input: HouseExpenseUpdateInput }) =>
      updateHouseExpense(id, input),
    onSuccess: invalidate,
  })
}

export function useApproveHouseExpense() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (id: string) => approveHouseExpense(id),
    onSuccess: invalidate,
  })
}

export function useRejectHouseExpense() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (id: string) => rejectHouseExpense(id),
    onSuccess: invalidate,
  })
}

export function useUploadHouseExpensePhoto() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: ({ id, file }: { id: string; file: File }) => uploadHouseExpensePhoto(id, file),
    onSuccess: invalidate,
  })
}

export function useRemoveHouseExpensePhoto() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (id: string) => removeHouseExpensePhoto(id),
    onSuccess: invalidate,
  })
}
