import { http } from '@/shared/api/http'
import { useGet } from '@/shared/api/useGet'

export const useBills = () => useGet('/recurring-bills')
export const createBill = (payload) => http.post('/recurring-bills', payload)
export const payBill = (id) => http.post(`/recurring-bills/${id}/pay`)
export const toggleBill = (bill) => http.patch(`/recurring-bills/${bill.id}`, { is_active: !bill.is_active })
export const deleteBill = (id) => http.delete(`/recurring-bills/${id}`)
