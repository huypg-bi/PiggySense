import { History, Plus } from 'lucide-react'
import { useState } from 'react'

import { useCategories, useWallets } from '@/shared/api/queries'
import { Field } from '@/shared/components/Field'
import { Query } from '@/shared/components/feedback'
import { NativeSelect } from '@/shared/components/NativeSelect'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { TRANSACTION_TYPES } from '@/shared/constants/labels'
import { cn } from '@/utils/cn'

import { useTransactions } from '../api'
import { useUiStore } from '../store'
import TransactionList from './TransactionList'

const PAGE = 10
const EMPTY = { date_from: '', date_to: '', wallet_id: '', category_id: '', type: '' }

export default function TransactionHistory({ className }) {
  const [filters, setFilters] = useState(EMPTY)
  const [offset, setOffset] = useState(0)
  const wallets = useWallets()
  const categories = useCategories()
  const openNew = useUiStore((state) => state.openNew)

  const params = { limit: PAGE, offset }
  for (const [key, value] of Object.entries(filters)) if (value) params[key] = value
  const transactions = useTransactions(params)

  const set = (patch) => {
    setFilters((current) => ({ ...current, ...patch }))
    setOffset(0)
  }
  const select = (key, label, options) => (
    <Field label={label}>
      {(id) => (
        <NativeSelect id={id} value={filters[key]} onChange={(e) => set({ [key]: e.target.value })}>
          <option value="">Tất cả</option>
          {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </NativeSelect>
      )}
    </Field>
  )
  const date = (key, label) => (
    <Field label={label}>
      {(id) => <Input id={id} type="date" value={filters[key]} onChange={(e) => set({ [key]: e.target.value })} />}
    </Field>
  )

  return (
    <Panel
      title="Giao dịch"
      icon={History}
      action={<Button size="sm" onClick={() => openNew()}><Plus /> Thêm</Button>}
      className={cn('lg:gap-3 lg:py-4', className)}
      contentClassName="lg:flex lg:min-h-0 lg:flex-1 lg:flex-col"
    >
      <div className="mb-4 grid gap-3 sm:grid-cols-3 lg:mb-2 lg:grid-cols-5">
        {date('date_from', 'Từ ngày')}
        {date('date_to', 'Đến ngày')}
        {select('type', 'Loại', Object.entries(TRANSACTION_TYPES))}
        {select('wallet_id', 'Ví', (wallets.data ?? []).map((w) => [w.id, w.name]))}
        {select('category_id', 'Danh mục', (categories.data ?? []).map((c) => [c.id, c.name]))}
      </div>
      <Query query={transactions}>
        {(page) => (
          <>
            <TransactionList items={page.items} editable />
            <div className="mt-3 flex items-center justify-between text-sm text-muted-foreground lg:mt-auto lg:pt-2">
              <span>
                {page.total ? `${page.offset + 1}–${page.offset + page.items.length} / ${page.total}` : '0 giao dịch'}
              </span>
              <span className="flex gap-2">
                <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Trước</Button>
                <Button variant="outline" size="sm" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)}>Sau</Button>
              </span>
            </div>
          </>
        )}
      </Query>
    </Panel>
  )
}
