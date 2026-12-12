import { ArrowRight, TriangleAlert } from 'lucide-react'
import type { Alert } from '../../types'

interface Props {
  alert: Alert | null
  onViewDetails: () => void
}

export default function ThreatSpotlightCard({ alert, onViewDetails }: Props) {
  return (
    <div className="flex h-full flex-col rounded-2xl border border-rose-500/30 bg-gradient-to-br from-rose-500/15 via-rose-950/30 to-transparent p-5 shadow-lg shadow-rose-950/30">
      <div className="flex items-center gap-2">
        <TriangleAlert size={18} className="text-rose-400" />
        <h3 className="text-sm font-semibold text-rose-300">High Severity Threat</h3>
      </div>

      {alert ? (
        <>
          <div className="mt-3 text-lg font-bold text-white">{alert.predicted_label} Detected</div>
          <div className="mt-1 text-xs text-gray-400">
            Confidence: <span className="font-medium text-gray-200">{(alert.confidence * 100).toFixed(1)}%</span>
          </div>
          <div className="text-xs text-gray-500">Alert #{alert.alert_id} &middot; Flow #{alert.flow_id}</div>
          <button
            type="button"
            onClick={onViewDetails}
            className="mt-auto flex items-center justify-center gap-2 rounded-xl bg-rose-500 py-2.5 text-sm font-medium text-white shadow-lg shadow-rose-900/40 transition-opacity hover:opacity-90"
          >
            View Details <ArrowRight size={14} />
          </button>
        </>
      ) : (
        <div className="mt-4 flex flex-1 items-center justify-center text-xs text-gray-500">
          No threats detected yet
        </div>
      )}
    </div>
  )
}
