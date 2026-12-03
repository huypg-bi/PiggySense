import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'

import { PopupHost } from '@/shared/components/PopupHost'
import { useAuthStore } from '@/shared/stores/authStore'

import AppLayout from './layout/AppLayout'
import LoginPage from './pages/LoginPage'

export default function App() {
  const token = useAuthStore((state) => state.token)
  const queryClient = useQueryClient()
  // Never show one user's cached figures to the next one.
  useEffect(() => {
    if (!token) queryClient.clear()
  }, [token, queryClient])
  return (
    <>
      {token ? <AppLayout /> : <LoginPage />}
      <PopupHost />
    </>
  )
}
