import { Cpu, Database, Settings as SettingsIcon, Sparkles } from 'lucide-react'
import type { ModelInfoOut, StatsOut } from '../types'
import ViewHeader from '../components/shell/ViewHeader'

interface Props {
  modelInfo: ModelInfoOut | null
  stats: StatsOut | null
  connected: boolean
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between border-b border-white/[0.04] py-2.5 text-sm last:border-0">
      <span className="text-gray-500">{label}</span>
      <span className="font-medium text-gray-200">{value}</span>
    </div>
  )
}

export default function SettingsView({ modelInfo, stats, connected }: Props) {
  return (
    <div className="space-y-4">
      <ViewHeader icon={SettingsIcon} title="Settings" subtitle="System configuration and status" connected={connected} />

      <div className="grid grid-cols-2 gap-4">
        <div className="glow-panel rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <Cpu size={14} className="text-sky-400" />
            <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Detection model</h3>
          </div>
          {modelInfo ? (
            <>
              <Row label="Model" value={modelInfo.model_name} />
              <Row label="Type" value={modelInfo.model_type} />
              <Row label="Selection metric" value={modelInfo.selection_metric} />
              <Row label="Classes" value={String(modelInfo.label_classes.length)} />
              <Row label="Features" value={String(modelInfo.feature_columns.length)} />
              <Row label="Macro-F1" value={modelInfo.final_metrics.f1_macro.toFixed(4)} />
            </>
          ) : (
            <div className="text-xs text-gray-600">Loading…</div>
          )}
        </div>

        <div className="glow-panel rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <Database size={14} className="text-emerald-400" />
            <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Session data</h3>
          </div>
          {stats ? (
            <>
              <Row label="Total flows ingested" value={stats.total_flows.toLocaleString()} />
              <Row label="Benign" value={stats.benign_count.toLocaleString()} />
              <Row label="Attack" value={stats.attack_count.toLocaleString()} />
              <Row label="Anomaly-flagged" value={stats.anomaly_count.toLocaleString()} />
            </>
          ) : (
            <div className="text-xs text-gray-600">Loading…</div>
          )}
        </div>

        <div className="glow-panel col-span-2 rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles size={14} className="text-violet-400" />
            <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Agentic AI (Phase 6)</h3>
          </div>
          <p className="text-xs leading-relaxed text-gray-500">
            Incident-report generation calls the Anthropic API and requires{' '}
            <code className="rounded bg-white/[0.06] px-1 py-0.5 text-gray-300">ANTHROPIC_API_KEY</code> to be set in
            the backend's environment. The dashboard works fully without it — reports simply won't generate until
            it's configured. See <code className="rounded bg-white/[0.06] px-1 py-0.5 text-gray-300">README.md</code>{' '}
            for setup.
          </p>
        </div>
      </div>
    </div>
  )
}
