import { AI_TIMEOUT, http } from '@/shared/api/http'
import { useGet } from '@/shared/api/useGet'

export const useTransactions = (params) =>
  useGet('/transactions', params, { placeholderData: (previous) => previous })

export const createTransaction = (payload) => http.post('/transactions', payload)
export const createTransactions = (drafts) => http.post('/transactions/batch', drafts)
export const updateTransaction = (id, payload) => http.patch(`/transactions/${id}`, payload)
export const deleteTransaction = (id) => http.delete(`/transactions/${id}`)

/** Gemini reads the sentence or receipt; nothing is saved. */
export async function analyseQuickLog({ text, image }) {
  const body = new FormData()
  if (text.trim()) body.append('text', text.trim())
  if (image) body.append('image', image)
  return (await http.post('/ai/quick-log', body, { timeout: AI_TIMEOUT })).data
}
