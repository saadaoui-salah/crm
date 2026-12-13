import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { Bot, Columns3, FileText, ListPlus, Mail, Menu, PenLine, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Toaster } from '@/components/ui/sonner'

interface NavItem {
  to: string
  label: string
  icon: typeof Columns3
  children?: NavItem[]
}

const NAV_ITEMS: NavItem[] = [
  { to: '/pipeline', label: 'Pipeline', icon: Columns3 },
  {
    to: '/scrapers',
    label: 'Scrapers',
    icon: Bot,
    children: [{ to: '/leads', label: 'Insert Leads', icon: ListPlus }],
  },
  {
    to: '/emails',
    label: 'Emails',
    icon: Mail,
    children: [
      { to: '/signatures', label: 'Signatures', icon: PenLine },
      { to: '/templates', label: 'Email Templates', icon: FileText },
    ],
  },
]

/** Deepest nav label matching the current path (children win over parents). */
function currentLabel(pathname: string): string {
  for (const item of NAV_ITEMS) {
    for (const child of item.children ?? []) {
      if (pathname.startsWith(child.to)) return child.label
    }
    if (pathname.startsWith(item.to)) return item.label
  }
  return 'Leadora'
}

function BrandHeader() {
  return (
    <div className="flex items-center gap-2.5 px-4 py-4">
      <img
        src="/leadora-mark-white.png"
        alt=""
        className="h-8 w-auto shrink-0"
        aria-hidden
      />
      <div className="min-w-0">
        <p className="truncate text-sm leading-tight font-semibold text-white">Leadora</p>
        <p className="truncate text-xs text-emerald-100/70">Leads pipeline for web projects</p>
      </div>
    </div>
  )
}

function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const { pathname } = useLocation()
  const itemClass = (isActive: boolean) =>
    cn(
      'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-emerald-50/80 transition-colors',
      'hover:bg-white/10 hover:text-white',
      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#A7F3D0]',
      isActive && 'bg-white/15 font-semibold text-white',
    )

  return (
    <nav className="flex-1 space-y-1 px-2" aria-label="Main navigation">
      {NAV_ITEMS.map(({ to, label, icon: Icon, children }) => {
        const childActive = (children ?? []).some((child) => pathname.startsWith(child.to))
        return (
          <div key={to} className="space-y-1">
            <NavLink
              to={to}
              onClick={onNavigate}
              className={({ isActive }) => itemClass(isActive || childActive)}
            >
              <Icon className="size-4 shrink-0" />
              {label}
            </NavLink>
            {children && (
              <div className="space-y-1 border-l border-white/10 pl-3 ml-4">
                {children.map((child) => (
                  <NavLink
                    key={child.to}
                    to={child.to}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      cn(itemClass(isActive), 'py-2 text-[13px]')
                    }
                  >
                    <child.icon className="size-3.5 shrink-0" />
                    {child.label}
                  </NavLink>
                ))}
              </div>
            )}
          </div>
        )
      })}
    </nav>
  )
}

/**
 * App shell: fixed dark sidebar (collapsible drawer on small screens)
 * with page content rendered through the react-router <Outlet/>.
 */
export default function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()

  return (
    <div className="min-h-screen bg-background">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col border-r border-white/10 bg-[#0B2F24] md:flex">
        <BrandHeader />
        <SidebarNav />
        <div className="border-t border-white/10 px-4 py-3 text-xs text-emerald-100/60">
          Leadora
        </div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden"
          onClick={() => setMobileOpen(false)}
          aria-hidden
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-white/10 bg-[#0B2F24] transition-transform md:hidden',
          mobileOpen ? 'translate-x-0' : '-translate-x-full',
        )}
        aria-hidden={!mobileOpen}
      >
        <div className="flex items-center justify-between pr-3">
          <BrandHeader />
          <Button
            variant="ghost"
            size="icon-sm"
            className="text-emerald-100/80 hover:bg-white/10 hover:text-white"
            aria-label="Close menu"
            onClick={() => setMobileOpen(false)}
          >
            <X />
          </Button>
        </div>
        <SidebarNav onNavigate={() => setMobileOpen(false)} />
      </aside>

      <div className="md:pl-64">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b bg-background/95 px-4 py-3 backdrop-blur md:px-6">
          <Button
            variant="ghost"
            size="icon-sm"
            className="md:hidden"
            aria-label="Open menu"
            onClick={() => setMobileOpen(true)}
          >
            <Menu />
          </Button>
          <p className="text-sm font-medium text-muted-foreground">
            {currentLabel(location.pathname)}
          </p>
        </header>

        <main className="mx-auto max-w-[1800px] space-y-5 px-4 py-5 md:px-6">
          <Outlet />
        </main>
      </div>

      <Toaster richColors position="top-right" closeButton />
    </div>
  )
}
