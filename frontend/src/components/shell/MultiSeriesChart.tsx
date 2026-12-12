import { useState } from 'react'

export interface ChartSeries {
  name: string
  color: string
  points: number[]
}

interface Props {
  xLabels: string[]
  series: ChartSeries[]
  mode?: 'area' | 'line'
  height?: number
  yFormat?: (v: number) => string
}

const VB_W = 600
const PAD_L = 6
const PAD_R = 6
const PAD_T = 10
const PAD_B = 24

export default function MultiSeriesChart({ xLabels, series, mode = 'line', height = 170, yFormat }: Props) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null)
  const n = xLabels.length
  const plotW = VB_W - PAD_L - PAD_R
  const plotB = height - PAD_B

  const allValues = series.flatMap((s) => s.points)
  const maxV = Math.max(1e-9, ...allValues)
  const minV = Math.min(0, ...allValues)
  const range = Math.max(1e-9, maxV - minV)

  const fmt = yFormat ?? ((v: number) => (Number.isInteger(v) ? String(v) : v.toFixed(2)))

  const xAt = (i: number) => PAD_L + (n <= 1 ? 0 : (i / (n - 1)) * plotW)
  const yAt = (v: number) => PAD_T + (1 - (v - minV) / range) * (plotB - PAD_T)

  const gridFracs = [0, 0.5, 1]

  function handleMove(e: React.MouseEvent<SVGRectElement>) {
    const rect = e.currentTarget.getBoundingClientRect()
    const relX = ((e.clientX - rect.left) / rect.width) * VB_W
    let nearest = 0
    let best = Infinity
    for (let i = 0; i < n; i++) {
      const d = Math.abs(xAt(i) - relX)
      if (d < best) {
        best = d
        nearest = i
      }
    }
    setHoverIdx(nearest)
  }

  return (
    <div>
      {series.length > 1 && (
        <div className="mb-2 flex flex-wrap gap-4">
          {series.map((s) => (
            <span key={s.name} className="flex items-center gap-1.5 text-[11px] text-gray-400">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: s.color }} />
              {s.name}
            </span>
          ))}
        </div>
      )}

      <div className="relative">
        <svg viewBox={`0 0 ${VB_W} ${height}`} className="w-full" style={{ height }} preserveAspectRatio="none">
          {gridFracs.map((frac) => {
            const y = PAD_T + frac * (plotB - PAD_T)
            return <line key={frac} x1={PAD_L} x2={VB_W - PAD_R} y1={y} y2={y} stroke="#1b2434" strokeWidth={1} />
          })}

          {series.map((s) => {
            const pts = s.points.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`)
            const linePath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p}`).join(' ')
            const areaPath =
              mode === 'area'
                ? `M${xAt(0).toFixed(1)},${plotB} ${linePath.slice(1)} L${xAt(n - 1).toFixed(1)},${plotB} Z`
                : null
            return (
              <g key={s.name}>
                {areaPath && <path d={areaPath} fill={s.color} fillOpacity={0.12} stroke="none" />}
                <path d={linePath} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
              </g>
            )
          })}

          {hoverIdx !== null && (
            <>
              <line x1={xAt(hoverIdx)} x2={xAt(hoverIdx)} y1={PAD_T} y2={plotB} stroke="#3a4255" strokeWidth={1} />
              {series.map((s) => (
                <circle
                  key={s.name}
                  cx={xAt(hoverIdx)}
                  cy={yAt(s.points[hoverIdx])}
                  r={4}
                  fill={s.color}
                  stroke="#0b1120"
                  strokeWidth={2}
                />
              ))}
            </>
          )}

          <text x={PAD_L} y={PAD_T + 3} fontSize={9} fill="#6b7280">
            {fmt(maxV)}
          </text>
          <text x={PAD_L} y={plotB} fontSize={9} fill="#6b7280">
            {fmt(minV)}
          </text>
          <text x={PAD_L} y={height - 6} fontSize={9} fill="#6b7280">
            {xLabels[0]}
          </text>
          <text x={VB_W - PAD_R} y={height - 6} fontSize={9} fill="#6b7280" textAnchor="end">
            {xLabels[n - 1]}
          </text>

          <rect
            x={PAD_L}
            y={0}
            width={plotW}
            height={height}
            fill="transparent"
            onMouseMove={handleMove}
            onMouseLeave={() => setHoverIdx(null)}
          />
        </svg>

        {hoverIdx !== null && (
          <div
            className="pointer-events-none absolute top-1 z-10 space-y-1 rounded-lg border border-white/10 bg-[#0e1420] px-2.5 py-1.5 text-xs shadow-xl"
            style={{
              left: `${Math.min(80, Math.max(0, (xAt(hoverIdx) / VB_W) * 100))}%`,
              transform: xAt(hoverIdx) / VB_W > 0.8 ? 'translateX(-100%)' : 'none',
            }}
          >
            <div className="font-medium text-gray-300">{xLabels[hoverIdx]}</div>
            {series.map((s) => (
              <div key={s.name} className="flex items-center gap-1.5">
                <span className="h-1.5 w-2.5 rounded-full" style={{ backgroundColor: s.color }} />
                <span className="font-semibold text-white tabular-nums">{fmt(s.points[hoverIdx])}</span>
                <span className="text-gray-500">{s.name}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
