/** Second segment of the planning page address, one per tab. */
export const PLANNING_TABS = {
  wallets: 'vi',
  budgets: 'ngan-sach',
  bills: 'hoa-don',
  categories: 'danh-muc',
}

export const PATHS = {
  home: '/',
  transactions: '/giao-dich',
  import: '/nhap-sao-ke',
  planning: '/ke-hoach',
  bills: `/ke-hoach/${PLANNING_TABS.bills}`,
}
