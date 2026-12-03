import { Trash2 } from 'lucide-react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { ErrorNote } from '@/shared/components/feedback'
import { Button } from '@/shared/components/ui/button'
import { confirmPopup } from '@/shared/stores/popupStore'

export function DeleteButton({ label, onDelete }) {
  const remove = useApiMutation(onDelete)
  const confirmDelete = async () => {
    const agreed = await confirmPopup({
      level: 'urgent',
      title: `Xóa “${label}”?`,
      message: 'Xóa rồi sẽ không khôi phục được.',
      confirmLabel: 'Xóa',
    })
    if (agreed) remove.mutate()
  }
  return (
    <>
      <Button variant="ghost" size="icon-sm" aria-label={`Xóa ${label}`} disabled={remove.isPending} onClick={confirmDelete}>
        <Trash2 />
      </Button>
      {remove.error && <span className="basis-full"><ErrorNote error={remove.error} /></span>}
    </>
  )
}
