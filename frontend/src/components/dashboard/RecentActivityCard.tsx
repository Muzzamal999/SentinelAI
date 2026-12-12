import type { Alert } from '../../types'
import StatusDot from '../StatusDot'

interface Props {
  alerts: Alert[]
}

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(`${iso}Z`).getTime()) / 1000)
  if (seconds < 60) return `${Math.floor(seconds)}s ago`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  return `${Math.floor(seconds / 3600)}h ago`
}

export default function RecentActivityCard({ alerts }: Props) {
  const recent = alerts.slice(0, 6)
  return (
    <div className="glow-panel rounded-2xl p-5">
      <h3 className="mb-3 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Recent Activity</h3>
      {recent.length === 0 ? (
        <div className="flex h-24 items-center justify-center text-xs text-gray-600">No activity yet</div>
      ) : (
        <div className="space-y-2.5">
          {recent.map((a) => (
            <div key={a.alert_id} className="flex items-center justify-between gap-2">
              <div className="flex min-w-0 items-center gap-2">
                <StatusDot label={a.predicted_label} isAnomaly={a.is_anomaly} />
                <span className="truncate text-[12px] text-gray-300">{a.predicted_label}</span>
              </div>
              <span className="shrink-0 text-[11px] text-gray-600">{timeAgo(a.created_at)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
