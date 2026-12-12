import { Activity, Radar, Star, Zap } from 'lucide-react'

const FEATURES = [
  { icon: Zap, label: 'Real-Time Monitoring', color: 'text-sky-400' },
  { icon: Activity, label: 'Attack Detection (Brute Force, DDoS)', color: 'text-rose-400' },
  { icon: Radar, label: 'Anomaly Detection', color: 'text-amber-300' },
  { icon: Star, label: 'Threat Scoring', color: 'text-violet-400' },
]

export default function FeatureTiles() {
  return (
    <div className="glow-panel rounded-2xl p-5">
      <div className="mb-3 flex items-center gap-2">
        <Star size={14} className="text-amber-300" />
        <h3 className="text-[11px] font-semibold tracking-wider text-gray-500 uppercase">Key Features</h3>
      </div>
      <div className="grid grid-cols-2 gap-2.5">
        {FEATURES.map(({ icon: Icon, label, color }) => (
          <div
            key={label}
            className="flex flex-col items-center gap-1.5 rounded-xl border border-white/[0.06] bg-white/[0.02] px-2 py-3 text-center"
          >
            <Icon size={18} className={color} />
            <span className="text-[11px] leading-tight text-gray-300">{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
