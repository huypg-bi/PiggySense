import { lazy, Suspense } from 'react'

import Hero from '@/features/dashboard/components/Hero'
import Kpis from '@/features/dashboard/components/Kpis'
import { useSummary } from '@/features/dashboard/api'
import LeakReport from '@/features/insights/components/LeakReport'
import WeeklyCoach from '@/features/insights/components/WeeklyCoach'
import MascotStage from '@/features/mascot/components/MascotStage'
import UpcomingBills from '@/features/recurring-bills/components/UpcomingBills'
import { useMe } from '@/shared/api/queries'
import { Loading, Query } from '@/shared/components/feedback'

// Recharts is large, so it loads after the numbers are on screen.
const Charts = lazy(() => import('@/features/dashboard/components/Charts'))

export default function DashboardPage() {
  const summary = useSummary()
  const me = useMe()
  return (
    <Query query={summary}>
      {(data) => (
        <div className="flex flex-col gap-4">
          <Hero summary={data} fullName={me.data?.full_name} aside={<MascotStage mood={data.mascot_mood} />} />
          <Kpis summary={data} />
          <Suspense fallback={<Loading />}>
            <Charts />
          </Suspense>
          <div className="grid gap-4 lg:grid-cols-2">
            <LeakReport className="h-[30rem]" />
            <UpcomingBills bills={data.unpaid_recurring_bills} className="h-[30rem]" />
          </div>
          <WeeklyCoach />
        </div>
      )}
    </Query>
  )
}
