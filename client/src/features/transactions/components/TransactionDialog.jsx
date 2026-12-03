import { PenLine, Sparkles } from 'lucide-react'

import { useCategories, useWallets } from '@/shared/api/queries'
import { useApiMutation } from '@/shared/api/useApiMutation'
import { Empty, Loading } from '@/shared/components/feedback'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/shared/components/ui/dialog'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { PATHS } from '@/shared/constants/routes'

import { createTransaction, updateTransaction } from '../api'
import { useUiStore } from '../store'
import QuickLog from './QuickLog'
import TransactionForm from './TransactionForm'

function DialogBody({ editing, tab, close }) {
  const wallets = useWallets()
  const categories = useCategories()
  const save = useApiMutation(
    (payload) =>
      editing ? updateTransaction(editing.id, payload) : createTransaction(payload),
    { onSuccess: close },
  )

  if (wallets.isPending || categories.isPending) return <Loading />
  if (!wallets.data?.length) {
    return <Empty>Hãy tạo ít nhất một ví ở trang <a className="underline" href={`#${PATHS.planning}`} onClick={close}>Kế hoạch</a>.</Empty>
  }

  const form = (
    <TransactionForm
      initial={editing}
      wallets={wallets.data}
      categories={categories.data ?? []}
      onSubmit={save.mutate}
      pending={save.isPending}
      error={save.error}
      submitLabel={editing ? 'Cập nhật' : 'Lưu giao dịch'}
    />
  )
  if (editing) return form

  return (
    <Tabs defaultValue={tab}>
      <TabsList className="w-full">
        <TabsTrigger value="manual"><PenLine /> Nhập tay</TabsTrigger>
        <TabsTrigger value="ai"><Sparkles /> AI nhập nhanh</TabsTrigger>
      </TabsList>
      <TabsContent value="manual" className="pt-2">{form}</TabsContent>
      <TabsContent value="ai" className="pt-2">
        <QuickLog wallets={wallets.data} categories={categories.data ?? []} onSaved={close} />
      </TabsContent>
    </Tabs>
  )
}

export default function TransactionDialog() {
  const dialog = useUiStore((state) => state.dialog)
  const close = useUiStore((state) => state.closeDialog)
  return (
    <Dialog open={dialog !== null} onOpenChange={(open) => !open && close()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{dialog?.editing ? 'Sửa giao dịch' : 'Thêm giao dịch'}</DialogTitle>
          <DialogDescription>Số dư ví được cập nhật ngay khi lưu.</DialogDescription>
        </DialogHeader>
        {dialog && <DialogBody editing={dialog.editing} tab={dialog.tab} close={close} />}
      </DialogContent>
    </Dialog>
  )
}
