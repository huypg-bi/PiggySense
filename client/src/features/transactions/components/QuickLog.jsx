import { useMutation } from '@tanstack/react-query'
import { ImageUp, LoaderCircle, Sparkles, X } from 'lucide-react'
import { useState } from 'react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { Field } from '@/shared/components/Field'
import { ErrorNote } from '@/shared/components/feedback'
import { Notice } from '@/shared/components/Notice'
import { Button } from '@/shared/components/ui/button'
import { formatMoney } from '@/utils/format'

import { analyseQuickLog, createTransaction, createTransactions } from '../api'
import TransactionForm from './TransactionForm'

export default function QuickLog({ wallets, categories, onSaved }) {
  const [text, setText] = useState('')
  const [image, setImage] = useState(null)
  const [split, setSplit] = useState(true)
  const extraction = useMutation({ mutationFn: analyseQuickLog })
  const result = extraction.data

  const saveOne = useApiMutation(
    (payload) => createTransaction({ ...payload, raw_metadata: result.draft.raw_metadata }),
    { onSuccess: onSaved },
  )
  const saveSplits = useApiMutation(createTransactions, { onSuccess: onSaved })

  const categoryName = (id) => categories.find((category) => category.id === id)?.name

  return (
    <div className="flex flex-col gap-3">
      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          extraction.mutate({ text, image })
        }}
      >
        <Field label="Kể cho heo nghe bạn vừa chi gì">
          {(id) => (
            <textarea
              id={id}
              rows={2}
              maxLength={500}
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder="trưa ăn bún bò 55k ví momo"
              className="w-full rounded-md border border-input bg-card p-2 text-sm outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50"
            />
          )}
        </Field>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" asChild>
            <label className="cursor-pointer">
              <ImageUp /> Ảnh hóa đơn
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                onChange={(event) => {
                  setImage(event.target.files[0] ?? null)
                  event.target.value = ''
                }}
              />
            </label>
          </Button>
          {image && (
            <span className="flex min-w-0 items-center gap-1 text-sm text-muted-foreground">
              <span className="max-w-40 truncate">{image.name}</span>
              <button type="button" onClick={() => setImage(null)} aria-label="Bỏ ảnh">
                <X className="size-4" />
              </button>
            </span>
          )}
          <Button type="submit" className="ml-auto" disabled={extraction.isPending || (!text.trim() && !image)}>
            {extraction.isPending ? <LoaderCircle className="animate-spin" /> : <Sparkles />}
            Phân tích
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Nội dung và ảnh được gửi tới Google Gemini để đọc. Chưa có gì được lưu cho tới khi bạn bấm lưu.
        </p>
      </form>
      <ErrorNote error={extraction.error} />

      {result && !extraction.isPending && (
        <div className="flex flex-col gap-3 border-t pt-3">
          {result.warnings.map((warning) => (
            <Notice key={warning} level="warning">{warning}</Notice>
          ))}

          {result.splits.length > 0 && (
            <label className="flex items-center gap-2 text-sm font-medium">
              <input type="checkbox" checked={split} onChange={(e) => setSplit(e.target.checked)} />
              Tách thành {result.splits.length} khoản theo danh mục
            </label>
          )}

          {result.splits.length > 0 && split ? (
            <>
              <ul className="divide-y rounded-md border">
                {result.splits.map((item, index) => (
                  <li key={index} className="flex justify-between gap-3 p-2 text-sm">
                    <span className="min-w-0">
                      <span className="block font-medium">{categoryName(item.category_id)}</span>
                      <span className="block truncate text-muted-foreground">{item.note}</span>
                    </span>
                    <span className="tabular-nums">{formatMoney(item.amount)}</span>
                  </li>
                ))}
              </ul>
              <p className="flex justify-between text-sm font-semibold">
                <span>Tổng</span>
                <span className="tabular-nums">{formatMoney(result.splits_total)}</span>
              </p>
              <ErrorNote error={saveSplits.error} />
              <Button onClick={() => saveSplits.mutate(result.splits)} disabled={saveSplits.isPending}>
                {saveSplits.isPending && <LoaderCircle className="animate-spin" />}
                Lưu {result.splits.length} khoản
              </Button>
            </>
          ) : (
            <TransactionForm
              key={extraction.submittedAt}
              initial={result.draft}
              wallets={wallets}
              categories={categories}
              onSubmit={saveOne.mutate}
              pending={saveOne.isPending}
              error={saveOne.error}
              submitLabel="Xác nhận và lưu"
            />
          )}
        </div>
      )}
    </div>
  )
}
