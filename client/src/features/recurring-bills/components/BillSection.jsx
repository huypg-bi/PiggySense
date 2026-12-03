import { CalendarClock } from 'lucide-react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { DeleteButton } from '@/shared/components/DeleteButton'
import { Empty, ErrorNote, Query } from '@/shared/components/feedback'
import { MoneyField, SelectField, SubmitRow, TextField } from '@/shared/components/formFields'
import { ListWithForm } from '@/shared/components/ListWithForm'
import { Panel } from '@/shared/components/Panel'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { useAddForm } from '@/shared/hooks/useAddForm'
import { formatDate, formatMoney } from '@/utils/format'

import { createBill, deleteBill, payBill, toggleBill, useBills } from '../api'
import { confirmPay } from '../confirmPay'
import DueBadge from './DueBadge'

export default function BillSection({ wallets, categories }) {
  const bills = useBills()
  const pay = useApiMutation(payBill)
  const toggle = useApiMutation(toggleBill)
  const form = useAddForm({ name: '', amount: '', due_day: '', wallet_id: '', category_id: '' }, (v) =>
    createBill({
      name: v.name, amount: v.amount, due_day: Number(v.due_day),
      wallet_id: Number(v.wallet_id), category_id: Number(v.category_id),
    }),
  )
  return (
    <Panel title="Hóa đơn định kỳ" icon={CalendarClock}>
      <ListWithForm
        formTitle="Thêm hóa đơn"
        list={
          <>
            <ErrorNote error={pay.error ?? toggle.error} />
            <Query query={bills}>
              {(items) => items.length ? (
                <ul className="divide-y">
                  {items.map((bill) => (
                    <li key={bill.id} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                      {/* The name keeps a minimum width, so on a narrow screen the actions wrap below it. */}
                      <span className="min-w-0 grow basis-36">
                        <span className="block truncate font-medium">{bill.name}</span>
                        <span className="text-xs text-muted-foreground">Hạn {formatDate(bill.due_date)}</span>
                      </span>
                      <span className="ml-auto flex flex-wrap items-center justify-end gap-2">
                        <span className="font-semibold tabular-nums">{formatMoney(bill.amount)}</span>
                        {bill.is_active ? <DueBadge bill={bill} /> : <Badge variant="outline">Tạm tắt</Badge>}
                        {bill.is_active && !bill.is_paid_this_month && (
                          <Button size="xs" variant="outline" disabled={pay.isPending}
                            onClick={async () => (await confirmPay(bill)) && pay.mutate(bill.id)}>Trả</Button>
                        )}
                        <Button size="xs" variant="ghost" onClick={() => toggle.mutate(bill)}>{bill.is_active ? 'Tắt' : 'Bật'}</Button>
                        <DeleteButton label={bill.name} onDelete={() => deleteBill(bill.id)} />
                      </span>
                    </li>
                  ))}
                </ul>
              ) : <Empty>Chưa có hóa đơn định kỳ.</Empty>}
            </Query>
          </>
        }
        form={
          <form onSubmit={form.submit} className="grid gap-3 sm:grid-cols-2">
            <TextField form={form} field="name" label="Tên hóa đơn" placeholder="Netflix" />
            <MoneyField form={form} field="amount" label="Số tiền" />
            <TextField form={form} field="due_day" label="Ngày đến hạn (1–31)" type="number" min={1} max={31} />
            <SelectField form={form} field="wallet_id" label="Trả từ ví" options={wallets.map((w) => [w.id, w.name])} />
            <SelectField form={form} field="category_id" label="Danh mục" options={categories.filter((c) => c.type === 'expense').map((c) => [c.id, c.name])} />
            <SubmitRow form={form} label="Thêm hóa đơn" />
          </form>
        }
      />
    </Panel>
  )
}
