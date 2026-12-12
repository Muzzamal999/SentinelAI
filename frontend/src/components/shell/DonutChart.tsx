import { useState } from 'react'

export interface DonutSlice {
  label: string
  value: number
  color: string
}

interface Props {
  slices: DonutSlice[]
  centerLabel?: string
  centerValue?: string
}

const SIZE = 160
const STROKE = 26
const RADIUS = (SIZE - STROKE) / 2
const CIRC = 2 * Math.PI * RADIUS
const GAP_DEG = 2 // surface-color gap between segments, per dataviz skill's mark spec

export default function DonutChart({ slices, centerLabel, centerValue }: Props) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null)
  const total = Math.max(1e-9, slices.reduce((s, x) => s + x.value, 0));

  let cursor = 0
  const arcs = slices.map((s) => {
    const fraction = s.value / total
    const startDeg = cursor * 360
    cursor += fraction
    const sweepDeg = Math.max(0, fraction * 360 - GAP_DEG)
    return { ...s, startDeg, sweepDeg, pct: fraction * 100 }
  })

  return (
    <div className="flex items-center gap-5">
      <div className="relative shrink-0" style={{ width: SIZE, height: SIZE }}>
        <svg width={SIZE} height={SIZE} viewBox={`0 0 ${SIZE} ${SIZE}`}>
          <g transform={`translate(${SIZE / 2},${SIZE / 2}) rotate(-90)`}>
            <circle r={RADIUS} fill="none" stroke="#161d2b" strokeWidth={STROKE} />
            {arcs.map((a, i) => {
              const dash = (a.sweepDeg / 360) * CIRC
              const gapDash = CIRC - dash
              const rotation = (a.startDeg / 360) * 360
              return (
                <circle
                  key={a.label}
                  r={RADIUS}
                  fill="none"
                  stroke={a.color}
                  strokeWidth={hoverIdx === i ? STROKE + 4 : STROKE}
                  strokeDasharray={`${dash} ${gapDash}`}
                  transform={`rotate(${rotation})`}
                  className="cursor-pointer transition-[stroke-width]"
                  onMouseEnter={() => setHoverIdx(i)}
                  onMouseLeave={() => setHoverIdx(null)}
                />
              )
            })}
          </g>
        </svg>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          {hoverIdx !== null ? (
            <>
              <div className="text-lg font-bold text-white">{arcs[hoverIdx].pct.toFixed(0)}%</div>
              <div className="max-w-[90px] truncate text-[10px] text-gray-400">{arcs[hoverIdx].label}</div>
            </>
          ) : (
            <>
              {centerValue && <div className="text-lg font-bold text-white">{centerValue}</div>}
              {centerLabel && <div className="text-[10px] text-gray-400">{centerLabel}</div>}
            </>
          )}
        </div>
      </div>

      <div className="space-y-2">
        {arcs.map((a, i) => (
          <div
            key={a.label}
            className="flex items-center gap-2 text-xs"
            onMouseEnter={() => setHoverIdx(i)}
            onMouseLeave={() => setHoverIdx(null)}
          >
            <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: a.color }} />
            <span className="w-28 truncate text-gray-300">{a.label}</span>
            <span className="font-medium text-gray-500 tabular-nums">{a.pct.toFixed(0)}%</span>
          </div>
        ))}
      </div>
    </div>
  )
}
