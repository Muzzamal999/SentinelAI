import { useMemo } from 'react'
import type { Alert } from '../../types'
import { bucketByTime } from '../../lib/buckets'

interface Props {
  alerts: Alert[]
}

const BUCKETS = 8

/** Real substitute for a fabricated "Mon–Sun" weekly bar chart — this demo
 * session has no real multi-day history, so bars are bucketed across the
 * actual observed time range instead of invented calendar days. */
export default function ThreatTrendBars({ alerts }: Props) {
  const buckets = useMemo(
    () =>
      bucketByTime(
        alerts.map((a) => ({ created_at: a.created_at, predicted_label: a.predicted_label, is_anomaly: a.is_anomaly })),
        BUCKETS,
        () => false,
      ),
    [alerts],
  )

  const max = Math.max(1, ...buckets.total)

  return (
    <div className="glow-panel rounded-2xl p-5">
      <h3 className="mb-4 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Threat Trends</h3>
      {buckets.labels.length === 0 ? (
        <div className="flex h-[150px] items-center justify-center text-xs text-gray-600">No alerts yet</div>
      ) : (
        <div className="flex h-[150px] items-end gap-2">
          {buckets.total.map((v, i) => (
            <div key={i} className="flex flex-1 flex-col items-center gap-1.5">
              <span className="text-[10px] font-medium text-gray-400 tabular-nums">{v}</span>
              <div
                className="w-full rounded-t-md bg-gradient-to-t from-rose-600 to-rose-400"
                style={{ height: `${Math.max(4, (v / max) * 100)}px` }}
              />
              <span className="text-[9px] text-gray-600">{buckets.labels[i]}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
