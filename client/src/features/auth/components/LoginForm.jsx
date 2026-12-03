import { useMutation } from '@tanstack/react-query'
import { LoaderCircle } from 'lucide-react'
import { useState } from 'react'

import logo from '@/assets/piggysense_navbar_logo.png'
import { Field } from '@/shared/components/Field'
import { ErrorNote } from '@/shared/components/feedback'
import { Button } from '@/shared/components/ui/button'
import { Card } from '@/shared/components/ui/card'
import { Input } from '@/shared/components/ui/input'
import { useAuthStore } from '@/shared/stores/authStore'

import { signIn } from '../api'

export default function LoginForm() {
  const setToken = useAuthStore((state) => state.setToken)
  const [registering, setRegistering] = useState(false)
  const [form, setForm] = useState({ email: '', password: '', full_name: '' })

  const submit = useMutation({
    mutationFn: () => signIn(form, registering),
    onSuccess: (data) => setToken(data.access_token),
  })

  const input = (key, label, props) => (
    <Field label={label}>
      {(id) => <Input id={id} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} required {...props} />}
    </Field>
  )

  return (
    <Card className="w-full max-w-sm gap-5 p-6">
      <div className="text-center">
        <img src={logo} alt="PiggySense" className="mx-auto w-64 max-w-full" />
        <p className="mt-2 text-sm text-muted-foreground">Quản lý tài chính cá nhân thông minh</p>
      </div>
      <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); submit.mutate() }}>
        {registering && input('full_name', 'Họ tên', { autoComplete: 'name' })}
        {input('email', 'Email', { type: 'email', autoComplete: 'email' })}
        {input('password', 'Mật khẩu', { type: 'password', minLength: registering ? 8 : undefined, autoComplete: registering ? 'new-password' : 'current-password' })}
        <ErrorNote error={submit.error} />
        <Button type="submit" disabled={submit.isPending}>
          {submit.isPending && <LoaderCircle className="animate-spin" />}
          {registering ? 'Tạo tài khoản' : 'Đăng nhập'}
        </Button>
      </form>
      <Button variant="link" onClick={() => { setRegistering(!registering); submit.reset() }}>
        {registering ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Đăng ký'}
      </Button>
      {!registering && (
        <p className="text-center text-xs text-muted-foreground">
          Tài khoản demo: xem <code>DEMO_USER_EMAIL</code> và <code>DEMO_USER_PASSWORD</code> trong <code>server/.env</code>.
        </p>
      )}
    </Card>
  )
}
