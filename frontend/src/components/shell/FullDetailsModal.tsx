import { X } from 'lucide-react'
import type { Alert } from '../../types'
import FlowDetail from '../FlowDetail'

interface Props {
  alert: Alert | null
  onClose: () => void
}

export default function FullDetailsModal({ alert, onClose }: Props) {
  if (!alert) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-8 backdrop-blur-sm" onClick={onClose}>
      <div
        className="max-h-full w-full max-w-4xl overflow-y-auto rounded-2xl shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-end pb-2">
          <button
            type="button"
            onClick={onClose}
            className="flex h-8 w-8 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20"
          >
            <X size={16} />
          </button>
        </div>
        <FlowDetail alert={alert} />
      </div>
    </div>
  )
}
