import type {
  Alert,
  FlowExplainOut,
  FlowOut,
  FlowSummary,
  IncidentReportListItem,
  IncidentReportOut,
  ModelEvaluationOut,
  ModelInfoOut,
  StatsOut,
} from './types'

const BASE = '/api'
const TOKEN_KEY = 'sentinelai_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}
function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}
export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

/** Thrown on a 401 — the caller should drop back to the login screen. */
export class AuthError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getToken()
  const headers = {
    ...(init?.headers ?? {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
  const res = await fetch(`${BASE}${path}`, { ...init, headers })

  if (res.status === 401) {
    clearToken()
    throw new AuthError('Session expired — please sign in again.')
  }
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json() as Promise<T>
}

export interface LoginResult {
  captureAutoStarted: boolean
  captureMessage: string | null
}

export async function login(username: string, password: string): Promise<LoginResult> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) {
    throw new Error(res.status === 401 ? 'Invalid username or password' : `${res.status} ${res.statusText}`)
  }
  const body = await res.json()
  setToken(body.access_token)
  return { captureAutoStarted: body.capture_auto_started, captureMessage: body.capture_message }
}

export function listAlerts(limit = 200): Promise<Alert[]> {
  return request(`/alerts?limit=${limit}`)
}

export function listFlows(limit = 500, label?: string): Promise<FlowSummary[]> {
  const q = label ? `&label=${encodeURIComponent(label)}` : ''
  return request(`/flows?limit=${limit}${q}`)
}

export function getFlow(flowId: number): Promise<FlowOut> {
  return request(`/flows/${flowId}`)
}

export function explainFlow(flowId: number, topN = 8): Promise<FlowExplainOut> {
  return request(`/flows/${flowId}/explain?top_n=${topN}`)
}

export function getReport(alertId: number): Promise<IncidentReportOut> {
  return request(`/alerts/${alertId}/report`)
}

export function listReports(): Promise<IncidentReportListItem[]> {
  return request('/reports')
}

export function getModelInfo(): Promise<ModelInfoOut> {
  return request('/model/info')
}

export function getModelEvaluation(): Promise<ModelEvaluationOut> {
  return request('/model/evaluation')
}

export function getStats(): Promise<StatsOut> {
  return request('/stats')
}

export function getCurrentUser(): Promise<{ username: string }> {
  return request('/auth/me')
}

export interface CaptureStatus {
  running: boolean
  interface: string | null
  started_at: string | null
  last_error: string | null
  capability_binary_present: boolean
}

export function getCaptureStatus(): Promise<CaptureStatus> {
  return request('/capture/status')
}

export function startCapture(iface?: string): Promise<{ success: boolean; message: string }> {
  return request('/capture/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ interface: iface ?? null }),
  })
}

export function stopCapture(): Promise<{ success: boolean; message: string }> {
  return request('/capture/stop', { method: 'POST' })
}
