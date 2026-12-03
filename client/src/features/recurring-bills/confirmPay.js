import { confirmPopup } from '@/shared/stores/popupStore'
import { formatMoney } from '@/utils/format'

export const confirmPay = (bill) =>
  confirmPopup({
    title: 'Ghi nhận đã trả hóa đơn?',
    message: `“${bill.name}” (${formatMoney(bill.amount)}) sẽ được ghi là đã trả hôm nay.`,
    confirmLabel: 'Đã trả',
  })
