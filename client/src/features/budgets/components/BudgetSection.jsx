import { Target } from 'lucide-react'
import { useState } from 'react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { DeleteButton } from '@/shared/components/DeleteButton'
import { Empty, ErrorNote, Query } from '@/shared/components/feedback'
import { MoneyField, SelectField, SubmitRow } from '@/shared/components/formFields'
import { ListWithForm } from '@/shared/components/ListWithForm'
import { MoneyInput } from '@/shared/components/MoneyInput'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { useAddForm } from '@/shared/hooks/useAddForm'
import { toDigits, todayIso } from '@/utils/format'

import { createBudget, deleteBudget, updateBudgetLimit, useBudgets } from '../api'
import BudgetMeter from './BudgetMeter'

function BudgetRow({ budget }) {
  const [value, setValue] = useState(null)
  const save = useApiMutation(() => updateBudgetLimit(budget.id, value), {
    onSuccess: () => setValue(null),
  })
  return (
    <li className="flex flex-col gap-2 py-3">
      <BudgetMeter budget={budget}>
        <span className="flex items-center">
          <Button variant="link" size="xs" onClick={() => setValue(toDigits(budget.amount_limit))}>Đổi hạn mức</Button>
          <DeleteButton label={`ngân sách ${budget.category_name}`} onDelete={() => deleteBudget(budget.id)} />
        </span>
      </BudgetMeter>
      {value !== null && (
        <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
          <MoneyInput aria-label="Hạn mức mới" autoFocus value={value} onChange={setValue} required />
          <Button size="sm" type="submit">Lưu</Button>
          <Button size="sm" type="button" variant="ghost" onClick={() => setValue(null)}>Hủy</Button>
        </form>
      )}
      <ErrorNote error={save.error} />
    </li>
  )
}

export default function BudgetSection({ categories }) {
  const [year, month] = todayIso().split('-').map(Number)
  const budgets = useBudgets(month, year)
  const form = useAddForm({ category_id: '', limit: '' }, (v) =>
    createBudget({ category_id: Number(v.category_id), amount_limit: v.limit, month, year }),
  )
  const options = categories.filter((c) => c.type === 'expense').map((c) => [c.id, c.name])
  return (
    <Panel title={`Ngân sách tháng ${month}/${year}`} icon={Target}>
      <ListWithForm
        formTitle="Đặt ngân sách mới"
        list={
          <Query query={budgets}>
            {(items) => items.length
              ? <ul className="divide-y">{items.map((budget) => <BudgetRow key={budget.id} budget={budget} />)}</ul>
              : <Empty>Chưa đặt ngân sách cho tháng này.</Empty>}
          </Query>
        }
        form={
          <form onSubmit={form.submit} className="grid gap-3">
            <SelectField form={form} field="category_id" label="Danh mục" options={options} />
            <MoneyField form={form} field="limit" label="Hạn mức" />
            <SubmitRow form={form} label="Đặt ngân sách" />
          </form>
        }
      />
    </Panel>
  )
}
