import { NativeSelect } from '@/shared/components/NativeSelect'
import { Badge } from '@/shared/components/ui/badge'
import { Input } from '@/shared/components/ui/input'
import { TRANSACTION_TYPES } from '@/shared/constants/labels'
import { LEVEL_STYLES } from '@/shared/constants/levels'
import { cn } from '@/utils/cn'
import { formatDate, formatMoney } from '@/utils/format'

import { changeType, FLAG_LEVELS, FLAGS } from '../rows'

export default function ImportRow({ row, statementWallet, wallets, categories, update }) {
  const incoming = row.direction === 'in'
  const counterpartKey = incoming ? 'wallet_id' : 'to_wallet_id'
  // The row arrives with a catch-all category, so "needs a category" stays until the user picks one.
  const pickCategory = (id) =>
    update({ ...row, category_id: id, recurring_bill_id: null, flags: id ? row.flags.filter((flag) => flag !== 'needs_category') : row.flags })
  const messageLevel = row.flags.every((flag) => FLAG_LEVELS[flag] === 'ok') ? 'ok' : 'warning'
  return (
    <li className={cn('grid gap-2 py-3 sm:grid-cols-[auto_1fr_auto]', !row.selected && 'opacity-60')}>
      <input
        type="checkbox"
        className="mt-2 size-4"
        aria-label={`Chọn dòng ${row.row_number}`}
        checked={row.selected}
        onChange={(e) => update({ ...row, selected: e.target.checked })}
      />
      <div className="flex min-w-0 flex-col gap-1.5">
        <Input aria-label="Ghi chú" value={row.description} maxLength={500} onChange={(e) => update({ ...row, description: e.target.value })} />
        <div className="grid gap-2 sm:grid-cols-[9rem_1fr]">
          <NativeSelect aria-label="Loại" value={row.type} onChange={(e) => update(changeType(row, e.target.value, statementWallet))}>
            <option value={incoming ? 'income' : 'expense'}>{TRANSACTION_TYPES[incoming ? 'income' : 'expense']}</option>
            <option value="transfer">{TRANSACTION_TYPES.transfer}</option>
          </NativeSelect>
          {row.type === 'transfer' ? (
            <NativeSelect
              aria-label={incoming ? 'Từ ví' : 'Đến ví'}
              value={row[counterpartKey] ?? ''}
              onChange={(e) => update({ ...row, [counterpartKey]: Number(e.target.value) || null, replaces_transaction_id: null })}
            >
              <option value="">{incoming ? 'Từ ví nào?' : 'Đến ví nào?'}</option>
              {wallets.filter((w) => w.id !== statementWallet).map((w) => (
                <option key={w.id} value={w.id}>{incoming ? 'Từ ' : 'Đến '}{w.name}</option>
              ))}
            </NativeSelect>
          ) : (
            <NativeSelect aria-label="Danh mục" value={row.category_id ?? ''} onChange={(e) => pickCategory(Number(e.target.value) || null)}>
              <option value="">Chọn danh mục</option>
              {categories.filter((c) => c.type === row.type).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </NativeSelect>
          )}
        </div>
        <p className="truncate text-xs text-muted-foreground" title={row.raw_description}>
          Dòng {row.row_number} · gốc: {row.raw_description || '(trống)'}
        </p>
        {row.flags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {row.flags.map((flag) => <Badge key={flag} className={LEVEL_STYLES[FLAG_LEVELS[flag] ?? 'warning'].chip}>{FLAGS[flag]}</Badge>)}
          </div>
        )}
        {row.messages.map((message) => <p key={message} className={cn('text-xs', LEVEL_STYLES[messageLevel].text)}>{message}</p>)}
      </div>
      <div className="text-right">
        <p className={cn('font-semibold tabular-nums', incoming && 'text-green-700')}>
          {incoming ? '+' : '−'}{formatMoney(row.amount)}
        </p>
        <p className="text-xs text-muted-foreground">{formatDate(row.transaction_date)}</p>
      </div>
    </li>
  )
}
