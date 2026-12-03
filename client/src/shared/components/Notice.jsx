import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

import { LEVEL_STYLES } from '@/shared/constants/levels'
import { cn } from '@/utils/cn'

const ICONS = { ok: CircleCheck, warning: TriangleAlert, urgent: CircleAlert }

/** A coloured message box. The icon repeats the level, so colour is never the only signal. */
export function Notice({ level, role, className, children }) {
  const Icon = ICONS[level]
  return (
    <div role={role} className={cn('flex items-start gap-2 rounded-lg border p-3 text-sm', LEVEL_STYLES[level].box, className)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}
