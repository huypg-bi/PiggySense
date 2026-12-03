import { useId } from 'react'

import { Label } from '@/shared/components/ui/label'
import { cn } from '@/utils/cn'

export function Field({ label, children, className }) {
  const id = useId()
  return (
    <div className={cn('flex flex-col gap-1.5', className)}>
      <Label htmlFor={id}>{label}</Label>
      {children(id)}
    </div>
  )
}
