import { Input } from '@/shared/components/ui/input'
import { digitsOnly, groupDigits } from '@/utils/format'

/** VND input that shows grouped digits and reports plain digits. */
export function MoneyInput({ value, onChange, ...props }) {
  return (
    <Input
      inputMode="numeric"
      autoComplete="off"
      value={groupDigits(value)}
      onChange={(event) => onChange(digitsOnly(event.target.value))}
      {...props}
    />
  )
}
