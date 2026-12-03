import { CalendarClock, Tags, Target, WalletCards } from 'lucide-react'

import SavingsTarget from '@/features/auth/components/SavingsTarget'
import BudgetSection from '@/features/budgets/components/BudgetSection'
import CategorySection from '@/features/categories/components/CategorySection'
import BillSection from '@/features/recurring-bills/components/BillSection'
import WalletSection from '@/features/wallets/components/WalletSection'
import { useCategories, useMe, useWallets } from '@/shared/api/queries'
import { Query } from '@/shared/components/feedback'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { PATHS, PLANNING_TABS } from '@/shared/constants/routes'
import { useRoute } from '@/shared/hooks/useRoute'

const TABS = [
  { value: PLANNING_TABS.wallets, label: 'Ví', icon: WalletCards },
  { value: PLANNING_TABS.budgets, label: 'Ngân sách', icon: Target },
  { value: PLANNING_TABS.bills, label: 'Hóa đơn', icon: CalendarClock },
  { value: PLANNING_TABS.categories, label: 'Danh mục', icon: Tags },
]

export default function PlanningPage() {
  const me = useMe()
  const wallets = useWallets()
  const categories = useCategories()
  // The open tab lives in the address, so it survives a reload and can be linked to.
  const segment = useRoute().split('/')[2]
  const tab = TABS.some((item) => item.value === segment) ? segment : PLANNING_TABS.wallets

  return (
    <div className="flex flex-col gap-4">
      <Query query={me}>{(data) => <SavingsTarget me={data} />}</Query>
      <Tabs value={tab} onValueChange={(next) => { window.location.hash = `${PATHS.planning}/${next}` }} className="gap-4">
        <TabsList className="w-full border bg-card group-data-[orientation=horizontal]/tabs:h-12">
          {TABS.map(({ value, label, icon: Icon }) => (
            <TabsTrigger key={value} value={value} className="data-[state=active]:bg-accent data-[state=active]:text-accent-foreground data-[state=active]:shadow-none">
              <Icon className="hidden sm:block" /> {label}
            </TabsTrigger>
          ))}
        </TabsList>
        <TabsContent value={PLANNING_TABS.wallets}>
          <Query query={wallets}>{(data) => <WalletSection wallets={data} />}</Query>
        </TabsContent>
        <TabsContent value={PLANNING_TABS.budgets}>
          <BudgetSection categories={categories.data ?? []} />
        </TabsContent>
        <TabsContent value={PLANNING_TABS.bills}>
          <BillSection wallets={wallets.data ?? []} categories={categories.data ?? []} />
        </TabsContent>
        <TabsContent value={PLANNING_TABS.categories}>
          <CategorySection categories={categories.data ?? []} />
        </TabsContent>
      </Tabs>
    </div>
  )
}
