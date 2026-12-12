import { FileText, Loader2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { listReports } from '../api'
import ViewHeader from '../components/shell/ViewHeader'
import type { IncidentReportListItem } from '../types'

const SEVERITY_STYLES: Record<string, string> = {
  low: 'bg-sky-400/10 text-sky-300 ring-1 ring-sky-400/20',
  medium: 'bg-amber-400/10 text-amber-300 ring-1 ring-amber-400/20',
  high: 'bg-orange-500/10 text-orange-400 ring-1 ring-orange-500/20',
  critical: 'bg-rose-500/10 text-rose-400 ring-1 ring-rose-500/20',
}

interface Props {
  connected: boolean
}

export default function ReportsView({ connected }: Props) {
  const [reports, setReports] = useState<IncidentReportListItem[] | null>(null)

  useEffect(() => {
    listReports()
      .then(setReports)
      .catch(() => setReports([]))
  }, [])

  return (
    <div className="space-y-4">
      <ViewHeader
        icon={FileText}
        title="Incident Reports"
        subtitle="LLM-drafted triage reports, generated on request from the Threats view"
        connected={connected}
      />

      <div className="glow-panel rounded-2xl p-5">
        {reports === null ? (
          <div className="flex items-center gap-2 py-10 text-sm text-gray-500">
            <Loader2 size={14} className="animate-spin" /> Loading reports…
          </div>
        ) : reports.length === 0 ? (
          <div className="py-10 text-center text-sm text-gray-500">
            No incident reports generated yet — open a threat in the Threats view and click
            "View Full Details → Generate incident report".
          </div>
        ) : (
          <div className="space-y-3">
            {reports.map((r) => (
              <div key={r.alert_id} className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        SEVERITY_STYLES[r.severity] ?? 'bg-white/10 text-gray-300'
                      }`}
                    >
                      {r.severity}
                    </span>
                    <span className="text-sm font-medium text-white">{r.predicted_label}</span>
                    <span className="text-xs text-gray-600">
                      Alert #{r.alert_id} &middot; Flow #{r.flow_id}
                    </span>
                  </div>
                  <span className="text-xs text-gray-600">
                    {new Date(`${r.generated_at}Z`).toLocaleString()}
                  </span>
                </div>
                <p className="mt-2 text-[13px] leading-relaxed text-gray-300">{r.summary}</p>
                <p className="mt-1 text-[13px] leading-relaxed text-gray-500">
                  <span className="font-medium text-gray-400">Recommended action — </span>
                  {r.recommended_action}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
