import { Droplets, Repeat } from 'lucide-react'

import { Query } from '@/shared/components/feedback'
import { Notice } from '@/shared/components/Notice'
import { Panel } from '@/shared/components/Panel'
import { formatMoney } from '@/utils/format'

import { useLeaks } from '../api'

export default function LeakReport({ className }) {
  const leaks = useLeaks()
  return (
    <Panel title="Rò rỉ tài chính" icon={Droplets} className={className} contentClassName="flex min-h-0 flex-1 flex-col">
      <Query query={leaks}>
        {(report) =>
          report.items.length ? (
            <div className="flex min-h-0 flex-1 flex-col gap-3">
              <Notice level="warning">
                Nếu giữ nhịp này, các khoản dưới đây ngốn khoảng
                <span className="block text-2xl font-bold">{formatMoney(report.total_projected_yearly_cost)}/năm</span>
                <span className="text-xs">Dựa trên {report.analysed_days} ngày gần nhất.</span>
              </Notice>
              <ul className="min-h-0 flex-1 divide-y overflow-y-auto">
                {report.items.map((leak) => (
                  <li key={`${leak.kind}-${leak.title}`} className="py-2.5 text-sm">
                    <div className="flex items-start justify-between gap-3">
                      <span className="flex min-w-0 items-center gap-2 font-medium">
                        {leak.kind === 'subscription' ? <Repeat className="size-4 shrink-0 text-primary" /> : <Droplets className="size-4 shrink-0 text-primary" />}
                        <span className="truncate">{leak.title}</span>
                      </span>
                      <span className="shrink-0 font-semibold tabular-nums">{formatMoney(leak.projected_yearly_cost)}/năm</span>
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {leak.kind === 'subscription'
                        ? `Đăng ký định kỳ · ${formatMoney(leak.monthly_estimate)}/tháng`
                        : `${leak.occurrences} lần, trung bình ${formatMoney(leak.average_amount)} · ~${formatMoney(leak.monthly_estimate)}/tháng`}
                    </p>
                    {leak.merchants.length > 0 && (
                      <p className="truncate text-xs text-muted-foreground">
                        Nhiều nhất: {leak.merchants.map((m) => `${m.name} (${m.occurrences})`).join(', ')}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <Notice level="ok">Chưa phát hiện khoản rò rỉ nào. Giỏi lắm!</Notice>
          )
        }
      </Query>
    </Panel>
  )
}
