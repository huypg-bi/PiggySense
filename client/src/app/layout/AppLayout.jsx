import { LogOut, Plus, Sparkles } from 'lucide-react'

import logo from '@/assets/piggysense_navbar_logo.png'
import TransactionDialog from '@/features/transactions/components/TransactionDialog'
import { useUiStore } from '@/features/transactions/store'
import { Button } from '@/shared/components/ui/button'
import { PATHS } from '@/shared/constants/routes'
import { useRoute } from '@/shared/hooks/useRoute'
import { useAuthStore } from '@/shared/stores/authStore'
import { cn } from '@/utils/cn'

import { ROUTES } from '../routes'

export default function AppLayout() {
  const route = useRoute()
  // Pages may add segments of their own, such as a tab: /ke-hoach/hoa-don.
  const base = `/${route.split('/')[1] ?? ''}`
  const current = ROUTES[base] ? base : PATHS.home
  const Page = ROUTES[current].page
  const logout = useAuthStore((state) => state.logout)
  const openNew = useUiStore((state) => state.openNew)

  return (
    <>
      <header className="sticky top-0 z-30 border-b bg-card/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2">
          <a href={`#${PATHS.home}`} className="shrink-0">
            <img src={logo} alt="PiggySense" className="h-11 w-auto" />
          </a>
          {/* Below lg the menu has a row of its own, split evenly so every item is always in view. */}
          <nav aria-label="Điều hướng chính" className="order-last grid w-full auto-cols-fr grid-flow-col gap-1 lg:order-none lg:flex lg:w-auto">
            {Object.entries(ROUTES).map(([path, { label, icon: Icon }]) => (
              <a key={path} href={`#${path}`} aria-current={current === path ? 'page' : undefined}
                className={cn('flex flex-col items-center justify-center gap-0.5 rounded-md px-1 py-1.5 text-center text-xs font-medium text-muted-foreground hover:bg-accent sm:flex-row sm:gap-1.5 sm:px-3 sm:text-sm lg:whitespace-nowrap',
                  current === path && 'bg-accent text-accent-foreground')}>
                <Icon className="size-4 shrink-0" /> {label}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <Button size="sm" variant="outline" onClick={() => openNew('ai')}>
              <Sparkles /> <span className="hidden sm:inline">Nhập nhanh AI</span>
            </Button>
            <Button size="sm" onClick={() => openNew('manual')}>
              <Plus /> <span className="hidden sm:inline">Thêm giao dịch</span>
            </Button>
            <Button size="icon-sm" variant="ghost" aria-label="Đăng xuất" title="Đăng xuất" onClick={logout}>
              <LogOut />
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl p-4">
        <Page />
      </main>
      <TransactionDialog />
    </>
  )
}
