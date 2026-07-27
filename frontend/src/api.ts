export type RiskLevel = 'low' | 'moderate' | 'high' | 'critical' | 'unknown'

export interface Caregiver {
  id: number
  name: string
  phone: string
  email: string
  relationship_label: string
  is_primary: boolean
  notify_sms: boolean
}

export interface Senior {
  id: number
  name: string
  preferred_name: string
  phone: string
  timezone: string
  check_in_hour: number
  continuity_notes: string
  medications: string[]
  conditions: string[]
  caregivers: Caregiver[]
}

export interface RiskReport {
  schema_version: string
  checkin_id: number
  senior_id: number
  risk_level: RiskLevel
  risk_score: number
  perception: {
    mood: string
    pain_mentioned: boolean
    fall_mentioned: boolean
    medication_missed: boolean
    loneliness: boolean
    confusion: boolean
    distress: boolean
    refused_help: boolean
    topics: string[]
    notable_quotes: string[]
    continuity_to_remember: string
    summary: string
  }
  factors: { code: string; label: string; weight: number; evidence: string }[]
  rules_fired: string[]
  recommended_action: string
  caregiver_message: string
  human_must_act: boolean
  generated_at: string
}

export interface CheckIn {
  id: number
  senior_id: number
  started_at: string
  ended_at: string | null
  status: string
  transcript: { role: string; text: string; ts?: string }[]
  summary: string
  mood: string
  risk_level: string
  risk_report: Partial<RiskReport>
  continuity_extracted: string
}

export interface Alert {
  id: number
  senior_id: number
  checkin_id: number | null
  severity: string
  title: string
  body: string
  reason_codes: string[]
  sms_status: string
  sms_sid: string
  acknowledged: boolean
  created_at: string
}

export interface DashboardSnapshot {
  senior: Senior
  latest_checkin: CheckIn | null
  open_alerts: Alert[]
  recent_checkins: CheckIn[]
  system: Record<string, unknown>
}

const API = '/api'

export async function fetchDashboard(seniorId: number): Promise<DashboardSnapshot> {
  const res = await fetch(`${API}/seniors/${seniorId}/dashboard`)
  if (!res.ok) throw new Error('Failed to load dashboard')
  return res.json()
}

export async function fetchSeniors(): Promise<Senior[]> {
  const res = await fetch(`${API}/seniors`)
  if (!res.ok) throw new Error('Failed to load seniors')
  return res.json()
}

export async function runDemo(scenario: string, seniorId: number) {
  const res = await fetch(`${API}/demo/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ scenario, senior_id: seniorId }),
  })
  if (!res.ok) throw new Error('Demo failed')
  return res.json()
}

export async function ackAlert(alertId: number): Promise<Alert> {
  const res = await fetch(`${API}/alerts/${alertId}/ack`, { method: 'POST' })
  if (!res.ok) throw new Error('Ack failed')
  return res.json()
}

export function liveSocket(seniorId: number): WebSocket {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
  // Prefer proxied path in dev; fall back to same host
  const url = `${proto}://${window.location.host}/api/ws/${seniorId}`
  return new WebSocket(url)
}
