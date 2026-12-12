import { AlertTriangle, Loader2, Lock, ShieldHalf } from 'lucide-react'
import { useState } from 'react'
import { login, type LoginResult } from '../api'

interface Props {
  onSuccess: (username: string, capture: LoginResult) => void
}

export default function LoginView({ onSuccess }: Props) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const result = await login(username, password)
      onSuccess(username, result)
    } catch (err) {
      setError(String(err instanceof Error ? err.message : err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <div className="glow-panel w-full max-w-sm rounded-2xl p-8">
        <div className="mb-6 flex flex-col items-center gap-3 text-center">
          <div className="relative flex h-16 w-16 items-center justify-center">
            <div className="absolute inset-0 rounded-2xl bg-cyan-400/20 blur-md" />
            <ShieldHalf
              size={56}
              strokeWidth={1.4}
              className="relative text-cyan-400 drop-shadow-[0_0_8px_rgba(34,211,238,0.6)]"
            />
          </div>
          <div>
            <div className="text-xl leading-tight font-bold tracking-tight">
              <span className="text-white">Sentinel</span>
              <span className="text-cyan-400">AI</span>
            </div>
            <div className="mt-0.5 text-xs text-gray-500">Sign in to Threat Operations</div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label htmlFor="username" className="mb-1.5 block text-xs text-gray-500">
              Username
            </label>
            <input
              id="username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-white/[0.03] px-3.5 py-2.5 text-sm text-gray-200 outline-none focus:border-cyan-400/50 focus:ring-1 focus:ring-cyan-400/50"
              required
            />
          </div>
          <div>
            <label htmlFor="password" className="mb-1.5 block text-xs text-gray-500">
              Password
            </label>
            <div className="relative">
              <Lock size={14} className="absolute top-1/2 left-3.5 -translate-y-1/2 text-gray-600" />
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-white/10 bg-white/[0.03] py-2.5 pr-3.5 pl-9 text-sm text-gray-200 outline-none focus:border-cyan-400/50 focus:ring-1 focus:ring-cyan-400/50"
                required
              />
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-rose-500/25 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              <AlertTriangle size={13} className="shrink-0" /> {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 to-cyan-500 py-2.5 text-sm font-medium text-white shadow-lg shadow-cyan-900/30 transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 size={14} className="animate-spin" /> Signing in…
              </>
            ) : (
              'Sign in'
            )}
          </button>
        </form>

        <p className="mt-5 text-center text-[11px] text-gray-600">
          Local dev default: <code className="rounded bg-white/[0.06] px-1 py-0.5 text-gray-400">admin</code> /{' '}
          <code className="rounded bg-white/[0.06] px-1 py-0.5 text-gray-400">admin</code> — set{' '}
          <code className="rounded bg-white/[0.06] px-1 py-0.5 text-gray-400">SENTINELAI_ADMIN_PASSWORD</code> before
          exposing this beyond localhost.
        </p>
      </div>
    </div>
  )
}
