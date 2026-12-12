import type { LucideIcon } from 'lucide-react'
import Sparkline from './Sparkline'

export type Tone = 'rose' | 'emerald' | 'sky' | 'violet' | 'amber' | 'teal' | 'orange'

interface Props {
  icon: LucideIcon
  label: string
  value: string
  delta?: string
  trend?: number[]
  tone: Tone
}

const TONE: Record<Tone, { grad: string; border: string; icon: string; text: string; hex: string }> = {
  rose: {
    grad: 'from-rose-500/15 via-rose-500/5 to-transparent',
    border: 'border-rose-500/25',
    icon: 'bg-rose-500/15 text-rose-400',
    text: 'text-rose-400',
    hex: '#fb7185',
  },
  emerald: {
    grad: 'from-emerald-500/15 via-emerald-500/5 to-transparent',
    border: 'border-emerald-500/25',
    icon: 'bg-emerald-500/15 text-emerald-400',
    text: 'text-emerald-400',
    hex: '#34d399',
  },
  sky: {
    grad: 'from-sky-500/15 via-sky-500/5 to-transparent',
    border: 'border-sky-500/25',
    icon: 'bg-sky-500/15 text-sky-400',
    text: 'text-sky-400',
    hex: '#38bdf8',
  },
  violet: {
    grad: 'from-violet-500/15 via-violet-500/5 to-transparent',
    border: 'border-violet-500/25',
    icon: 'bg-violet-500/15 text-violet-400',
    text: 'text-violet-400',
    hex: '#a78bfa',
  },
  amber: {
    grad: 'from-amber-400/15 via-amber-400/5 to-transparent',
    border: 'border-amber-400/25',
    icon: 'bg-amber-400/15 text-amber-300',
    text: 'text-amber-300',
    hex: '#fbbf24',
  },
  teal: {
    grad: 'from-teal-500/15 via-teal-500/5 to-transparent',
    border: 'border-teal-500/25',
    icon: 'bg-teal-500/15 text-teal-300',
    text: 'text-teal-300',
    hex: '#0d9488',
  },
  orange: {
    grad: 'from-orange-500/15 via-orange-500/5 to-transparent',
    border: 'border-orange-500/25',
    icon: 'bg-orange-500/15 text-orange-400',
    text: 'text-orange-400',
    hex: '#ea580c',
  },
}

export default function KpiCard({ icon: Icon, label, value, delta, trend, tone }: Props) {
  const t = TONE[tone]
  return (
    <div className={`rounded-2xl border bg-gradient-to-br ${t.grad} ${t.border} p-4 shadow-lg shadow-black/20`}>
      <div className="flex items-start gap-3">
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${t.icon}`}>
          <Icon size={18} strokeWidth={2} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="truncate text-xs text-gray-400">{label}</div>
          <div className="text-xl font-bold tracking-tight text-white tabular-nums">{value}</div>
          {delta && <div className={`mt-0.5 text-[11px] font-medium ${t.text}`}>{delta}</div>}
        </div>
      </div>
      {trend && trend.length > 1 && (
        <div className="mt-2">
          <Sparkline values={trend} color={t.hex} />
        </div>
      )}
    </div>
  )
}
