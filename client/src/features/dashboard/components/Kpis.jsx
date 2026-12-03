import { ArrowDownRight, ArrowUpRight, Landmark, ReceiptText } from 'lucide-react'

import { Card } from '@/shared/components/ui/card'
import { formatMoney } from '@/utils/format'

export default function Kpis({ summary }) {
  const items = [
    { label: 'Tiền dùng được', value: summary.total_liquid_balance, icon: Landmark, hint: `Tổng tài sản ròng ${formatMoney(summary.total_balance)}` },
    { label: 'Thu tháng này', value: summary.month_income, icon: ArrowUpRight, hint: 'Không gồm chuyển ví' },
    { label: 'Chi tháng này', value: summary.month_expense, icon: ArrowDownRight, hint: 'Không gồm chuyển ví' },
    { label: 'Hóa đơn chưa trả', value: summary.unpaid_recurring_bills_total, icon: ReceiptText, hint: `${summary.unpaid_recurring_bills.length} khoản trong tháng` },
  ]
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {items.map(({ label, value, icon: Icon, hint }) => (
        <Card key={label} className="gap-1 p-4">
          <p className="flex items-center justify-between text-sm text-muted-foreground">
            {label} <Icon className="size-4 text-primary" aria-hidden="true" />
          </p>
          <p className="text-2xl font-bold">{formatMoney(value)}</p>
          <p className="text-xs text-muted-foreground">{hint}</p>
        </Card>
      ))}
    </div>
  )
}
