import { useMemo, useState } from 'react'
import type { FlowSummary } from '../../types'

interface Props {
  flows: FlowSummary[]
}

const WELL_KNOWN: Record<number, string> = {
  80: 'HTTP', 443: 'HTTPS', 22: 'SSH', 21: 'FTP', 23: 'Telnet',
  3389: 'RDP', 53: 'DNS', 25: 'SMTP', 3306: 'MySQL', 445: 'SMB',
}

const MAX_ROWS = 6

/** Real substitute for "Top Attack Sources" — CIC-IDS2017 carries no
 * source-IP/geolocation data, but Destination Port is a real feature, so
 * this shows which ports the non-BENIGN traffic actually targeted. */
export default function TopPortsCard({ flows }: Props) {
  const [hovered, setHovered] = useState<number | null>(null)

  const rows = useMemo(() => {
    const counts = new Map<number, number>()
    for (const f of flows) {
      if (f.predicted_label === 'BENIGN') continue
      counts.set(f.destination_port, (counts.get(f.destination_port) ?? 0) + 1)
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, MAX_ROWS)
  }, [flows])

  const maxCount = Math.max(1, ...rows.map(([, c]) => c))

  return (
    <div className="glow-panel rounded-2xl p-5">
      <h3 className="mb-3 text-[11px] font-semibold tracking-wider text-gray-500 uppercase">
        Top Targeted Ports
      </h3>
      {rows.length === 0 ? (
        <div className="flex h-24 items-center justify-center text-xs text-gray-600">No attack traffic yet</div>
      ) : (
        <div className="space-y-2.5">
          {rows.map(([port, count]) => (
            <div
              key={port}
              className="grid grid-cols-[70px_1fr_28px] items-center gap-2"
              onMouseEnter={() => setHovered(port)}
              onMouseLeave={() => setHovered(null)}
            >
              <span className="truncate text-[11.5px] text-gray-400">
                :{port}
                {WELL_KNOWN[port] && <span className="text-gray-600"> {WELL_KNOWN[port]}</span>}
              </span>
              <div className="h-[9px] rounded-full bg-white/[0.04]">
                <div
                  className={`h-full rounded-full bg-gradient-to-r from-sky-600 to-sky-400 transition-[width] ${
                    hovered === port ? 'brightness-125' : ''
                  }`}
                  style={{ width: `${Math.max(4, (count / maxCount) * 100)}%` }}
                />
              </div>
              <span className="text-right text-[11px] text-gray-500 tabular-nums">{count}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
