import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'
import { AlertDialog } from 'radix-ui'
import { useRef } from 'react'

import { Button } from '@/shared/components/ui/button'
import { LEVEL_STYLES } from '@/shared/constants/levels'
import { useValidationPopup } from '@/shared/hooks/useValidationPopup'
import { usePopupStore } from '@/shared/stores/popupStore'
import { cn } from '@/utils/cn'

const ICONS = { ok: CircleCheck, warning: TriangleAlert, urgent: CircleAlert }

const FADE = 'data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:animate-in data-[state=open]:fade-in-0'

/** Renders the popup asked for through confirmPopup / alertPopup. Mounted once, at the root. */
export function PopupHost() {
  useValidationPopup()
  const { open, popup, answer } = usePopupStore()
  const action = useRef(null)
  if (!popup) return null
  const Icon = ICONS[popup.level]
  const lines = [popup.message].flat()

  return (
    <AlertDialog.Root open={open} onOpenChange={(next) => !next && answer(false)}>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className={cn('fixed inset-0 z-50 bg-black/50', FADE)} />
        <AlertDialog.Content
          // A question starts on "cancel"; a message has only its one button.
          onOpenAutoFocus={(event) => {
            if (popup.cancelLabel) return
            event.preventDefault()
            action.current?.focus()
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault()
            popup.returnFocus?.focus()
          }}
          className={cn(
            'fixed top-1/2 left-1/2 z-50 flex max-h-[calc(100%-2rem)] w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 -translate-y-1/2 flex-col items-center gap-3 overflow-y-auto rounded-xl border bg-card p-6 text-center shadow-lg',
            FADE,
            'data-[state=closed]:zoom-out-95 data-[state=open]:zoom-in-95',
          )}
        >
          <span className={cn('flex size-14 shrink-0 items-center justify-center rounded-full', LEVEL_STYLES[popup.level].chip)}>
            <Icon className="size-7" aria-hidden="true" />
          </span>
          <AlertDialog.Title className="text-lg font-bold break-words">{popup.title}</AlertDialog.Title>
          <AlertDialog.Description asChild>
            <div className="flex flex-col gap-1 text-sm break-words text-muted-foreground">
              {lines.map((line) => <p key={line}>{line}</p>)}
            </div>
          </AlertDialog.Description>
          <div className="mt-2 flex w-full gap-2">
            {popup.cancelLabel && (
              <AlertDialog.Cancel asChild>
                <Button variant="outline" className="flex-1">{popup.cancelLabel}</Button>
              </AlertDialog.Cancel>
            )}
            <AlertDialog.Action asChild>
              <Button
                ref={action}
                variant={popup.level === 'urgent' ? 'destructive' : 'default'}
                className="flex-1"
                onClick={() => answer(true)}
              >
                {popup.confirmLabel}
              </Button>
            </AlertDialog.Action>
          </div>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  )
}
