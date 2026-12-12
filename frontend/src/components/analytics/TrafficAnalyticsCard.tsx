import { useMemo, useState } from 'react'
import type { Alert, FlowSummary, StatsOut } from '../../types'
import { bucketByTime } from '../../lib/buckets'
import DonutChart from '../shell/DonutChart'
import MultiSeriesChart from '../shell/MultiSeriesChart'

interface Props {
  flows: FlowSummary[]
  alerts: Alert[]
  stats: StatsOut | null
}

type Tab = 'traffic' | 'threats'

export default function TrafficAnalyticsCard({ flows, alerts, stats }: Props) {
  const [tab, setTab] = useState<Tab>('traffic')

  const flowBuckets = useMemo(
    () =>
      bucketByTime(
        flows.map((f) => ({ created_at: f.created_at, predicted_label: f.predicted_label, is_anomaly: f.is_anomaly })),
        16,
        () => false,
      ),
    [flows],
  )
  const alertBuckets = useMemo(
    () =>
      bucketByTime(
        alerts.map((a) => ({ created_at: a.created_at, predicted_label: a.predicted_label, is_anomaly: a.is_anomaly })),
        16,
        () => false,
      ),
    [alerts],
  )

  const active = tab === 'traffic' ? flowBuckets : alertBuckets

  return (
    <div className="glow-panel rounded-2xl p-5">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Traffic Analysis</h3>
        <div className="flex rounded-lg border border-white/10 bg-white/[0.03] p-0.5 text-[11px]">
          {(['traffic', 'threats'] as Tab[]).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTab(t)}
              className={`rounded-md px-2.5 py-1 capitalize transition-colors ${
                tab === t ? 'bg-sky-500 text-white' : 'text-gray-400 hover:text-gray-200'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-5">
        <DonutChart
          slices={
            stats
              ? [
                  { label: 'Normal', value: stats.benign_count, color: '#0ea5e9' },
                  { label: 'Malicious', value: stats.attack_count, color: '#f43f5e' },
                ]
              : []
          }
          centerLabel="total flows"
          centerValue={stats ? stats.total_flows.toLocaleString() : '—'}
        />
      </div>

      <div className="mt-4">
        {active.labels.length === 0 ? (
          <div className="flex h-[120px] items-center justify-center text-xs text-gray-600">No data yet</div>
        ) : (
          <MultiSeriesChart
            xLabels={active.labels}
            mode="area"
            height={130}
            series={[{ name: tab === 'traffic' ? 'Flows' : 'Alerts', color: '#0ea5e9', points: active.total }]}
          />
        )}
      </div>
    </div>
  )
}
