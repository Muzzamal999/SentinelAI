import type { FeatureContribution } from '../types'

interface Props {
  features: FeatureContribution[]
}

export default function ShapBarChart({ features }: Props) {
  const maxAbs = Math.max(1e-9, ...features.map((f) => Math.abs(f.shap_value)))

  return (
    <div className="space-y-3">
      {features.map((f) => {
        const widthPct = Math.max(3, (Math.abs(f.shap_value) / maxAbs) * 100)
        const positive = f.shap_value >= 0
        return (
          <div key={f.feature}>
            <div className="mb-1 flex items-baseline justify-between gap-2">
              <span className="truncate text-[12.5px] text-gray-300">{f.feature}</span>
              <span className="shrink-0 font-mono text-[11px] tabular-nums text-gray-500">
                {f.shap_value >= 0 ? '+' : ''}
                {f.shap_value.toFixed(3)}
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-white/[0.04]">
              <div
                className={`h-full rounded-full transition-all ${
                  positive
                    ? 'bg-gradient-to-r from-rose-600 to-rose-400'
                    : 'bg-gradient-to-r from-sky-500 to-sky-400'
                }`}
                style={{ width: `${widthPct}%` }}
              />
            </div>
          </div>
        )
      })}
      <div className="flex gap-4 pt-2 text-[11px] text-gray-600">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2 w-3 rounded-full bg-gradient-to-r from-rose-600 to-rose-400" />
          pushes toward predicted class
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2 w-3 rounded-full bg-gradient-to-r from-sky-500 to-sky-400" />
          pushes away
        </span>
      </div>
    </div>
  )
}
