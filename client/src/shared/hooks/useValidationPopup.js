import { useEffect } from 'react'

import { alertPopup } from '@/shared/stores/popupStore'

const fieldName = (field) =>
  field.labels?.[0]?.textContent.trim() || field.getAttribute('aria-label') || field.placeholder || 'Ô này'

function problem(field) {
  const { validity } = field
  if (validity.valueMissing) return field.tagName === 'SELECT' ? 'chưa chọn' : 'chưa nhập'
  if (validity.typeMismatch) return field.type === 'email' ? 'chưa đúng dạng email' : 'chưa đúng định dạng'
  if (validity.tooShort) return `cần ít nhất ${field.minLength} ký tự`
  if (validity.rangeUnderflow) return `không được nhỏ hơn ${field.min}`
  if (validity.rangeOverflow) return `không được lớn hơn ${field.max}`
  return 'giá trị không hợp lệ'
}

/** Replaces the browser's form validation bubbles, in every form, with our popup. */
export function useValidationPopup() {
  useEffect(() => {
    let fields = []
    let timer
    const report = () => {
      const invalid = fields
      fields = []
      alertPopup({
        title: 'Bạn kiểm tra lại nhé',
        message: invalid.map((field) => `${fieldName(field)}: ${problem(field)}`),
        returnFocus: invalid[0],
      })
    }
    // The browser fires one `invalid` per field; gather them all before reporting.
    const collect = (event) => {
      event.preventDefault()
      fields.push(event.target)
      clearTimeout(timer)
      timer = setTimeout(report)
    }
    document.addEventListener('invalid', collect, true)
    return () => {
      clearTimeout(timer)
      document.removeEventListener('invalid', collect, true)
    }
  }, [])
}
