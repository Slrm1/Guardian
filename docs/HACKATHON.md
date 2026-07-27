# Guardian — 36-hour hackathon companion

Companion to the deep-dive guide. This repo is the executable wedge.

## Problem framing (pitch in 20s)

Wearables get abandoned. Apps require new habits. Call centers don’t know Mom.  
**Guardian uses the one tech seniors already trust: the phone.** Rosie calls daily, remembers one personal detail, and when something’s wrong the family phone buzzes — not an opaque AI, a hard-ruled alert.

## Stack (36-hour optimized)

| Layer | Choice in this repo | Swap-in for live phone |
|-------|---------------------|------------------------|
| Voice | Demo scripts + optional GPT-4o chat | Vapi + Whisper |
| Perception | GPT-4o or heuristics | same |
| Decide | Deterministic rules | same — do not LLM this |
| API | FastAPI + SQLite | Postgres if you have time |
| App | React + Vite + WebSocket | same |
| Alert | Demo SMS toast / Twilio | Twilio |

## Data model

Tables: `seniors`, `caregivers`, `checkins`, `alerts`, `risk_events` — see `backend/app/models.py`.

## Two critical prompts

- Rosie system prompt + continuity injection: `backend/app/prompts/rosie.py`
- Risk analyst (perception only): `backend/app/prompts/risk_analyst.py`

## Build plan (roles)

| Role | Owns |
|------|------|
| Voice | Vapi/Rosie, demo scripts, continuity |
| Risk | Schemas, rules, SMS, audit log |
| Dashboard | Live UI, buzz animation, demo button |
| Pitch | Backup video, Q&A, freeze time |

Suggested freeze: last 4 hours before demo — only pitch deck edits.

## 3-minute demo beats

| Time | Beat |
|------|------|
| 0:00–0:25 | Problem: abandoned wearables |
| 0:25–0:50 | Wedge: the phone |
| 0:50–1:40 | Live fall check-in (continuity opener) |
| 1:40–2:10 | **SMS buzz** + risk panel rules_fired |
| 2:10–2:40 | Safety line: LLM perceives / rules decide / humans act |
| 2:40–3:00 | Ask + thank judges |

## Judge Q&A (ready answers)

**Privacy** — Minimum transcript retention; family-scoped access; no selling data.  
**AI safety** — Model extracts signals only; rules gate SMS; no auto-911.  
**Senior adoption** — No new device; Rosie sounds like a neighbor; continuity builds trust.  
**Monetization** — B2C family subscription + B2B aging-in-place / Medicare Advantage pilots.

## Risk register

| Failure | Mitigation |
|---------|------------|
| Vapi down | Demo script path (this repo’s default) |
| OpenAI down | Heuristic perception |
| Twilio down | `demo_sent` + on-screen buzz |
| Live demo flake | Pre-recorded backup video (record by hour 24) |
| Judge “AI unsafe?” | Point at `rules_fired` + principle sentence |

## Stretch goals

- Real outbound Vapi call to a judge’s phone  
- Missed-check-in escalation cron  
- Multi-senior facility view  
- Care plan PDF export
