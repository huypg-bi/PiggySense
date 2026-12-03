import { http } from '@/shared/api/http'

export const createWallet = (payload) => http.post('/wallets', payload)
export const renameWallet = (id, name) => http.patch(`/wallets/${id}`, { name })
export const deleteWallet = (id) => http.delete(`/wallets/${id}`)
