interface Props {
  label: string
  isAnomaly: boolean
  size?: 'sm' | 'md'
}

export default function StatusDot({ label, isAnomaly, size = 'sm' }: Props) {
  const isBenign = label === 'BENIGN'
  const color = isBenign ? 'bg-emerald-400' : isAnomaly ? 'bg-amber-400' : 'bg-rose-500'
  const glow = isBenign ? 'shadow-emerald-400/60' : isAnomaly ? 'shadow-amber-400/60' : 'shadow-rose-500/60'
  const dim = size === 'sm' ? 'h-2 w-2' : 'h-2.5 w-2.5'
  const title = isBenign
    ? 'BENIGN'
    : isAnomaly
      ? `${label} (also flagged as statistically anomalous)`
      : label

  return (
    <span
      className={`inline-block shrink-0 rounded-full shadow-[0_0_8px_var(--tw-shadow-color)] ${dim} ${color} ${glow}`}
      title={title}
    />
  )
}
