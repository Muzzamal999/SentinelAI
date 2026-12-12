import {
  AlertTriangle,
  BarChart3,
  FileText,
  Gauge,
  Loader2,
  Network,
  Sparkles,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { explainFlow, getFlow, getReport } from '../api'
import type { Alert, FeatureContribution, FlowOut, IncidentReportOut } from '../types'
import ShapBarChart from './ShapBarChart'
import StatusDot from './StatusDot'

interface Props {
  alert: Alert
}

const SEVERITY_STYLES: Record<string, string> = {
  low: 'bg-sky-400/10 text-sky-300 ring-1 ring-sky-400/20',
  medium: 'bg-amber-400/10 text-amber-300 ring-1 ring-amber-400/20',
  high: 'bg-orange-500/10 text-orange-400 ring-1 ring-orange-500/20',
  critical: 'bg-rose-500/10 text-rose-400 ring-1 ring-rose-500/20',
}

function SectionHeader({ icon: Icon, children }: { icon: typeof BarChart3; children: React.ReactNode }) {
  return (
    <div className="mb-4 flex items-center gap-2">
      <Icon size={14} className="text-gray-500" />
      <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">{children}</h3>
    </div>
  )
}

export default function FlowDetail({ alert }: Props) {
  const [flow, setFlow] = useState<FlowOut | null>(null)
  const [features, setFeatures] = useState<FeatureContribution[] | null>(null)
  const [explainError, setExplainError] = useState<string | null>(null)

  const [report, setReport] = useState<IncidentReportOut | null>(null)
  const [reportLoading, setReportLoading] = useState(false)
  const [reportError, setReportError] = useState<string | null>(null)

  useEffect(() => {
    setFlow(null)
    setFeatures(null)
    setExplainError(null)
    setReport(null)
    setReportError(null)

    getFlow(alert.flow_id).then(setFlow).catch((err) => setExplainError(String(err)))
    explainFlow(alert.flow_id, 8)
      .then((res) => setFeatures(res.top_features))
      .catch((err) => setExplainError(String(err)))
  }, [alert.flow_id])

  async function handleGenerateReport() {
    setReportLoading(true)
    setReportError(null)
    try {
      const res = await getReport(alert.alert_id)
      setReport(res)
    } catch (err) {
      const message = String(err)
      setReportError(
        message.includes('503')
          ? 'ANTHROPIC_API_KEY is not configured on the backend — set it to enable incident report generation.'
          : message,
      )
    } finally {
      setReportLoading(false)
    }
  }

  return (
    <div className="glow-panel flex-1 overflow-y-auto rounded-2xl">
      <div className="flex items-center justify-between border-b border-white/[0.06] px-7 py-5">
        <div>
          <div className="flex items-center gap-2.5">
            <StatusDot label={alert.predicted_label} isAnomaly={alert.is_anomaly} size="md" />
            <h2 className="text-lg font-semibold tracking-tight text-white">{alert.predicted_label}</h2>
            {alert.is_anomaly && (
              <span className="flex items-center gap-1 rounded-full bg-amber-400/10 px-2 py-0.5 text-[11px] font-medium text-amber-300 ring-1 ring-amber-400/20">
                <Sparkles size={10} /> anomaly flagged
              </span>
            )}
          </div>
          <div className="mt-1.5 text-xs text-gray-500">
            Alert #{alert.alert_id} &middot; Flow #{alert.flow_id}
          </div>
        </div>
        <div className="flex items-center gap-1.5 rounded-xl bg-white/[0.03] px-3 py-2 text-right">
          <Gauge size={14} className="text-gray-500" />
          <div>
            <div className="text-sm leading-none font-semibold text-white tabular-nums">
              {(alert.confidence * 100).toFixed(2)}%
            </div>
            <div className="text-[10px] text-gray-500">confidence</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-8 px-7 py-6">
        <section>
          <SectionHeader icon={BarChart3}>Why this prediction (SHAP)</SectionHeader>
          {explainError && (
            <div className="flex items-center gap-2 text-xs text-rose-400">
              <AlertTriangle size={13} /> {explainError}
            </div>
          )}
          {!explainError && !features && (
            <div className="flex items-center gap-2 text-xs text-gray-600">
              <Loader2 size={13} className="animate-spin" /> Computing SHAP values…
            </div>
          )}
          {features && <ShapBarChart features={features} />}
        </section>

        <section>
          <SectionHeader icon={Network}>Raw flow features</SectionHeader>
          <div className="grid max-h-80 grid-cols-2 gap-2 overflow-y-auto pr-1">
            {flow &&
              Object.entries(flow.features).map(([key, value]) => (
                <div
                  key={key}
                  className="rounded-lg border border-white/[0.05] bg-white/[0.02] px-2.5 py-1.5"
                >
                  <div className="truncate text-[10px] text-gray-500">{key}</div>
                  <div className="font-mono text-[12px] text-gray-200 tabular-nums">
                    {Number.isInteger(value) ? value : value.toFixed(3)}
                  </div>
                </div>
              ))}
          </div>
        </section>
      </div>

      <div className="border-t border-white/[0.06] px-7 py-6">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileText size={14} className="text-gray-500" />
            <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
              Incident report
            </h3>
          </div>
          {!report && (
            <button
              type="button"
              onClick={handleGenerateReport}
              disabled={reportLoading}
              className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 to-cyan-500 px-4 py-2 text-xs font-medium text-white shadow-lg shadow-cyan-900/30 transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {reportLoading ? (
                <>
                  <Loader2 size={13} className="animate-spin" /> Generating…
                </>
              ) : (
                <>
                  <Sparkles size={13} /> Generate incident report
                </>
              )}
            </button>
          )}
        </div>

        {reportError && (
          <div className="flex items-start gap-2 rounded-xl border border-rose-500/20 bg-rose-500/[0.07] px-4 py-3 text-xs text-rose-300">
            <AlertTriangle size={14} className="mt-0.5 shrink-0" />
            {reportError}
          </div>
        )}

        {report && (
          <div className="space-y-3 rounded-xl border border-white/[0.06] bg-white/[0.02] px-5 py-4">
            <span
              className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                SEVERITY_STYLES[report.severity] ?? 'bg-white/10 text-gray-300'
              }`}
            >
              {report.severity}
            </span>
            <p className="text-[13px] leading-relaxed text-gray-200">{report.summary}</p>
            <p className="text-[13px] leading-relaxed text-gray-400">
              <span className="font-medium text-gray-300">Recommended action — </span>
              {report.recommended_action}
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
