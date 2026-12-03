// Display only. Every sum and balance comes from the server already computed.
const money = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 })

export const formatMoney = (value) => `${money.format(Number(value))}₫`

export function formatCompact(value) {
  const number = Number(value)
  const abs = Math.abs(number)
  const short = (divisor, unit) =>
    `${(number / divisor).toLocaleString('vi-VN', { maximumFractionDigits: 1 })}${unit}`
  if (abs >= 1e9) return short(1e9, ' tỷ')
  if (abs >= 1e6) return short(1e6, ' tr')
  if (abs >= 1e3) return short(1e3, 'k')
  return String(number)
}

export function formatDate(iso) {
  const [year, month, day] = iso.slice(0, 10).split('-')
  return `${day}/${month}/${year}`
}

export function todayIso() {
  const now = new Date()
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 10)
}

/** Whole days from today to an ISO date; negative when it has passed. */
export const daysUntil = (iso) => Math.round((Date.parse(iso) - Date.parse(todayIso())) / 86_400_000)

/** Vietnamese names end with the given name: "Nguyễn Văn A" -> "A". */
export const givenName = (fullName) => fullName?.trim().split(/\s+/).at(-1) || 'bạn'

/** "1.250.000" -> "1250000" */
export const digitsOnly = (text) => text.replace(/\D/g, '').slice(0, 13)

export const groupDigits = (digits) => (digits ? money.format(Number(digits)) : '')

/** API money string ("55000.00") -> digits for an input. VND has no minor unit. */
export const toDigits = (value) => (value == null ? '' : String(Math.round(Math.abs(Number(value)))))
