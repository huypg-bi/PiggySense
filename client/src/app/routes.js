import { FileSpreadsheet, History, LayoutDashboard, Target } from 'lucide-react'

import { PATHS } from '@/shared/constants/routes'

import DashboardPage from './pages/DashboardPage'
import ImportPage from './pages/ImportPage'
import PlanningPage from './pages/PlanningPage'
import TransactionsPage from './pages/TransactionsPage'

export const ROUTES = {
  [PATHS.home]: { label: 'Tổng quan', icon: LayoutDashboard, page: DashboardPage },
  [PATHS.transactions]: { label: 'Giao dịch', icon: History, page: TransactionsPage },
  [PATHS.import]: { label: 'Nhập sao kê', icon: FileSpreadsheet, page: ImportPage },
  [PATHS.planning]: { label: 'Kế hoạch', icon: Target, page: PlanningPage },
}
