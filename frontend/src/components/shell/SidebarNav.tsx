import { BarChart3, FileText, Flame, LayoutDashboard, LogOut, Settings, ShieldHalf } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

export type ViewId = 'dashboard' | 'threats' | 'analytics' | 'reports' | 'settings'

interface Props {
  active: ViewId
  onChange: (view: ViewId) => void
  connected: boolean
  username: string
  onLogout: () => void
}

const NAV_ITEMS: { id: ViewId; label: string; icon: LucideIcon }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'threats', label: 'Threats', icon: Flame },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'reports', label: 'Reports', icon: FileText },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export default function SidebarNav({ active, onChange, connected, username, onLogout }: Props) {
  return (
    <aside className="flex w-56 shrink-0 flex-col gap-5 p-4">
      <div className="flex flex-col items-center gap-3 px-2 pt-2 pb-1 text-center">
        <div className="relative flex h-16 w-16 items-center justify-center">
          <div className="absolute inset-0 rounded-2xl bg-cyan-400/20 blur-md" />
          <ShieldHalf size={56} strokeWidth={1.4} className="relative text-cyan-400 drop-shadow-[0_0_8px_rgba(34,211,238,0.6)]" />
          <div className="absolute h-4 w-4 rounded-sm bg-[#050810]" />
        </div>
        <div>
          <div className="text-lg leading-tight font-bold tracking-tight">
            <span className="text-white">Sentinel</span>
            <span className="text-cyan-400">AI</span>
          </div>
          <div className="mt-0.5 text-[10px] leading-snug text-gray-500">
            Autonomous AI Threat
            <br />
            Detection Platform
          </div>
        </div>
      </div>

      <nav className="space-y-1">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
          const isActive = active === id
          return (
            <button
              key={id}
              type="button"
              onClick={() => onChange(id)}
              className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm transition-all ${
                isActive
                  ? 'bg-gradient-to-r from-sky-500 to-cyan-500 font-medium text-white shadow-lg shadow-cyan-900/40'
                  : 'text-gray-400 hover:bg-white/[0.04] hover:text-gray-200'
              }`}
            >
              <Icon size={16} strokeWidth={2} />
              {label}
            </button>
          )
        })}
      </nav>

      <div className="mt-auto flex flex-col gap-4">
        <div className="glow-panel flex flex-col items-center gap-3 rounded-2xl px-4 py-5 text-center">
          <svg width="76" height="76" viewBox="0 0 76 76" fill="none" className="drop-shadow-[0_0_10px_rgba(34,211,238,0.5)]">
            <path
              d="M38 8c-12 0-22 9-22 22 0 9 5 14 7 18 1.5 3 1.5 6 1.5 8h27c0-2 0-5 1.5-8 2-4 7-9 7-18 0-13-10-22-22-22Z"
              stroke="#22d3ee"
              strokeWidth="1.5"
            />
            {Array.from({ length: 10 }).map((_, i) => (
              <line
                key={i}
                x1={22 + (i % 5) * 8}
                y1={20 + Math.floor(i / 5) * 24}
                x2={30 + (i % 4) * 7}
                y2={38 + Math.floor(i / 5) * 12}
                stroke="#22d3ee"
                strokeWidth="0.75"
                opacity="0.6"
              />
            ))}
          </svg>
          <div>
            <div className="text-sm font-semibold text-white">Smarter Security</div>
            <div className="text-sm font-semibold text-white">for a Safer World</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5 rounded-xl border border-white/[0.06] px-3 py-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-sky-500 to-cyan-500 text-xs font-semibold text-white uppercase">
            {username.charAt(0) || 'A'}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-xs font-medium text-gray-200">{username}</div>
            <div className="flex items-center gap-1 text-[10px] text-gray-500">
              <span className={`h-1.5 w-1.5 rounded-full ${connected ? 'bg-emerald-400' : 'bg-rose-500'}`} />
              {connected ? 'Online' : 'Offline'}
            </div>
          </div>
          <button
            type="button"
            onClick={onLogout}
            title="Sign out"
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-gray-500 transition-colors hover:bg-rose-500/10 hover:text-rose-400"
          >
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  )
}
