import { LoaderCircle } from 'lucide-react'

import { ErrorNote } from '@/shared/components/feedback'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { formatMoney } from '@/utils/format'

import { isComplete } from '../rows'
import ImportRow from './ImportRow'

export default function ImportPreview({ preview, setPreview, commit, wallets, categories }) {
  const selected = preview.rows.filter((row) => row.selected)
  const incomplete = selected.filter((row) => !isComplete(row))
  const updateRow = (next) =>
    setPreview((current) => ({
      ...current,
      rows: current.rows.map((item) => (item.fingerprint === next.fingerprint ? next : item)),
    }))

  return (
    <Panel title={`Xem trước: ${preview.filename}`}>
      <p className="text-sm text-muted-foreground">
        {preview.rows.length} dòng · tiền vào {formatMoney(preview.total_in)} · tiền ra {formatMoney(preview.total_out)}
        {preview.skipped.length > 0 && ` · bỏ qua ${preview.skipped.length} dòng không đọc được (${preview.skipped.map((s) => s.row_number).join(', ')})`}
      </p>
      <ul className="divide-y">
        {preview.rows.map((row) => (
          <ImportRow
            key={row.fingerprint}
            row={row}
            statementWallet={preview.wallet_id}
            wallets={wallets}
            categories={categories}
            update={updateRow}
          />
        ))}
      </ul>
      <div className="sticky bottom-0 mt-3 flex flex-col gap-2 border-t bg-card pt-3">
        <ErrorNote error={commit.error} />
        {incomplete.length > 0 && <ErrorNote error={`Dòng ${incomplete.map((r) => r.row_number).join(', ')} còn thiếu ví hoặc danh mục.`} />}
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={() => setPreview(null)}>Hủy</Button>
          <Button disabled={!selected.length || incomplete.length > 0 || commit.isPending} onClick={() => commit.mutate(selected)}>
            {commit.isPending && <LoaderCircle className="animate-spin" />}
            Lưu {selected.length} giao dịch
          </Button>
        </div>
      </div>
    </Panel>
  )
}
