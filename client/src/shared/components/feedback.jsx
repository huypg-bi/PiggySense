import { AlertCircle, LoaderCircle } from 'lucide-react'

import { errorMessage } from '@/shared/api/http'

export function ErrorNote({ error }) {
  if (!error) return null
  return (
    <p role="alert" className="flex items-start gap-2 text-sm text-red-700">
      <AlertCircle className="mt-0.5 size-4 shrink-0" />
      <span>{typeof error === 'string' ? error : errorMessage(error)}</span>
    </p>
  )
}

export function Loading({ label = 'Đang tải…' }) {
  return (
    <p role="status" className="flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground">
      <LoaderCircle className="size-4 animate-spin" /> {label}
    </p>
  )
}

export function Empty({ children }) {
  return <p className="py-6 text-center text-sm text-muted-foreground">{children}</p>
}

/** Renders loading / error states, then the data. */
export function Query({ query, children }) {
  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorNote error={query.error} />
  return children(query.data)
}
