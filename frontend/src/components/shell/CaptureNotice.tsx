import { AlertTriangle, Radar, X } from 'lucide-react'

interface Props {
  success: boolean
  message: string
  onDismiss: () => void
}

/** Shown once, right after login, so auto-starting a real packet capture
 * is never a silent surprise — see src/api/capture_manager.py. */
export default function CaptureNotice({ success, message, onDismiss }: Props) {
  return (
    <div
      className={`mx-4 mt-4 flex items-center gap-3 rounded-xl border px-4 py-2.5 text-xs ${
        success
          ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-300'
          : 'border-amber-400/25 bg-amber-400/10 text-amber-300'
      }`}
    >
      {success ? <Radar size={14} className="shrink-0" /> : <AlertTriangle size={14} className="shrink-0" />}
      <span className="flex-1">
        {success ? 'Live packet capture auto-started: ' : 'Live packet capture did not auto-start: '}
        {message}
      </span>
      <button type="button" onClick={onDismiss} className="shrink-0 text-gray-500 hover:text-gray-300">
        <X size={14} />
      </button>
    </div>
  )
}
