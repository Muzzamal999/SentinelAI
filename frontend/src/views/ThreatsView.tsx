import { Flame, Globe, ShieldCheck, Sparkles, TriangleAlert } from 'lucide-react'
import { useMemo } from 'react'
import type { Alert, FlowSummary, ModelInfoOut, StatsOut } from '../types'
import TopPortsCard from '../components/dashboard/TopPortsCard'
import KpiCard from '../components/shell/KpiCard'
import MultiSeriesChart from '../components/shell/MultiSeriesChart'
import ThreatTypesDonutCard from '../components/shell/ThreatTypesDonutCard'
import ViewHeader from '../components/shell/ViewHeader'
import ThreatDetailsPanel from '../components/threats/ThreatDetailsPanel'
import ThreatsTable from '../components/threats/ThreatsTable'
import { bucketByTime } from '../lib/buckets'

interface Props {
  alerts: Alert[]
  flows: FlowSummary[]
  stats: StatsOut | null
  modelInfo: ModelInfoOut | null
  connected: boolean
  selectedAlert: Alert | null
  onSelectAlert: (alert: Alert) => void
  onOpenFullDetails: (alert: Alert) => void
}

export default function ThreatsView({
  alerts, flows, stats, modelInfo, connected, selectedAlert, onSelectAlert, onOpenFullDetails,
}: Props) {
  const trend = useMemo(
    () =>
      bucketByTime(
        alerts.map((a) => ({ created_at: a.created_at, predicted_label: a.predicted_label, is_anomaly: a.is_anomaly })),
        20,
        (a) => a.is_anomaly,
      ),
    [alerts],
  )

  return (
    <div className="space-y-4">
      <ViewHeader
        icon={Flame}
        title="Threat Detection"
        subtitle="Real-time monitoring and threat analysis"
        connected={connected}
        badgeCount={alerts.length}
      />

      <div className="grid grid-cols-4 gap-4">
        <KpiCard icon={TriangleAlert} label="Active Threats" value={alerts.length.toLocaleString()} tone="rose" />
        <KpiCard
          icon={Sparkles}
          label="Anomalies Flagged"
          value={stats ? stats.anomaly_count.toLocaleString() : '—'}
          tone="amber"
        />
        <KpiCard
          icon={Globe}
          label="Total Flows Monitored"
          value={stats ? stats.total_flows.toLocaleString() : '—'}
          tone="sky"
        />
        <KpiCard
          icon={ShieldCheck}
          label="Detection Accuracy"
          value={modelInfo ? `${(modelInfo.final_metrics.accuracy * 100).toFixed(2)}%` : '—'}
          tone="violet"
        />
      </div>

      <div className="grid grid-cols-[2fr_1fr] gap-4">
        <ThreatsTable alerts={alerts} selectedId={selectedAlert?.alert_id ?? null} onSelect={onSelectAlert} />
        <ThreatDetailsPanel alert={selectedAlert} onOpenFullDetails={onOpenFullDetails} />
      </div>

      <div className="grid grid-cols-[2fr_1fr_1fr] gap-4">
        <div className="glow-panel rounded-2xl p-5">
          <h3 className="mb-3 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
            Threat Trend
          </h3>
          {trend.labels.length === 0 ? (
            <div className="flex h-[170px] items-center justify-center text-xs text-gray-600">No alerts yet</div>
          ) : (
            <MultiSeriesChart
              xLabels={trend.labels}
              mode="line"
              series={[
                { name: 'Total Threats', color: '#f43f5e', points: trend.total },
                { name: 'Anomaly-Flagged', color: '#fbbf24', points: trend.attackOrFlagged },
              ]}
            />
          )}
        </div>
        <ThreatTypesDonutCard alerts={alerts} />
        <TopPortsCard flows={flows} />
      </div>
    </div>
  )
}
