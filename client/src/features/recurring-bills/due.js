import { daysUntil } from '@/utils/format'

const URGENT_DAYS = 3

/** How pressing a bill is: paid = green, coming up = orange, overdue or within 3 days = red. */
export function dueStatus(bill) {
  if (bill.is_paid_this_month) return { level: 'ok', label: 'Đã trả' }
  const days = daysUntil(bill.due_date)
  if (days < 0) return { level: 'urgent', label: `Quá hạn ${-days} ngày` }
  if (days === 0) return { level: 'urgent', label: 'Đến hạn hôm nay' }
  return { level: days <= URGENT_DAYS ? 'urgent' : 'warning', label: `Còn ${days} ngày` }
}
