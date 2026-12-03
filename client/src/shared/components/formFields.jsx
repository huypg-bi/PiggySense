// Inputs bound to a `useAddForm` object; `field` is the key in its values.
import { Plus } from 'lucide-react'

import { Field } from '@/shared/components/Field'
import { ErrorNote } from '@/shared/components/feedback'
import { MoneyInput } from '@/shared/components/MoneyInput'
import { NativeSelect } from '@/shared/components/NativeSelect'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'

export function TextField({ form, field, label, ...props }) {
  return (
    <Field label={label}>
      {(id) => <Input id={id} value={form.values[field]} onChange={(e) => form.set({ [field]: e.target.value })} required {...props} />}
    </Field>
  )
}

export function MoneyField({ form, field, label, required = true }) {
  return (
    <Field label={label}>
      {(id) => <MoneyInput id={id} value={form.values[field]} onChange={(value) => form.set({ [field]: value })} required={required} />}
    </Field>
  )
}

/** `options` is a list of [value, text] pairs. */
export function SelectField({ form, field, label, options }) {
  return (
    <Field label={label}>
      {(id) => (
        <NativeSelect id={id} value={form.values[field]} onChange={(e) => form.set({ [field]: e.target.value })} required>
          <option value="">Chọn…</option>
          {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </NativeSelect>
      )}
    </Field>
  )
}

export function SubmitRow({ form, label }) {
  return (
    <div className="flex flex-col gap-2 sm:col-span-full">
      <ErrorNote error={form.save.error} />
      <Button type="submit" variant="outline" disabled={form.save.isPending}><Plus /> {label}</Button>
    </div>
  )
}
