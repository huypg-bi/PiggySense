import { http } from '@/shared/api/http'
import { useGet } from '@/shared/api/useGet'

export const useBudgets = (month, year) => useGet('/budgets', { month, year })
export const createBudget = (payload) => http.post('/budgets', payload)
export const updateBudgetLimit = (id, limit) => http.patch(`/budgets/${id}`, { amount_limit: limit })
export const deleteBudget = (id) => http.delete(`/budgets/${id}`)
