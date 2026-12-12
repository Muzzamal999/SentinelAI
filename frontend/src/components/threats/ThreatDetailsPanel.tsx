import { Info, Loader2, Sparkles, TriangleAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { explainFlow, getFlow } from '../../api'
import type { Alert, FeatureContribution, FlowOut } from '../../types'
import { severityOf } from './ThreatsTable'

interface Props {
  alert: Alert | null
  onOpenFullDetails: (alert: Alert) => void
}

export default function ThreatDetailsPanel({ alert, onOpenFullDetails }: Props) {
  const [flow, setFlow] = useState<FlowOut | null>(null)
  const [topFeature, setTopFeature] = useState<FeatureContribution | null>(null)

  useEffect(() => {
    if (!alert) return
    setFlow(null)
    setTopFeature(null)
    getFlow(alert.flow_id).then(setFlow).catch(() => {})
    explainFlow(alert.flow_id, 1)
      .then((res) => setTopFeature(res.top_features[0] ?? null))
      .catch(() => {})
  }, [alert])

  if (!alert) {
    return (
      <div className="glow-panel flex flex-col items-center justify-center gap-2 rounded-2xl p-8 text-center">
        <Info size={22} className="text-gray-600" />
        <p className="text-sm text-gray-500">Select a threat to see details</p>
      </div>
    )
  }

  const sev = severityOf(alert)
  const destPort = flow?.features['Destination Port']

  return (
    <div className="glow-panel rounded-2xl p-5">
      <div className="mb-3 flex items-center gap-2">
        <Info size={14} className="text-sky-400" />
        <h3 className="text-sm font-semibold text-white">Threat Details</h3>
      </div>

      <div className="rounded-xl border border-rose-500/25 bg-rose-500/10 px-4 py-3">
        <div className="flex items-center gap-2 text-rose-400">
          <TriangleAlert size={15} />
          <span className="text-sm font-semibold">{alert.predicted_label} Detected</span>
        </div>
        <p className="mt-1 text-xs text-rose-300/80">
          {sev.label} severity {alert.is_anomaly && '— also flagged as a statistical anomaly'}
        </p>
      </div>

      <dl className="mt-4 space-y-2 text-xs">
        <Row label="Time" value={new Date(`${alert.created_at}Z`).toLocaleTimeString()} />
        <Row label="Attack Type" value={alert.predicted_label} />
        <Row label="Target Port" value={destPort !== undefined ? `:${destPort}` : '—'} />
        <Row label="Alert / Flow ID" value={`#${alert.alert_id} / #${alert.flow_id}`} />
      </dl>

      <div className="mt-4">
        <div className="mb-1 flex items-center justify-between text-xs text-gray-400">
          <span>Confidence</span>
          <span className="font-semibold text-white tabular-nums">{(alert.confidence * 100).toFixed(1)}%</span>
        </div>
        <div className="h-2 rounded-full bg-white/[0.06]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-rose-600 to-rose-400"
            style={{ width: `${alert.confidence * 100}%` }}
          />
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-white/[0.06] bg-white/[0.02] px-3 py-2.5">
        <div className="mb-1 flex items-center gap-1.5 text-[11px] font-medium text-gray-400">
          <Sparkles size={11} /> Top SHAP driver
        </div>
        {topFeature ? (
          <div className="text-xs text-gray-300">
            <span className="font-medium text-white">{topFeature.feature}</span> = {topFeature.value.toFixed(3)}
            <span className={topFeature.shap_value >= 0 ? 'text-rose-400' : 'text-sky-400'}>
              {' '}
              ({topFeature.shap_value >= 0 ? '+' : ''}
              {topFeature.shap_value.toFixed(3)})
            </span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 text-xs text-gray-600">
            <Loader2 size={12} className="animate-spin" /> computing…
          </div>
        )}
      </div>

      <button
        type="button"
        onClick={() => onOpenFullDetails(alert)}
        className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 to-cyan-500 py-2.5 text-sm font-medium text-white shadow-lg shadow-cyan-900/30 hover:opacity-90"
      >
        View Full Details →
      </button>
    </div>
  )
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <dt className="text-gray-500">{label}:</dt>
      <dd className="font-medium text-gray-200">{value}</dd>
    </div>
  )
}
