import { Gauge, ShieldHalf, ShieldCheck } from 'lucide-react'
import { useMemo } from 'react'
import type { Alert, FlowSummary, ModelInfoOut, StatsOut } from '../types'
import FeatureTiles from '../components/dashboard/FeatureTiles'
import RecentActivityCard from '../components/dashboard/RecentActivityCard'
import ThreatSpotlightCard from '../components/dashboard/ThreatSpotlightCard'
import TopPortsCard from '../components/dashboard/TopPortsCard'
import KpiCard from '../components/shell/KpiCard'
import MultiSeriesChart from '../components/shell/MultiSeriesChart'
import ThreatTypesDonutCard from '../components/shell/ThreatTypesDonutCard'
import ViewHeader from '../components/shell/ViewHeader'
import { bucketByTime } from '../lib/buckets'

interface Props {
  alerts: Alert[]
  flows: FlowSummary[]
  stats: StatsOut | null
  modelInfo: ModelInfoOut | null
  connected: boolean
  onViewThreat: (alert: Alert) => void
}

export default function DashboardView({ alerts, flows, stats, modelInfo, connected, onViewThreat }: Props) {
  const traffic = useMemo(
    () =>
      bucketByTime(
        flows.map((f) => ({ created_at: f.created_at, predicted_label: f.predicted_label, is_anomaly: f.is_anomaly })),
        24,
        (f) => f.predicted_label !== 'BENIGN',
      ),
    [flows],
  )

  const spotlight = alerts.length > 0 ? alerts[0] : null

  return (
    <div className="space-y-4">
      <ViewHeader
        icon={ShieldHalf}
        title="SentinelAI"
        subtitle="Autonomous AI Threat Detection Platform"
        connected={connected}
        rightSlot={
          <div className="hidden items-center gap-1.5 text-xs font-medium text-cyan-400 italic md:flex">
            Detect <span className="text-gray-600">&bull;</span> Analyze <span className="text-gray-600">&bull;</span> Respond
          </div>
        }
      />

      <div className="grid grid-cols-3 gap-4">
        <KpiCard icon={ShieldHalf} label="Total Threats Detected" value={alerts.length.toLocaleString()} tone="rose" />
        <KpiCard
          icon={ShieldCheck}
          label="Safe Traffic"
          value={stats ? `${(stats.benign_rate * 100).toFixed(1)}%` : '—'}
          tone="emerald"
        />
        <KpiCard
          icon={Gauge}
          label="Detection Accuracy"
          value={modelInfo ? `${(modelInfo.final_metrics.accuracy * 100).toFixed(2)}%` : '—'}
          tone="violet"
        />
      </div>

      <div className="grid grid-cols-[2fr_1fr] gap-4">
        <div className="glow-panel rounded-2xl p-5">
          <h3 className="mb-3 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
            Network Traffic Analysis
          </h3>
          {traffic.labels.length === 0 ? (
            <div className="flex h-[170px] items-center justify-center text-xs text-gray-600">
              No flows yet — run the replayer
            </div>
          ) : (
            <MultiSeriesChart
              xLabels={traffic.labels}
              mode="area"
              series={[
                { name: 'Normal', color: '#0ea5e9', points: traffic.benignOrNormal },
                { name: 'Suspicious', color: '#f43f5e', points: traffic.attackOrFlagged },
              ]}
            />
          )}
        </div>
        <ThreatSpotlightCard alert={spotlight} onViewDetails={() => spotlight && onViewThreat(spotlight)} />
      </div>

      <div className="grid grid-cols-4 gap-4">
        <FeatureTiles />
        <ThreatTypesDonutCard alerts={alerts} />
        <TopPortsCard flows={flows} />
        <RecentActivityCard alerts={alerts} />
      </div>
    </div>
  )
}
