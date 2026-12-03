import { Tags } from 'lucide-react'

import { DeleteButton } from '@/shared/components/DeleteButton'
import { Empty } from '@/shared/components/feedback'
import { SelectField, SubmitRow, TextField } from '@/shared/components/formFields'
import { ListWithForm } from '@/shared/components/ListWithForm'
import { Panel } from '@/shared/components/Panel'
import { Badge } from '@/shared/components/ui/badge'
import { useAddForm } from '@/shared/hooks/useAddForm'

import { createCategory, deleteCategory } from '../api'
import { DEFAULT_COLOR } from '../constants'
import ColorPicker from './ColorPicker'

export default function CategorySection({ categories }) {
  const form = useAddForm({ name: '', type: 'expense', color: DEFAULT_COLOR }, createCategory)
  const own = categories.filter((c) => !c.is_system)
  return (
    <Panel title="Danh mục riêng của bạn" icon={Tags}>
      <ListWithForm
        formTitle="Thêm danh mục"
        list={
          own.length ? (
            <ul className="divide-y">
              {own.map((category) => (
                <li key={category.id} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                  <span className="size-4 rounded-full border border-black/15" style={{ background: category.color }} />
                  <span className="flex-1">{category.name}</span>
                  <Badge variant="outline">{category.type === 'expense' ? 'Chi' : 'Thu'}</Badge>
                  <DeleteButton label={category.name} onDelete={() => deleteCategory(category.id)} />
                </li>
              ))}
            </ul>
          ) : <Empty>Đang dùng các danh mục mặc định.</Empty>
        }
        form={
          <form onSubmit={form.submit} className="grid gap-3">
            <TextField form={form} field="name" label="Tên danh mục" placeholder="Thú cưng" />
            <SelectField form={form} field="type" label="Loại" options={[['expense', 'Chi'], ['income', 'Thu']]} />
            <ColorPicker value={form.values.color} onChange={(color) => form.set({ color })} />
            <SubmitRow form={form} label="Thêm danh mục" />
          </form>
        }
      />
    </Panel>
  )
}
