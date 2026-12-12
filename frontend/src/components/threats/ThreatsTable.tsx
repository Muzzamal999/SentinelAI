import { ChevronRight } from 'lucide-react'
import { useMemo, useState } from 'react'
import type { Alert } from '../../types'

interface Props {
  alerts: Alert[]
  selectedId: number | null
  onSelect: (alert: Alert) => void
}

type RangeKey = '15m' | '1h' | '24h' | 'all'
const RANGES: { key: RangeKey; label: string; minutes: number | null }[] = [
  { key: '15m', label: 'Last 15 Min', minutes: 15 },
  { key: '1h', label: 'Last 1 Hour', minutes: 60 },
  { key: '24h', label: 'Last 24 Hours', minutes: 1440 },
  { key: 'all', label: 'All Time', minutes: null },
]

export function severityOf(alert: Alert): { label: string; cls: string } {
  if (alert.is_anomaly && alert.confidence >= 0.9) return { label: 'Critical', cls: 'bg-rose-500 text-white' }
  if (alert.confidence >= 0.9) return { label: 'High', cls: 'bg-orange-500 text-white' }
  if (alert.confidence >= 0.6) return { label: 'Medium', cls: 'bg-amber-400 text-black' }
  return { label: 'Low', cls: 'bg-sky-500 text-white' }
}

function timeOf(iso: string): string {
  return new Date(`${iso}Z`).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export default function ThreatsTable({ alerts, selectedId, onSelect }: Props) {
  const [range, setRange] = useState<RangeKey>('all')
  const [open, setOpen] = useState(false)

  const filtered = useMemo(() => {
    const cfg = RANGES.find((r) => r.key === range)!
    if (cfg.minutes === null) return alerts
    const cutoff = Date.now() - cfg.minutes * 60_000
    return alerts.filter((a) => new Date(`${a.created_at}Z`).getTime() >= cutoff)
  }, [alerts, range])

  return (
    <div className="glow-panel flex flex-col rounded-2xl">
      <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-3.5">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-white">Live Threats List</span>
        </div>
        <div className="relative">
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs text-gray-300 hover:bg-white/[0.07]"
          >
            {RANGES.find((r) => r.key === range)!.label} ▾
          </button>
          {open && (
            <div className="absolute right-0 z-20 mt-1 w-36 rounded-lg border border-white/10 bg-[#0e1420] py-1 shadow-xl">
              {RANGES.map((r) => (
                <button
                  key={r.key}
                  type="button"
                  onClick={() => {
                    setRange(r.key)
                    setOpen(false)
                  }}
                  className="block w-full px-3 py-1.5 text-left text-xs text-gray-300 hover:bg-white/[0.06]"
                >
                  {r.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="max-h-[420px] overflow-y-auto">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-[#0b1120] text-[10px] tracking-wider text-gray-500 uppercase">
            <tr>
              <th className="px-4 py-2 font-medium">#</th>
              <th className="px-2 py-2 font-medium">Time</th>
              <th className="px-2 py-2 font-medium">Severity</th>
              <th className="px-2 py-2 font-medium">Attack Type</th>
              <th className="px-2 py-2 font-medium">Status</th>
              <th className="px-2 py-2 font-medium">Confidence</th>
              <th className="px-2 py-2" />
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-10 text-center text-gray-600">
                  No threats in this window
                </td>
              </tr>
            )}
            {filtered.map((a, i) => {
              const sev = severityOf(a)
              const active = selectedId === a.alert_id
              return (
                <tr
                  key={a.alert_id}
                  onClick={() => onSelect(a)}
                  className={`cursor-pointer border-t border-white/[0.04] transition-colors ${
                    active ? 'bg-sky-500/10' : 'hover:bg-white/[0.03]'
                  }`}
                >
                  <td className="px-4 py-2.5 text-gray-500">{i + 1}</td>
                  <td className="px-2 py-2.5 text-gray-400">{timeOf(a.created_at)}</td>
                  <td className="px-2 py-2.5">
                    <span className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${sev.cls}`}>{sev.label}</span>
                  </td>
                  <td className="px-2 py-2.5 font-medium text-gray-200">{a.predicted_label}</td>
                  <td className="px-2 py-2.5">
                    <span className={`flex items-center gap-1.5 ${a.is_anomaly ? 'text-amber-300' : 'text-sky-400'}`}>
                      <span className={`h-1.5 w-1.5 rounded-full ${a.is_anomaly ? 'bg-amber-400' : 'bg-sky-400'}`} />
                      {a.is_anomaly ? 'Anomaly' : 'Classified'}
                    </span>
                  </td>
                  <td className="px-2 py-2.5 tabular-nums text-gray-300">{(a.confidence * 100).toFixed(1)}%</td>
                  <td className="px-2 py-2.5 text-gray-600">
                    <ChevronRight size={14} />
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
