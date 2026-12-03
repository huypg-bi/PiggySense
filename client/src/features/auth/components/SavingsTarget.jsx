import { PiggyBank } from 'lucide-react'
import { useState } from 'react'

import { useApiMutation } from '@/shared/api/useApiMutation'
import { ErrorNote } from '@/shared/components/feedback'
import { MoneyInput } from '@/shared/components/MoneyInput'
import { Panel } from '@/shared/components/Panel'
import { Button } from '@/shared/components/ui/button'
import { toDigits } from '@/utils/format'

import { updateSavingsTarget } from '../api'

export default function SavingsTarget({ me }) {
  const [value, setValue] = useState(toDigits(me.monthly_savings_target))
  const save = useApiMutation(() => updateSavingsTarget(value || '0'))
  return (
    <Panel title="Mục tiêu tiết kiệm mỗi tháng" icon={PiggyBank}>
      <form className="flex flex-col gap-2" onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
        <div className="flex max-w-md gap-2">
          <MoneyInput aria-label="Mục tiêu tiết kiệm (₫)" value={value} onChange={setValue} />
          <Button type="submit" disabled={save.isPending}>Lưu</Button>
        </div>
        <p className="text-xs text-muted-foreground">Số này được giữ riêng khi tính “chi an toàn hôm nay”.</p>
        <ErrorNote error={save.error} />
      </form>
    </Panel>
  )
}
