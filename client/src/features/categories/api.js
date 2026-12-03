import { http } from '@/shared/api/http'

export const createCategory = (payload) => http.post('/categories', payload)
export const deleteCategory = (id) => http.delete(`/categories/${id}`)
