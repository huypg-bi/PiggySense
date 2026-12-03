import { WalletCards } from 'lucide-react'
import { useState } from 'react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { DeleteButton } from '@/shared/components/DeleteButton'
import { Empty, ErrorNote } from '@/shared/components/feedback'
import { MoneyField, SelectField, SubmitRow, TextField } from '@/shared/components/formFields'
import { ListWithForm } from '@/shared/components/ListWithForm'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { useAddForm } from '@/shared/hooks/useAddForm'
import { formatMoney } from '@/utils/format'

import { createWallet, deleteWallet, renameWallet } from '../api'
import { WALLET_COLORS, WALLET_TYPES } from '../constants'

function WalletRow({ wallet }) {
  const [editing, setEditing] = useState(null)
  const save = useApiMutation(() => renameWallet(wallet.id, editing), {
    onSuccess: () => setEditing(null),
  })
  return (
    <li className="flex flex-wrap items-center gap-2 py-2 text-sm">
      <span className="size-3 shrink-0 rounded-full" style={{ background: wallet.color }} />
      {editing === null ? (
        <button type="button" className="min-w-0 flex-1 text-left" onClick={() => setEditing(wallet.name)} title="Bấm để đổi tên">
          <span className="block truncate font-medium">{wallet.name}</span>
          <span className="text-xs text-muted-foreground">{WALLET_TYPES[wallet.type]}</span>
        </button>
      ) : (
        <form className="flex min-w-0 flex-1 gap-2" onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
          <Input aria-label="Tên ví" autoFocus value={editing} onChange={(e) => setEditing(e.target.value)} required />
          <Button size="sm" type="submit">Lưu</Button>
        </form>
      )}
      <span className="font-semibold tabular-nums">{formatMoney(wallet.current_balance)}</span>
      <DeleteButton label={wallet.name} onDelete={() => deleteWallet(wallet.id)} />
      <ErrorNote error={save.error} />
    </li>
  )
}

export default function WalletSection({ wallets }) {
  const form = useAddForm({ name: '', type: 'cash', balance: '' }, (v) =>
    createWallet({
      name: v.name,
      type: v.type,
      initial_balance: v.type === 'credit' && v.balance ? `-${v.balance}` : v.balance || '0',
      color: WALLET_COLORS[v.type],
    }),
  )
  return (
    <Panel title="Ví" icon={WalletCards}>
      <ListWithForm
        formTitle="Thêm ví"
        list={
          wallets.length
            ? <ul className="divide-y">{wallets.map((wallet) => <WalletRow key={wallet.id} wallet={wallet} />)}</ul>
            : <Empty>Chưa có ví nào.</Empty>
        }
        form={
          <form onSubmit={form.submit} className="grid gap-3">
            <TextField form={form} field="name" label="Tên ví mới" placeholder="MoMo" />
            <SelectField form={form} field="type" label="Loại" options={Object.entries(WALLET_TYPES)} />
            <MoneyField form={form} field="balance" label={form.values.type === 'credit' ? 'Dư nợ hiện tại' : 'Số dư ban đầu'} required={false} />
            <SubmitRow form={form} label="Thêm ví" />
          </form>
        }
      />
    </Panel>
  )
}
