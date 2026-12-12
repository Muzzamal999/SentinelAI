import { useMemo } from 'react'
import type { Alert } from '../../types'
import DonutChart from './DonutChart'

interface Props {
  alerts: Alert[]
  title?: string
}

// The dataviz skill's own validated categorical slots (dark mode, first
// three — the only ones that pass all-pairs CVD separation); "Other" is a
// neutral gray, not a fourth hue, per the skill's documented three-slot cap.
const COLORS = ['#338ced', '#e76624', '#00a888']
const OTHER_COLOR = '#6b7280'

export default function ThreatTypesDonutCard({ alerts, title = 'Threat Types' }: Props) {
  const slices = useMemo(() => {
    const counts = new Map<string, number>()
    for (const a of alerts) counts.set(a.predicted_label, (counts.get(a.predicted_label) ?? 0) + 1)
    const sorted = [...counts.entries()].sort((a, b) => b[1] - a[1])

    const top = sorted.slice(0, 3).map(([label, value], i) => ({ label, value, color: COLORS[i] }))
    const otherValue = sorted.slice(3).reduce((sum, [, v]) => sum + v, 0)
    return otherValue > 0 ? [...top, { label: 'Other', value: otherValue, color: OTHER_COLOR }] : top
  }, [alerts])

  return (
    <div className="glow-panel rounded-2xl p-5">
      <h3 className="mb-4 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">{title}</h3>
      {slices.length === 0 ? (
        <div className="flex h-32 items-center justify-center text-xs text-gray-600">No alerts yet</div>
      ) : (
        <DonutChart slices={slices} centerLabel="total" centerValue={String(alerts.length)} />
      )}
    </div>
  )
}
