import { LoaderCircle } from 'lucide-react'
import { useState } from 'react'

import { ErrorNote } from '@/shared/components/feedback'
import { Field } from '@/shared/components/Field'
import { MoneyInput } from '@/shared/components/MoneyInput'
import { NativeSelect } from '@/shared/components/NativeSelect'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { TRANSACTION_TYPES } from '@/shared/constants/labels'
import { cn } from '@/utils/cn'
import { toDigits, todayIso } from '@/utils/format'

/** `initial` may be an existing transaction, an AI draft or nothing. */
export default function TransactionForm({
  initial,
  wallets,
  categories,
  onSubmit,
  pending,
  error,
  submitLabel = 'Lưu giao dịch',
}) {
  const [form, setForm] = useState(() => ({
    type: initial?.type ?? 'expense',
    amount: toDigits(initial?.amount),
    wallet_id: initial?.wallet_id ?? wallets[0]?.id ?? '',
    to_wallet_id: initial?.to_wallet_id ?? '',
    category_id: initial?.category_id ?? '',
    transaction_date: initial?.transaction_date ?? todayIso(),
    note: initial?.note ?? '',
  }))
  const set = (patch) => setForm((current) => ({ ...current, ...patch }))
  const isTransfer = form.type === 'transfer'
  const options = categories.filter((category) => category.type === form.type)

  function submit(event) {
    event.preventDefault()
    onSubmit({
      type: form.type,
      amount: form.amount,
      wallet_id: Number(form.wallet_id),
      to_wallet_id: isTransfer ? Number(form.to_wallet_id) : null,
      category_id: isTransfer ? null : Number(form.category_id),
      transaction_date: form.transaction_date,
      note: form.note.trim() || null,
    })
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div role="radiogroup" aria-label="Loại giao dịch" className="grid grid-cols-3 gap-1 rounded-lg bg-muted p-1">
        {Object.entries(TRANSACTION_TYPES).map(([type, label]) => (
          <button
            key={type}
            type="button"
            role="radio"
            aria-checked={form.type === type}
            onClick={() => set({ type, category_id: '' })}
            className={cn(
              'rounded-md py-1.5 text-sm font-medium text-muted-foreground',
              form.type === type && 'bg-card text-foreground shadow-sm',
            )}
          >
            {label}
          </button>
        ))}
      </div>

      <Field label="Số tiền (₫)">
        {(id) => (
          <MoneyInput id={id} value={form.amount} onChange={(amount) => set({ amount })} required placeholder="55.000" />
        )}
      </Field>

      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={isTransfer ? 'Từ ví' : 'Ví'}>
          {(id) => (
            <NativeSelect id={id} value={form.wallet_id} onChange={(e) => set({ wallet_id: e.target.value })} required>
              {wallets.map((wallet) => (
                <option key={wallet.id} value={wallet.id}>{wallet.name}</option>
              ))}
            </NativeSelect>
          )}
        </Field>
        {isTransfer ? (
          <Field label="Đến ví">
            {(id) => (
              <NativeSelect id={id} value={form.to_wallet_id} onChange={(e) => set({ to_wallet_id: e.target.value })} required>
                <option value="">Chọn ví nhận</option>
                {wallets
                  .filter((wallet) => wallet.id !== Number(form.wallet_id))
                  .map((wallet) => (
                    <option key={wallet.id} value={wallet.id}>{wallet.name}</option>
                  ))}
              </NativeSelect>
            )}
          </Field>
        ) : (
          <Field label="Danh mục">
            {(id) => (
              <NativeSelect id={id} value={form.category_id} onChange={(e) => set({ category_id: e.target.value })} required>
                <option value="">Chọn danh mục</option>
                {options.map((category) => (
                  <option key={category.id} value={category.id}>{category.name}</option>
                ))}
              </NativeSelect>
            )}
          </Field>
        )}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Ngày">
          {(id) => (
            <Input id={id} type="date" value={form.transaction_date} onChange={(e) => set({ transaction_date: e.target.value })} required />
          )}
        </Field>
        <Field label="Ghi chú">
          {(id) => (
            <Input id={id} value={form.note} maxLength={500} onChange={(e) => set({ note: e.target.value })} placeholder="Bún bò trưa" />
          )}
        </Field>
      </div>

      <ErrorNote error={error} />
      <Button type="submit" disabled={pending || !form.amount || form.amount === '0'}>
        {pending && <LoaderCircle className="animate-spin" />}
        {submitLabel}
      </Button>
    </form>
  )
}
