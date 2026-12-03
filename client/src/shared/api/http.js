import axios from 'axios'

import { useAuthStore } from '@/shared/stores/authStore'

// Set in client/.env (or on the hosting provider). Empty means the API shares this origin.
export const API_URL = import.meta.env.VITE_API_URL ?? ''

export const http = axios.create({ baseURL: `${API_URL}/api/v1`, timeout: 15000 })

// AI calls may try several models in turn.
export const AI_TIMEOUT = 120000

http.interceptors.request.use((config) => {
  const { token } = useAuthStore.getState()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401) useAuthStore.getState().logout()
  return Promise.reject(error)
})

export function errorMessage(error) {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg.replace(/^Value error, /, '')).join('; ')
  }
  if (!error?.response) return 'Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.'
  return 'Đã có lỗi xảy ra, bạn thử lại nhé.'
}
