interface Props {
  values: number[]
  color: string
  height?: number
}

/** Tiny inline trend line for a KPI card. Only rendered when real
 * per-bucket history exists — see each KpiCard usage site. */
export default function Sparkline({ values, color, height = 28 }: Props) {
  if (values.length < 2) return null

  const w = 100
  const h = height
  const max = Math.max(...values)
  const min = Math.min(...values)
  const range = Math.max(1e-9, max - min)

  const points = values.map((v, i) => {
    const x = (i / (values.length - 1)) * w
    const y = h - ((v - min) / range) * h
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })

  return (
    <svg viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" className="h-7 w-full">
      <polyline points={points.join(' ')} fill="none" stroke={color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}
