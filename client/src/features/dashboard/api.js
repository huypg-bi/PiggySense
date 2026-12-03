import { useGet } from '@/shared/api/useGet'

export const useSummary = () => useGet('/dashboard/summary')
export const useBreakdown = () => useGet('/analytics/category-breakdown')
export const useCashflow = () => useGet('/analytics/cashflow')
