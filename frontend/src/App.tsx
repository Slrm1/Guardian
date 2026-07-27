import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ackAlert,
  fetchDashboard,
  fetchSeniors,
  liveSocket,
  runDemo,
  type Alert,
  type CheckIn,
  type DashboardSnapshot,
  type RiskReport,
  type Senior,
} from './api'
import './index.css'

const SCENARIOS = [
  { id: 'fall', label: 'Fall (demo climax)' },
  { id: 'healthy', label: 'Healthy morning' },
  { id: 'lonely', label: 'Lonely' },
  { id: 'missed_meds', label: 'Missed meds' },
  { id: 'confused', label: 'Confused' },
] as const

function BrandMark() {
  return (
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="14" fill="#0F6B5C" />
      <path
        d="M32 12c-8 8-14 14-14 22a14 14 0 0 0 28 0c0-8-6-14-14-22z"
        fill="#E7F3EF"
      />
      <circle cx="32" cy="34" r="4" fill="#0F6B5C" />
    </svg>
  )
}

function levelClass(level?: string) {
  const l = (level || 'unknown').toLowerCase()
  if (['low', 'moderate', 'high', 'critical', 'unknown'].includes(l)) return `status-${l}`
  return 'status-unknown'
}

export default function App() {
  const [seniors, setSeniors] = useState<Senior[]>([])
  const [seniorId, setSeniorId] = useState(1)
  const [dash, setDash] = useState<DashboardSnapshot | null>(null)
  const [liveCheckin, setLiveCheckin] = useState<CheckIn | null>(null)
  const [risk, setRisk] = useState<RiskReport | null>(null)
  const [alert, setAlert] = useState<Alert | null>(null)
  const [running, setRunning] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const [buzz, setBuzz] = useState(false)
  const [wsState, setWsState] = useState<'connecting' | 'live' | 'down'>('connecting')
  const transcriptEnd = useRef<HTMLDivElement>(null)

  const refresh = useCallback(async (id: number) => {
    const data = await fetchDashboard(id)
    setDash(data)
    if (data.latest_checkin) setLiveCheckin(data.latest_checkin)
    if (data.latest_checkin?.risk_report && Object.keys(data.latest_checkin.risk_report).length) {
      setRisk(data.latest_checkin.risk_report as RiskReport)
    }
    if (data.open_alerts[0]) setAlert(data.open_alerts[0])
  }, [])

  useEffect(() => {
    fetchSeniors()
      .then((list) => {
        setSeniors(list)
        if (list[0]) setSeniorId(list[0].id)
      })
      .catch(console.error)
  }, [])

  useEffect(() => {
    refresh(seniorId).catch(console.error)
  }, [seniorId, refresh])

  useEffect(() => {
    setWsState('connecting')
    const ws = liveSocket(seniorId)
    ws.onopen = () => setWsState('live')
    ws.onclose = () => setWsState('down')
    ws.onerror = () => setWsState('down')
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data)
        if (msg.type === 'transcript_update' && msg.checkin) {
          setLiveCheckin(msg.checkin)
        }
        if (msg.type === 'checkin_completed' && msg.checkin) {
          setLiveCheckin(msg.checkin)
          if (msg.risk_report) setRisk(msg.risk_report)
          refresh(seniorId)
        }
        if (msg.type === 'alert' && msg.alert) {
          setAlert(msg.alert)
          setBuzz(true)
          setToast(msg.alert.body)
          setTimeout(() => setBuzz(false), 900)
          setTimeout(() => setToast(null), 8000)
          if (msg.risk_report) setRisk(msg.risk_report)
          refresh(seniorId)
        }
      } catch {
        /* ignore */
      }
    }
    return () => ws.close()
  }, [seniorId, refresh])

  useEffect(() => {
    transcriptEnd.current?.scrollIntoView({ behavior: 'smooth' })
  }, [liveCheckin?.transcript])

  const senior = dash?.senior
  const transcript = liveCheckin?.transcript || []

  const onDemo = async (scenario: string) => {
    setRunning(true)
    setAlert(null)
    setRisk(null)
    setLiveCheckin({
      id: 0,
      senior_id: seniorId,
      started_at: new Date().toISOString(),
      ended_at: null,
      status: 'in_progress',
      transcript: [],
      summary: '',
      mood: '',
      risk_level: 'unknown',
      risk_report: {},
      continuity_extracted: '',
    })
    try {
      const result = await runDemo(scenario, seniorId)
      setLiveCheckin(result.checkin)
      setRisk(result.risk_report)
      if (result.alert) {
        setAlert(result.alert)
        setBuzz(true)
        setToast(result.alert.body)
        setTimeout(() => setBuzz(false), 900)
        setTimeout(() => setToast(null), 8000)
      }
      await refresh(seniorId)
    } catch (err) {
      console.error(err)
      setToast('Demo failed — is the API running on :8000?')
      setTimeout(() => setToast(null), 5000)
    } finally {
      setRunning(false)
    }
  }

  const onAck = async () => {
    if (!alert) return
    await ackAlert(alert.id)
    setAlert(null)
    await refresh(seniorId)
  }

  const level = risk?.risk_level || liveCheckin?.risk_level || 'unknown'
  const caregiver = useMemo(
    () => senior?.caregivers?.find((c) => c.is_primary) || senior?.caregivers?.[0],
    [senior],
  )

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <BrandMark />
            <h1>Guardian</h1>
          </div>
          <p>
            Daily phone check-ins seniors already trust — with a risk engine that never acts alone.
          </p>
        </div>
        <p className="principle">LLM perceives · rules decide · humans act</p>
      </header>

      <div className="layout">
        <section className="panel">
          <div className="senior-head">
            <div>
              <h2>{senior?.preferred_name || 'Loading…'}</h2>
              <p className="sub">
                {senior?.name}
                {caregiver ? ` · Caregiver ${caregiver.name}` : ''}
              </p>
            </div>
            <select
              aria-label="Select senior"
              value={seniorId}
              onChange={(e) => setSeniorId(Number(e.target.value))}
            >
              {seniors.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.preferred_name}
                </option>
              ))}
            </select>
          </div>

          <div className="meta-row">
            <div className="meta">
              <span>Risk</span>
              <strong className={`status-pill ${levelClass(level)}`}>{level}</strong>
            </div>
            <div className="meta">
              <span>Continuity</span>
              <strong>{senior?.continuity_notes || '—'}</strong>
            </div>
            <div className="meta">
              <span>Live feed</span>
              <strong>{wsState === 'live' ? 'Connected' : wsState === 'connecting' ? 'Connecting…' : 'Reconnecting…'}</strong>
            </div>
          </div>

          {alert && !alert.acknowledged && (
            <div className={`alert-banner ${buzz ? 'buzz' : ''}`}>
              <h3>{alert.title}</h3>
              <p>{alert.body}</p>
              <div className="alert-actions">
                <span className="status-pill status-critical">SMS {alert.sms_status}</span>
                <button className="btn btn-primary" type="button" onClick={onAck}>
                  Acknowledge
                </button>
              </div>
            </div>
          )}

          <h2>Run a check-in</h2>
          <p className="sub">Hackathon demo scripts — fall scenario times the SMS buzz for judges.</p>
          <div className="scenario-row">
            {SCENARIOS.map((s) => (
              <button
                key={s.id}
                className="btn btn-primary"
                type="button"
                disabled={running}
                onClick={() => onDemo(s.id)}
              >
                {running ? 'Calling…' : s.label}
              </button>
            ))}
          </div>

          <div className="phone" aria-live="polite">
            <div className="phone-top">
              <span>Rosie · voice check-in</span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                <span className="live-dot" /> live
              </span>
            </div>
            <div className="transcript">
              {transcript.length === 0 && (
                <div className="empty-call">
                  Press <strong>Fall (demo climax)</strong> to start the 3-minute demo path.
                </div>
              )}
              {transcript.map((t, i) => (
                <div key={`${t.role}-${i}`} className={`bubble ${t.role === 'rosie' ? 'rosie' : 'senior'}`}>
                  <span className="who">{t.role === 'rosie' ? 'Rosie' : senior?.preferred_name || 'Senior'}</span>
                  {t.text}
                </div>
              ))}
              <div ref={transcriptEnd} />
            </div>
          </div>
        </section>

        <aside className="panel risk-board">
          <div>
            <h2>Risk report</h2>
            <p className="sub">Hard rules consume perception signals. No auto-911.</p>
          </div>

          <div className="score-ring">
            <div className="num">{Math.round(risk?.risk_score ?? 0)}</div>
            <div>
              <div className={`status-pill ${levelClass(level)}`}>{level}</div>
              <p className="sub" style={{ margin: '8px 0 0' }}>
                Action: <strong>{risk?.recommended_action || '—'}</strong>
                {risk?.human_must_act ? ' · human must act' : ''}
              </p>
            </div>
          </div>

          <p>{risk?.perception?.summary || liveCheckin?.summary || 'No completed analysis yet.'}</p>

          <ul className="factor-list">
            {(risk?.factors || []).map((f) => (
              <li key={f.code}>
                <span>
                  <strong>{f.label}</strong>
                  <br />
                  <small style={{ color: 'var(--ink-soft)' }}>{f.evidence}</small>
                </span>
                <span className="w">+{f.weight}</span>
              </li>
            ))}
            {!risk?.factors?.length && <li>Rules will appear after a check-in completes.</li>}
          </ul>

          <div>
            <h2>Recent check-ins</h2>
            <ul className="history">
              {(dash?.recent_checkins || []).slice(0, 5).map((c) => (
                <li key={c.id}>
                  <span className={`status-pill ${levelClass(c.risk_level)}`}>{c.risk_level}</span>
                  <span>{c.summary || c.status}</span>
                  <small>{new Date(c.started_at).toLocaleString()}</small>
                </li>
              ))}
              {!dash?.recent_checkins?.length && <li>No history yet</li>}
            </ul>
          </div>
        </aside>
      </div>

      <p className="footer-note">
        Starting codebase for hackathons — FastAPI risk engine · React live dashboard · demo SMS.
        Wire Vapi + Twilio keys when you go onstage.
      </p>

      {toast && (
        <div className="toast" role="status">
          <strong>SMS to caregiver</strong>
          {toast}
          <br />
          <small>Demo buzz — Twilio optional via env</small>
        </div>
      )}
    </div>
  )
}
