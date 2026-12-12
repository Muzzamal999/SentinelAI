/**
 * Adaptive time bucketing shared by every trend chart. Splits whatever time
 * range the real data actually spans into N buckets — so the chart reads
 * correctly whether the replayer ran over seconds, minutes, or hours,
 * instead of assuming a fixed "last 24 hours" / "last 7 days" window we
 * have no real history for.
 */
export interface TimedItem {
  created_at: string
  predicted_label: string
  is_anomaly: boolean
}

export interface BucketResult {
  labels: string[]
  total: number[]
  benignOrNormal: number[]
  attackOrFlagged: number[]
}

function toMs(iso: string): number {
  return new Date(`${iso}Z`).getTime()
}

export function formatClock(ms: number): string {
  return new Date(ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export function bucketByTime(
  items: TimedItem[],
  bucketCount: number,
  splitPredicate: (item: TimedItem) => boolean,
): BucketResult {
  if (items.length === 0) {
    return { labels: [], total: [], benignOrNormal: [], attackOrFlagged: [] }
  }

  const times = items.map((i) => toMs(i.created_at))
  const min = Math.min(...times)
  const max = Math.max(...times)
  const span = Math.max(max - min, 1)
  const bucketSize = span / bucketCount

  const total = new Array(bucketCount).fill(0)
  const a = new Array(bucketCount).fill(0)
  const b = new Array(bucketCount).fill(0)

  items.forEach((item, idx) => {
    const t = times[idx]
    const bIdx = Math.min(bucketCount - 1, Math.floor((t - min) / bucketSize))
    total[bIdx] += 1
    if (splitPredicate(item)) a[bIdx] += 1
    else b[bIdx] += 1
  })

  const labels = Array.from({ length: bucketCount }, (_, i) => formatClock(min + i * bucketSize))

  return { labels, total, benignOrNormal: b, attackOrFlagged: a }
}
