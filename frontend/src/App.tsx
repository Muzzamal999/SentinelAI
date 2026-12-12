import { useEffect, useState } from 'react'
import {
  AuthError,
  clearToken,
  getCaptureStatus,
  getCurrentUser,
  getModelEvaluation,
  getModelInfo,
  getStats,
  getToken,
  listAlerts,
  listFlows,
  type CaptureStatus,
  type LoginResult,
} from './api'
import CaptureNotice from './components/shell/CaptureNotice'
import FullDetailsModal from './components/shell/FullDetailsModal'
import SidebarNav, { type ViewId } from './components/shell/SidebarNav'
import type { Alert, FlowSummary, ModelEvaluationOut, ModelInfoOut, StatsOut } from './types'
import AnalyticsView from './views/AnalyticsView'
import DashboardView from './views/DashboardView'
import LoginView from './views/LoginView'
import ReportsView from './views/ReportsView'
import SettingsView from './views/SettingsView'
import ThreatsView from './views/ThreatsView'

const POLL_INTERVAL_MS = 3000

function App() {
  const [checkingSession, setCheckingSession] = useState(true)
  const [username, setUsername] = useState<string | null>(null)

  const [view, setView] = useState<ViewId>('dashboard')
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [flows, setFlows] = useState<FlowSummary[]>([])
  const [stats, setStats] = useState<StatsOut | null>(null)
  const [modelInfo, setModelInfo] = useState<ModelInfoOut | null>(null)
  const [evaluation, setEvaluation] = useState<ModelEvaluationOut | null>(null)
  const [connected, setConnected] = useState(false)

  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null)
  const [modalAlert, setModalAlert] = useState<Alert | null>(null)

  const [captureNotice, setCaptureNotice] = useState<LoginResult | null>(null)
  const [captureStatus, setCaptureStatus] = useState<CaptureStatus | null>(null)

  // On load, if a token is already stored, validate it rather than assuming
  // it's still good (it may have expired or the backend may have restarted
  // with a fresh random secret key — see src/api/security.py).
  useEffect(() => {
    if (!getToken()) {
      setCheckingSession(false)
      return
    }
    getCurrentUser()
      .then((u) => setUsername(u.username))
      .catch(() => clearToken())
      .finally(() => setCheckingSession(false))
  }, [])

  useEffect(() => {
    if (!username) return
    getModelInfo().then(setModelInfo).catch(() => {})
    getModelEvaluation().then(setEvaluation).catch(() => {})
  }, [username])

  useEffect(() => {
    if (!username) return
    let cancelled = false

    async function poll() {
      try {
        const [a, f, s, c] = await Promise.all([listAlerts(300), listFlows(800), getStats(), getCaptureStatus()])
        if (!cancelled) {
          setAlerts(a)
          setFlows(f)
          setStats(s)
          setCaptureStatus(c)
          setConnected(true)
        }
      } catch (err) {
        if (cancelled) return
        setConnected(false)
        if (err instanceof AuthError) setUsername(null)
      }
    }

    poll()
    const id = setInterval(poll, POLL_INTERVAL_MS)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [username])

  function goToThreat(alert: Alert) {
    setSelectedAlert(alert)
    setView('threats')
  }

  function handleLogout() {
    clearToken()
    setUsername(null)
  }

  if (checkingSession) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-gray-500">Loading…</div>
  }

  if (!username) {
    return (
      <LoginView
        onSuccess={(name, capture) => {
          setUsername(name)
          setCaptureNotice(capture)
        }}
      />
    )
  }

  return (
    <div className="flex h-screen flex-col">
      {captureNotice && (
        <CaptureNotice
          success={captureNotice.captureAutoStarted}
          message={captureNotice.captureMessage ?? ''}
          onDismiss={() => setCaptureNotice(null)}
        />
      )}
      <div className="flex min-h-0 flex-1">
        <SidebarNav active={view} onChange={setView} connected={connected} username={username} onLogout={handleLogout} />

        <main className="h-full flex-1 overflow-y-auto p-4 pl-0">
          {view === 'dashboard' && (
            <DashboardView
              alerts={alerts}
              flows={flows}
              stats={stats}
              modelInfo={modelInfo}
              connected={connected}
              onViewThreat={goToThreat}
            />
          )}
          {view === 'threats' && (
            <ThreatsView
              alerts={alerts}
              flows={flows}
              stats={stats}
              modelInfo={modelInfo}
              connected={connected}
              selectedAlert={selectedAlert}
              onSelectAlert={setSelectedAlert}
              onOpenFullDetails={setModalAlert}
            />
          )}
          {view === 'analytics' && (
            <AnalyticsView
              alerts={alerts}
              flows={flows}
              stats={stats}
              modelInfo={modelInfo}
              evaluation={evaluation}
              connected={connected}
            />
          )}
          {view === 'reports' && <ReportsView connected={connected} />}
          {view === 'settings' && (
            <SettingsView
              modelInfo={modelInfo}
              stats={stats}
              connected={connected}
              captureStatus={captureStatus}
              onCaptureStatusChange={setCaptureStatus}
            />
          )}
        </main>
      </div>

      <FullDetailsModal alert={modalAlert} onClose={() => setModalAlert(null)} />
    </div>
  )
}

export default App
