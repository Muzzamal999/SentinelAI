import { BarChart3, Gauge, RotateCw, Target, TrendingUp } from 'lucide-react'
import type { Alert, FlowSummary, ModelEvaluationOut, ModelInfoOut, StatsOut } from '../types'
import ConfusionMatrixCard from '../components/analytics/ConfusionMatrixCard'
import MlPerformanceChart from '../components/analytics/MlPerformanceChart'
import ThreatTrendBars from '../components/analytics/ThreatTrendBars'
import TrafficAnalyticsCard from '../components/analytics/TrafficAnalyticsCard'
import KpiCard from '../components/shell/KpiCard'
import ViewHeader from '../components/shell/ViewHeader'

interface Props {
  alerts: Alert[]
  flows: FlowSummary[]
  stats: StatsOut | null
  modelInfo: ModelInfoOut | null
  evaluation: ModelEvaluationOut | null
  connected: boolean
}

export default function AnalyticsView({ alerts, flows, stats, modelInfo, evaluation, connected }: Props) {
  const m = modelInfo?.final_metrics

  return (
    <div className="space-y-4">
      <ViewHeader
        icon={BarChart3}
        title="SentinelAI — Analytics"
        subtitle="Deep Insights. Smarter Decisions."
        connected={connected}
        rightSlot={
          <div className="hidden rounded-full border border-white/[0.08] bg-black/30 px-3 py-1.5 text-xs text-gray-400 backdrop-blur md:block">
            All session data
          </div>
        }
      />

      <div className="grid grid-cols-4 gap-4">
        <KpiCard icon={Gauge} label="Detection Accuracy" value={m ? `${(m.accuracy * 100).toFixed(1)}%` : '—'} tone="sky" />
        <KpiCard icon={Target} label="Precision" value={m ? `${(m.precision_weighted * 100).toFixed(1)}%` : '—'} tone="violet" />
        <KpiCard icon={RotateCw} label="Recall" value={m ? `${(m.recall_weighted * 100).toFixed(1)}%` : '—'} tone="teal" />
        <KpiCard icon={TrendingUp} label="F1-Score" value={m ? `${(m.f1_weighted * 100).toFixed(1)}%` : '—'} tone="orange" />
      </div>

      <div className="grid grid-cols-[2fr_1fr] gap-4">
        <div className="glow-panel rounded-2xl p-5">
          <h3 className="mb-3 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
            ML Performance Overview <span className="text-gray-600 normal-case">(compared across all 7 trained models)</span>
          </h3>
          <MlPerformanceChart rows={evaluation?.model_comparison ?? []} />
        </div>
        <ConfusionMatrixCard confusion={evaluation?.confusion ?? null} />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <TrafficAnalyticsCard flows={flows} alerts={alerts} stats={stats} />
        <ThreatTrendBars alerts={alerts} />
      </div>
    </div>
  )
}
