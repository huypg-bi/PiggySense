import { CalendarClock } from 'lucide-react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { ErrorNote } from '@/shared/components/feedback'
import { Notice } from '@/shared/components/Notice'
import { Panel } from '@/shared/components/Panel'
import { SeeAllLink } from '@/shared/components/SeeAllLink'
import { Button } from '@/shared/components/ui/button'
import { PATHS } from '@/shared/constants/routes'
import { formatDate, formatMoney } from '@/utils/format'

import { payBill } from '../api'
import { confirmPay } from '../confirmPay'
import DueBadge from './DueBadge'

export default function UpcomingBills({ bills, className }) {
  const pay = useApiMutation(payBill)
  return (
    <Panel
      title="Hóa đơn chưa trả"
      icon={CalendarClock}
      action={<SeeAllLink path={PATHS.bills} />}
      className={className}
      contentClassName="min-h-0 flex-1 overflow-y-auto"
    >
      <ErrorNote error={pay.error} />
      {bills.length ? (
        <ul className="divide-y">
          {bills.map((bill) => (
            <li key={bill.id} className="flex items-center gap-3 py-3 text-sm">
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{bill.name}</span>
                <span className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  Hạn {formatDate(bill.due_date)} <DueBadge bill={bill} />
                </span>
              </span>
              <span className="font-semibold tabular-nums">{formatMoney(bill.amount)}</span>
              <Button
                size="sm"
                variant="outline"
                disabled={pay.isPending}
                onClick={async () => (await confirmPay(bill)) && pay.mutate(bill.id)}
              >
                Đã trả
              </Button>
            </li>
          ))}
        </ul>
      ) : (
        <Notice level="ok">Bạn đã trả hết hóa đơn trong tháng 🎉</Notice>
      )}
    </Panel>
  )
}
