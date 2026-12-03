import { AI_TIMEOUT, http } from '@/shared/api/http'
import { useGet } from '@/shared/api/useGet'

export const useLeaks = () => useGet('/analytics/leaks')

export const fetchWeeklyCoach = async (tone) =>
  (await http.get('/ai/weekly-coach', { params: { tone }, timeout: AI_TIMEOUT })).data
