import { ArrowDownLeft, ArrowRightLeft, ArrowUpRight, Pencil, Trash2 } from 'lucide-react'

import { useCategories, useWallets } from '@/shared/api/queries'
import { useApiMutation } from '@/shared/api/useApiMutation'
import { Empty, ErrorNote } from '@/shared/components/feedback'
import { Button } from '@/shared/components/ui/button'
import { confirmPopup } from '@/shared/stores/popupStore'
import { formatDate, formatMoney } from '@/utils/format'
import { cn } from '@/utils/cn'

import { deleteTransaction } from '../api'
import { useUiStore } from '../store'

const STYLE = {
  expense: { icon: ArrowDownLeft, sign: '−', className: 'text-foreground', badge: 'bg-rose-100 text-rose-700' },
  income: { icon: ArrowUpRight, sign: '+', className: 'text-green-700', badge: 'bg-green-100 text-green-700' },
  transfer: { icon: ArrowRightLeft, sign: '', className: 'text-muted-foreground', badge: 'bg-sky-100 text-sky-700' },
}

export default function TransactionList({ items, editable = false }) {
  const wallets = useWallets()
  const categories = useCategories()
  const openEdit = useUiStore((state) => state.openEdit)
  const remove = useApiMutation(deleteTransaction)

  if (!items.length) return <Empty>Chưa có giao dịch nào.</Empty>
  const wallet = (id) => wallets.data?.find((item) => item.id === id)?.name ?? '…'
  const category = (id) => categories.data?.find((item) => item.id === id)?.name ?? '…'
  const confirmDelete = async (tx, title) => {
    const agreed = await confirmPopup({
      level: 'urgent',
      title: 'Xóa giao dịch này?',
      message: `“${title}” (${formatMoney(tx.amount)}) sẽ bị xóa và số dư ví được hoàn lại.`,
      confirmLabel: 'Xóa',
    })
    if (agreed) remove.mutate(tx.id)
  }

  return (
    <>
      <ErrorNote error={remove.error} />
      {/* From lg up ten rows share the height the panel has left, so a full page always fits. */}
      <ul className="divide-y lg:grid lg:min-h-0 lg:flex-1 lg:grid-rows-10">
        {items.map((tx) => {
          const style = STYLE[tx.type]
          const subtitle =
            tx.type === 'transfer'
              ? `${wallet(tx.wallet_id)} → ${wallet(tx.to_wallet_id)}`
              : `${category(tx.category_id)} · ${wallet(tx.wallet_id)}`
          const title = tx.note || (tx.type === 'transfer' ? 'Chuyển ví' : category(tx.category_id))
          return (
            <li key={tx.id} className="flex items-center gap-3 py-2.5 lg:min-h-0 lg:py-0">
              <span className={cn('flex size-9 shrink-0 items-center justify-center rounded-full lg:size-8', style.badge)}>
                <style.icon className="size-4" aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium lg:leading-tight">{title}</span>
                <span className="block truncate text-xs text-muted-foreground lg:leading-tight">
                  {formatDate(tx.transaction_date)} · {subtitle}
                </span>
              </span>
              <span className={cn('shrink-0 text-sm font-semibold tabular-nums', style.className)}>
                {style.sign}{formatMoney(tx.amount)}
              </span>
              {editable && (
                <span className="flex shrink-0">
                  <Button variant="ghost" size="icon-sm" aria-label={`Sửa ${title}`} onClick={() => openEdit(tx)}>
                    <Pencil />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    aria-label={`Xóa ${title}`}
                    disabled={remove.isPending}
                    onClick={() => confirmDelete(tx, title)}
                  >
                    <Trash2 />
                  </Button>
                </span>
              )}
            </li>
          )
        })}
      </ul>
    </>
  )
}
