import type { ModelComparisonRow } from '../../types'
import MultiSeriesChart from '../shell/MultiSeriesChart'

interface Props {
  rows: ModelComparisonRow[]
}

const SHORT_NAME: Record<string, string> = {
  baseline: 'Baseline',
  logistic_regression: 'LogReg',
  decision_tree: 'D.Tree',
  random_forest: 'R.Forest',
  xgboost: 'XGBoost',
  random_forest_tuned: 'RF (tuned)',
  xgboost_tuned: 'XGB (tuned)',
}

/** Real substitute for a fabricated "last 24 hours" ML-monitoring line —
 * this project doesn't continuously re-score a live ground truth, so there
 * is no genuine hour-by-hour accuracy trend to show. What IS real: how
 * accuracy/precision/recall/F1 compare across the 7 models actually
 * trained in Phase 2 — including the honestly-reported finding that the
 * *tuned* RF/XGBoost scored lower macro-F1 than their untuned defaults. */
export default function MlPerformanceChart({ rows }: Props) {
  if (rows.length === 0) {
    return <div className="flex h-[170px] items-center justify-center text-xs text-gray-600">Loading…</div>
  }

  const xLabels = rows.map((r) => SHORT_NAME[r.model] ?? r.model)

  return (
    <MultiSeriesChart
      xLabels={xLabels}
      mode="line"
      height={200}
      yFormat={(v) => `${(v * 100).toFixed(0)}%`}
      series={[
        { name: 'Accuracy', color: '#0ea5e9', points: rows.map((r) => r.accuracy) },
        { name: 'Precision', color: '#8b5cf6', points: rows.map((r) => r.precision_weighted) },
        { name: 'Recall', color: '#0d9488', points: rows.map((r) => r.recall_weighted) },
        { name: 'F1-Score', color: '#ea580c', points: rows.map((r) => r.f1_weighted) },
      ]}
    />
  )
}
