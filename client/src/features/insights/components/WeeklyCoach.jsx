import { useMutation } from '@tanstack/react-query'
import { Bot, Lightbulb, LoaderCircle } from 'lucide-react'
import { useState } from 'react'

import { ErrorNote } from '@/shared/components/feedback'
import { Panel } from '@/shared/components/Panel'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { LEVEL_STYLES } from '@/shared/constants/levels'
import { cn } from '@/utils/cn'
import { formatDate, formatMoney } from '@/utils/format'

import { fetchWeeklyCoach } from '../api'

const TONES = [['professional', 'Cố vấn chuyên nghiệp'], ['roast', 'Khịa thực tế 🔥']]

export default function WeeklyCoach() {
  const [tone, setTone] = useState('professional')
  const [reports, setReports] = useState({})
  // On demand only: each run is a Gemini request.
  const ask = useMutation({
    mutationFn: fetchWeeklyCoach,
    onSuccess: (data) => setReports((current) => ({ ...current, [data.tone]: data })),
  })
  const report = reports[tone]

  return (
    <Panel title="Huấn luyện viên chi tiêu tuần" icon={Bot}>
      <div className="flex flex-col gap-3">
        <div role="radiogroup" aria-label="Giọng điệu" className="grid grid-cols-2 gap-1 rounded-lg bg-muted p-1 text-sm">
          {TONES.map(([key, label]) => (
            <button key={key} type="button" role="radio" aria-checked={tone === key} onClick={() => setTone(key)}
              className={cn('rounded-md py-1.5 font-medium text-muted-foreground', tone === key && 'bg-card text-foreground shadow-sm')}>
              {label}
            </button>
          ))}
        </div>

        {report && (
          <div className="flex flex-col gap-2 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              {report.ai_generated
                ? <Badge variant="secondary">Nhận xét bởi AI</Badge>
                : <Badge className={LEVEL_STYLES.warning.chip}>Bản tóm tắt tự động (AI đang bận)</Badge>}
              <span className="text-xs text-muted-foreground">
                {formatDate(report.stats.period_start)} – {formatDate(report.stats.period_end)}
              </span>
            </div>
            <p className="text-base font-semibold">{report.headline}</p>
            <ul className="list-disc space-y-1 pl-5">
              {report.feedback.map((line) => <li key={line}>{line}</li>)}
            </ul>
            {report.tips.length > 0 && (
              <ul className="space-y-1 rounded-lg bg-secondary p-3">
                {report.tips.map((tip) => (
                  <li key={tip} className="flex gap-2"><Lightbulb className="mt-0.5 size-4 shrink-0 text-primary" /> {tip}</li>
                ))}
              </ul>
            )}
            <p className="text-xs text-muted-foreground">
              Số liệu từ cơ sở dữ liệu: chi {formatMoney(report.stats.week_expense)} / 7 ngày, trung bình trước đó{' '}
              {formatMoney(report.stats.weekly_average_expense)} (không tính hóa đơn định kỳ).
            </p>
          </div>
        )}

        <ErrorNote error={ask.error} />
        <Button onClick={() => ask.mutate(tone)} disabled={ask.isPending}>
          {ask.isPending ? <LoaderCircle className="animate-spin" /> : <Bot />}
          {report ? 'Phân tích lại' : 'Phân tích 7 ngày qua'}
        </Button>
        <p className="text-xs text-muted-foreground">Chỉ số tổng theo danh mục được gửi tới Google Gemini.</p>
      </div>
    </Panel>
  )
}
