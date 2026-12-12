import { Bell } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useEffect, useState } from 'react'
import WorldMapBackdrop from './WorldMapBackdrop'

interface Props {
  icon: LucideIcon
  title: string
  subtitle: string
  connected: boolean
  badgeCount?: number
  rightSlot?: React.ReactNode
}

export default function ViewHeader({ icon: Icon, title, subtitle, connected, badgeCount, rightSlot }: Props) {
  const [now, setNow] = useState(new Date())

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(id)
  }, [])

  return (
    <div className="glow-panel relative overflow-hidden rounded-2xl px-7 py-6">
      <WorldMapBackdrop />
      <div className="relative flex items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white/[0.04] ring-1 ring-cyan-400/20">
            <Icon size={26} className="text-cyan-400 drop-shadow-[0_0_6px_rgba(34,211,238,0.6)]" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-2xl leading-tight font-bold tracking-tight text-white">{title}</h1>
            <p className="mt-0.5 text-sm text-gray-400">{subtitle}</p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          {rightSlot}
          <div className="flex items-center gap-2 rounded-full border border-white/[0.08] bg-black/30 px-3 py-1.5 text-xs backdrop-blur">
            <span className="relative flex h-2 w-2">
              <span
                className={`absolute inline-flex h-full w-full rounded-full ${
                  connected ? 'bg-emerald-400 pulse-dot' : 'bg-rose-500'
                }`}
              />
            </span>
            <span className={connected ? 'text-emerald-400' : 'text-rose-400'}>
              {connected ? 'Live Monitoring' : 'Disconnected'}
            </span>
          </div>
          <div className="hidden rounded-full border border-white/[0.08] bg-black/30 px-3 py-1.5 text-xs text-gray-300 backdrop-blur sm:block">
            {now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
          </div>
          <div className="relative flex h-9 w-9 items-center justify-center rounded-full border border-white/[0.08] bg-black/30 backdrop-blur">
            <Bell size={15} className="text-gray-300" />
            {!!badgeCount && (
              <span className="absolute -top-1.5 -right-1.5 flex h-4.5 min-w-4.5 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-semibold text-white">
                {badgeCount > 9 ? '9+' : badgeCount}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
