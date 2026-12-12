/**
 * Purely decorative/atmospheric backdrop — a dotted texture plus a few
 * pulsing points, evoking a "global monitoring" visual without claiming to
 * represent real geolocation. CIC-IDS2017 carries no source-IP or
 * geolocation data, so nothing here is derived from real telemetry.
 */
const BLIPS = [
  { x: '18%', y: '30%' }, { x: '30%', y: '55%' }, { x: '48%', y: '25%' },
  { x: '58%', y: '60%' }, { x: '68%', y: '35%' }, { x: '80%', y: '50%' },
  { x: '88%', y: '28%' },
]

export default function WorldMapBackdrop() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-2xl">
      <div
        className="absolute inset-0 opacity-[0.35]"
        style={{
          backgroundImage: 'radial-gradient(rgba(56,189,248,0.5) 1px, transparent 1.5px)',
          backgroundSize: '14px 14px',
          maskImage:
            'radial-gradient(ellipse 80% 90% at 75% 40%, black 40%, transparent 85%)',
          WebkitMaskImage:
            'radial-gradient(ellipse 80% 90% at 75% 40%, black 40%, transparent 85%)',
        }}
      />
      {BLIPS.map((b, i) => (
        <span
          key={i}
          className="map-blip absolute h-1.5 w-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_2px_rgba(244,63,94,0.6)]"
          style={{ left: b.x, top: b.y, animationDelay: `${i * 0.3}s` }}
        />
      ))}
    </div>
  )
}
