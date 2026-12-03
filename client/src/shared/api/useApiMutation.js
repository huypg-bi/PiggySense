import { useMutation, useQueryClient } from '@tanstack/react-query'

/** A write that can change balances, budgets and charts, so every query is refreshed. */
export function useApiMutation(mutationFn, options = {}) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    ...options,
    onSuccess: async (...args) => {
      await queryClient.invalidateQueries()
      return options.onSuccess?.(...args)
    },
  })
}
