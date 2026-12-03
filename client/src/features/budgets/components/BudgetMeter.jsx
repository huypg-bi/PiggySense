import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

import { LEVEL_STYLES } from '@/shared/constants/levels'
import { formatMoney } from '@/utils/format'
import { cn } from '@/utils/cn'

// Status is always icon + words, never colour alone.
const STATES = {
  ok: { icon: CircleCheck, label: 'Ổn', ...LEVEL_STYLES.ok },
  warning: { icon: TriangleAlert, label: 'Sắp chạm', ...LEVEL_STYLES.warning },
  exceeded: { icon: CircleAlert, label: 'Vượt mức', ...LEVEL_STYLES.urgent },
}

export default function BudgetMeter({ budget, children }) {
  const state = STATES[budget.state]
  const percent = Number(budget.percent_used)
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="min-w-0 truncate font-medium">{budget.category_name}</span>
        <span className={cn('flex shrink-0 items-center gap-1 text-xs font-medium', state.text)}>
          <state.icon className="size-3.5" /> {state.label} · {Math.round(percent)}%
        </span>
      </div>
      <div
        role="meter"
        aria-label={`Đã dùng ngân sách ${budget.category_name}`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.min(Math.round(percent), 100)}
        className="h-2 overflow-hidden rounded-full bg-muted"
      >
        <div className={cn('h-full rounded-full', state.bar)} style={{ width: `${Math.min(percent, 100)}%` }} />
      </div>
      <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
        <span>{formatMoney(budget.spent)} / {formatMoney(budget.amount_limit)}</span>
        {children}
      </div>
    </div>
  )
}
