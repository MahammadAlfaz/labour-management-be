import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  approveHouseExpense,
  createHouseExpense,
  getHouseExpenseSummary,
  listHouseExpenses,
  rejectHouseExpense,
  uploadHouseExpensePhoto,
  type HouseExpenseCreateInput,
  type HouseExpenseStatus,
} from './api'

export function useHouseExpenses(status?: HouseExpenseStatus) {
  return useQuery({
    queryKey: ['house-expenses', status ?? 'all'],
    queryFn: () => listHouseExpenses(status),
  })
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

export function useCreateHouseExpense() {
  const invalidate = useInvalidateHouseExpenses()
  return useMutation({
    mutationFn: (input: HouseExpenseCreateInput) => createHouseExpense(input),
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
