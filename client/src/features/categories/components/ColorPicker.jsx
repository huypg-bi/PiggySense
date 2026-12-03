import { Check } from 'lucide-react'

import { cn } from '@/utils/cn'

import { BASIC_COLORS } from '../constants'

/** A handful of named colours instead of the system colour dialog. */
export default function ColorPicker({ value, onChange }) {
  const selected = BASIC_COLORS.find((color) => color.value === value)
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">Màu: {selected?.name}</legend>
      <div className="grid grid-cols-6 justify-items-center gap-2">
        {BASIC_COLORS.map((color) => (
          <label key={color.value} title={color.name} className="cursor-pointer">
            <input
              type="radio"
              name="category-color"
              aria-label={color.name}
              checked={value === color.value}
              onChange={() => onChange(color.value)}
              className="peer sr-only"
            />
            <span
              className="flex size-9 items-center justify-center rounded-full border border-black/15 peer-checked:ring-2 peer-checked:ring-foreground peer-checked:ring-offset-2 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ring"
              style={{ background: color.value }}
            >
              {value === color.value && <Check className={cn('size-4', color.light ? 'text-gray-900' : 'text-white')} />}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
