import { http } from '@/shared/api/http'

/** Optionally creates the account, then returns a login token. */
export async function signIn(form, registering) {
  if (registering) await http.post('/auth/register', form)
  const body = new URLSearchParams({ username: form.email, password: form.password })
  return (await http.post('/auth/login', body)).data
}

export const updateSavingsTarget = (amount) =>
  http.patch('/auth/me', { monthly_savings_target: amount })
