import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { cn } from '@/utils/cn'

export function Panel({ title, icon: Icon, action, children, className, contentClassName }) {
  return (
    <Card className={cn('min-w-0 gap-4 py-5', className)}>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 px-5">
        <CardTitle className="flex items-center gap-2 text-base">
          {Icon && <Icon className="size-4 text-primary" aria-hidden="true" />}
          {title}
        </CardTitle>
        {action}
      </CardHeader>
      <CardContent className={cn('px-5', contentClassName)}>{children}</CardContent>
    </Card>
  )
}
