// Rules for the editable preview rows.

/** Notification level of each flag; any flag not listed is a heads-up (orange). */
export const FLAG_LEVELS = { needs_category: 'urgent', matches_bill: 'ok' }

export const FLAGS = {
  duplicate: 'Đã nhập trước đó',
  possible_duplicate: 'Có thể trùng',
  already_recorded_transfer: 'Chuyển ví đã ghi',
  internal_transfer: 'Chuyển nội bộ',
  merge_existing: 'Gộp bản ghi cũ',
  needs_category: 'Cần chọn danh mục',
  matches_bill: 'Hóa đơn định kỳ',
}

const COMMIT_FIELDS = [
  'type', 'wallet_id', 'to_wallet_id', 'category_id', 'recurring_bill_id', 'amount',
  'transaction_date', 'fingerprint', 'raw_description', 'replaces_transaction_id',
]

export const toPayload = (row) => ({
  ...Object.fromEntries(COMMIT_FIELDS.map((key) => [key, row[key]])),
  note: row.description.trim() || null,
})

export const isComplete = (row) => (row.type === 'transfer' ? !!row.to_wallet_id && !!row.wallet_id : !!row.category_id)

/** Keep a row consistent when the user changes its type: the statement wallet stays on its side. */
export function changeType(row, type, statementWallet) {
  const incoming = row.direction === 'in'
  const base = { ...row, type, recurring_bill_id: null, replaces_transaction_id: null, category_id: null }
  if (type !== 'transfer') return { ...base, wallet_id: statementWallet, to_wallet_id: null }
  return incoming
    ? { ...base, wallet_id: null, to_wallet_id: statementWallet }
    : { ...base, wallet_id: statementWallet, to_wallet_id: null }
}
