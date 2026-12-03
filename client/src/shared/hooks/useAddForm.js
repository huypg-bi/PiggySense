import { useState } from 'react'

import { useApiMutation } from '@/shared/api/useApiMutation'

/** A small add-form: values reset after a successful save. */
export function useAddForm(initial, request) {
  const [values, setValues] = useState(initial)
  const save = useApiMutation(request, { onSuccess: () => setValues(initial) })
  return {
    values,
    set: (patch) => setValues((current) => ({ ...current, ...patch })),
    save,
    submit: (event) => {
      event.preventDefault()
      save.mutate(values)
    },
  }
}
