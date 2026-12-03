import { CalendarDays } from 'lucide-react'

import { Notice } from '@/shared/components/Notice'
import { Card } from '@/shared/components/ui/card'
import { MOOD_LEVELS } from '@/shared/constants/levels'
import { cn } from '@/utils/cn'
import { formatDate, formatMoney, givenName } from '@/utils/format'

/** Today's safe-to-spend figure, with a slot on the right for the mascot. */
export default function Hero({ summary, fullName, aside }) {
  return (
    <Card className="grid grid-cols-1 gap-0 overflow-hidden py-0 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
      <div className="flex min-w-0 flex-col justify-center gap-4 p-6">
        <div>
          <p className="text-3xl font-bold tracking-tight break-words sm:text-4xl">Chào {givenName(fullName)} 👋</p>
          <h1 className="mt-5 text-base font-medium">Hôm nay bạn có thể chi an toàn</h1>
          <p className={cn('text-4xl font-bold tracking-tight sm:text-5xl', Number(summary.safe_to_spend_today) <= 0 && 'text-destructive')}>
            {formatMoney(summary.safe_to_spend_today)}
          </p>
          <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
            <CalendarDays className="size-4" />
            Còn {summary.remaining_days_in_month} ngày trong tháng · tính đến {formatDate(summary.as_of)}
          </p>
        </div>
        <ul className="flex flex-col gap-2">
          {summary.mood_reasons.map((reason) => (
            <li key={reason}>
              <Notice level={MOOD_LEVELS[summary.mascot_mood]}>{reason}</Notice>
            </li>
          ))}
        </ul>
        <p className="text-xs text-muted-foreground">
          Mức bình thường: {formatMoney(summary.daily_baseline)}/ngày · đã trừ hóa đơn chưa trả{' '}
          {formatMoney(summary.unpaid_recurring_bills_total)} và mục tiêu tiết kiệm{' '}
          {formatMoney(summary.monthly_savings_target)}
        </p>
      </div>

      {aside}
    </Card>
  )
}
