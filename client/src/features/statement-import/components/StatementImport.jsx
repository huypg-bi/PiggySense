import { useMutation } from '@tanstack/react-query'
import { FileSpreadsheet, LoaderCircle, Upload } from 'lucide-react'
import { useState } from 'react'

import { useCategories, useWallets } from '@/shared/api/queries'
import { useApiMutation } from '@/shared/api/useApiMutation'
import { Field } from '@/shared/components/Field'
import { Empty, ErrorNote, Loading } from '@/shared/components/feedback'
import { NativeSelect } from '@/shared/components/NativeSelect'
import { Notice } from '@/shared/components/Notice'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { PATHS } from '@/shared/constants/routes'

import { commitStatement, previewStatement } from '../api'
import ImportPreview from './ImportPreview'

export default function StatementImport() {
  const wallets = useWallets()
  const categories = useCategories()
  const [walletId, setWalletId] = useState('')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)

  const analyse = useMutation({
    mutationFn: () => previewStatement(file, walletId || wallets.data[0].id),
    onSuccess: setPreview,
  })
  const commit = useApiMutation((rows) => commitStatement(preview.filename, rows), {
    onSuccess: () => setPreview(null),
  })

  if (wallets.isPending || categories.isPending) return <Loading />
  if (!wallets.data?.length) return <Empty>Hãy tạo ví ở trang <a className="underline" href={`#${PATHS.planning}`}>Kế hoạch</a> trước.</Empty>

  return (
    <div className="flex flex-col gap-4">
      <Panel title="Nhập sao kê ngân hàng / ví" icon={FileSpreadsheet}>
        <form
          className="grid items-end gap-3 sm:grid-cols-[1fr_1.5fr_auto]"
          onSubmit={(e) => {
            e.preventDefault()
            commit.reset()
            analyse.mutate()
          }}
        >
          <Field label="Sao kê của ví">
            {(id) => (
              <NativeSelect id={id} value={walletId || wallets.data[0].id} onChange={(e) => setWalletId(e.target.value)}>
                {wallets.data.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </NativeSelect>
            )}
          </Field>
          <Field label="File .csv hoặc .xlsx (tối đa 5 MB, 1000 dòng)">
            {(id) => <Input id={id} type="file" accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files[0] ?? null)} />}
          </Field>
          <Button type="submit" disabled={!file || analyse.isPending}>
            {analyse.isPending ? <LoaderCircle className="animate-spin" /> : <Upload />} Xem trước
          </Button>
        </form>
        <div className="mt-3"><ErrorNote error={analyse.error} /></div>
        <p className="mt-2 text-xs text-muted-foreground">
          File cần có cột Ngày, Nội dung và Số tiền (hoặc Ghi nợ / Ghi có). Chưa có gì được lưu ở bước xem trước.
        </p>
      </Panel>

      {commit.isSuccess && !preview && (
        <Notice level="ok" role="status">
          Đã lưu {commit.data.created} giao dịch
          {commit.data.merged > 0 && `, gộp ${commit.data.merged} bản ghi cũ`}
          {commit.data.skipped_duplicates > 0 && `, bỏ qua ${commit.data.skipped_duplicates} dòng trùng`}.
        </Notice>
      )}

      {preview && (
        <ImportPreview
          preview={preview}
          setPreview={setPreview}
          commit={commit}
          wallets={wallets.data}
          categories={categories.data ?? []}
        />
      )}
    </div>
  )
}
