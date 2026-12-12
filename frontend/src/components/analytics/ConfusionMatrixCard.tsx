import type { ConfusionCounts } from '../../types'

interface Props {
  confusion: ConfusionCounts | null
}

export default function ConfusionMatrixCard({ confusion }: Props) {
  if (!confusion) {
    return (
      <div className="glow-panel flex h-full items-center justify-center rounded-2xl p-5 text-xs text-gray-600">
        Loading…
      </div>
    )
  }

  const { tp, fn, fp, tn } = confusion

  return (
    <div className="glow-panel rounded-2xl p-5">
      <h3 className="mb-4 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
        Confusion Matrix <span className="text-gray-600 normal-case">(binary, held-out test set)</span>
      </h3>

      <div className="grid grid-cols-[70px_1fr_1fr] gap-1.5 text-center text-xs">
        <div />
        <div className="pb-1 text-[10px] text-gray-500">Predicted Threat</div>
        <div className="pb-1 text-[10px] text-gray-500">Predicted Benign</div>

        <div className="flex items-center justify-end pr-2 text-[10px] text-gray-500">Actual Threat</div>
        <Cell tone="emerald" value={tp} tag="TP" />
        <Cell tone="rose" value={fn} tag="FN" />

        <div className="flex items-center justify-end pr-2 text-[10px] text-gray-500">Actual Benign</div>
        <Cell tone="amber" value={fp} tag="FP" />
        <Cell tone="sky" value={tn} tag="TN" />
      </div>
    </div>
  )
}

const TONE_CLS: Record<string, string> = {
  emerald: 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300',
  rose: 'bg-rose-500/15 border-rose-500/30 text-rose-300',
  amber: 'bg-amber-400/15 border-amber-400/30 text-amber-200',
  sky: 'bg-sky-500/15 border-sky-500/30 text-sky-300',
}

function Cell({ tone, value, tag }: { tone: string; value: number; tag: string }) {
  return (
    <div className={`rounded-lg border px-2 py-3 ${TONE_CLS[tone]}`}>
      <div className="text-base font-bold tabular-nums">{value.toLocaleString()}</div>
      <div className="text-[10px] opacity-70">({tag})</div>
    </div>
  )
}
