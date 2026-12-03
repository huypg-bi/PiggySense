import { ChartColumn, ChartPie } from 'lucide-react'
import { useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { Empty, Query } from '@/shared/components/feedback'
import { Panel } from '@/shared/components/Panel'
import { cn } from '@/utils/cn'
import { formatCompact, formatMoney } from '@/utils/format'

import { useBreakdown, useCashflow } from '../api'

// Colour-blind-validated categorical order. Gray is reserved for the folded remainder.
const SLOTS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
const REST = '#b8aeb4'
const INCOME = SLOTS[0]
const EXPENSE = SLOTS[1]

/** Each category keeps its own slot where possible, so colors don't jump when amounts reorder. */
function assignColors(items) {
  const taken = new Set()
  const colors = new Map([[0, REST]])
  for (const item of [...items].sort((a, b) => a.category_id - b.category_id)) {
    if (item.category_id === 0) continue
    let slot = (item.category_id - 1) % SLOTS.length
    while (taken.has(slot)) slot = (slot + 1) % SLOTS.length
    taken.add(slot)
    colors.set(item.category_id, SLOTS[slot])
  }
  return colors
}

const tooltipStyle = { borderRadius: 8, border: '1px solid var(--border)', fontSize: 13 }
const tick = { fontSize: 12, fill: 'var(--muted-foreground)' }

function Donut({ data }) {
  if (!data.items.length) return <Empty>Tháng này chưa có khoản chi nào.</Empty>
  const colors = assignColors(data.items)
  const slices = data.items.map((item) => ({ ...item, value: Number(item.total) }))
  return (
    <div className="grid items-center gap-4 sm:grid-cols-[11rem_1fr]">
      <div className="relative h-44">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={slices} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} stroke="#fff" strokeWidth={2}>
              {slices.map((slice) => (
                <Cell key={slice.category_id} fill={colors.get(slice.category_id)} />
              ))}
            </Pie>
            <Tooltip formatter={(value) => formatMoney(value)} contentStyle={tooltipStyle} wrapperStyle={{ zIndex: 10 }} />
          </PieChart>
        </ResponsiveContainer>
        <p className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-muted-foreground">Tổng chi</span>
          <span className="font-bold">{formatCompact(data.total)}</span>
        </p>
      </div>
      <ul className="flex flex-col gap-1.5 text-sm">
        {data.items.map((item) => (
          <li key={item.category_id} className="flex items-center gap-2">
            <span className="size-2.5 shrink-0 rounded-sm" style={{ background: colors.get(item.category_id) }} />
            <span className="min-w-0 flex-1 truncate">{item.name}</span>
            <span className="tabular-nums">{formatMoney(item.total)}</span>
            <span className="w-11 text-right text-xs text-muted-foreground tabular-nums">{Math.round(item.percent)}%</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Flow({ data, view }) {
  const monthly = view === 'monthly'
  const rows = monthly
    ? data.monthly.map((m) => ({ label: `T${Number(m.month.slice(5, 7))}`, income: Number(m.income), expense: Number(m.expense) }))
    : data.daily.map((d) => ({ label: `${d.day.slice(8)}/${d.day.slice(5, 7)}`, expense: Number(d.expense) }))
  const axes = (
    <>
      <CartesianGrid vertical={false} stroke="var(--border)" />
      <XAxis dataKey="label" tick={tick} tickLine={false} axisLine={false} minTickGap={16} />
      <YAxis tick={tick} tickLine={false} axisLine={false} tickFormatter={formatCompact} width={52} />
      <Tooltip formatter={(value) => formatMoney(value)} contentStyle={tooltipStyle} />
    </>
  )
  return (
    <div className="h-60">
      <ResponsiveContainer width="100%" height="100%">
        {monthly ? (
          <BarChart data={rows} barGap={2}>
            {axes}
            <Legend itemSorter={null} iconSize={10} wrapperStyle={{ fontSize: 13 }} formatter={(value) => <span className="text-foreground">{value}</span>} />
            <Bar dataKey="income" name="Thu" fill={INCOME} radius={[4, 4, 0, 0]} maxBarSize={22} />
            <Bar dataKey="expense" name="Chi" fill={EXPENSE} radius={[4, 4, 0, 0]} maxBarSize={22} />
          </BarChart>
        ) : (
          <AreaChart data={rows}>
            {axes}
            <Area dataKey="expense" name="Chi" type="monotone" stroke={EXPENSE} strokeWidth={2} fill={EXPENSE} fillOpacity={0.15} />
          </AreaChart>
        )}
      </ResponsiveContainer>
    </div>
  )
}

export default function Charts() {
  const breakdown = useBreakdown()
  const cashflow = useCashflow()
  const [view, setView] = useState('monthly')
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Panel title="Chi theo danh mục (tháng này)" icon={ChartPie}>
        <Query query={breakdown}>{(data) => <Donut data={data} />}</Query>
      </Panel>
      <Panel
        title={view === 'monthly' ? 'Dòng tiền 6 tháng' : 'Chi mỗi ngày (30 ngày)'}
        icon={ChartColumn}
        action={
          <div className="flex gap-1 rounded-lg bg-muted p-1 text-xs">
            {[['monthly', 'Theo tháng'], ['daily', 'Theo ngày']].map(([key, label]) => (
              <button key={key} type="button" aria-pressed={view === key} onClick={() => setView(key)}
                className={cn('rounded-md px-2 py-1 font-medium text-muted-foreground', view === key && 'bg-card text-foreground shadow-sm')}>
                {label}
              </button>
            ))}
          </div>
        }
      >
        <Query query={cashflow}>{(data) => <Flow data={data} view={view} />}</Query>
      </Panel>
    </div>
  )
}
