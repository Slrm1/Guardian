# Guardian

Phone-first elder check-ins. **The LLM perceives, hard rules decide, humans act.**

Hackathon starting codebase: Rosie voice/chat check-in → risk engine → live family dashboard → caregiver SMS (Twilio or demo).

## Quick start

```bash
# Terminal 1 — API
./scripts/dev-api.sh

# Terminal 2 — Dashboard
./scripts/dev-web.sh
```

Open http://localhost:5173 · API docs http://localhost:8000/docs

No API keys required for the demo path. Optional `.env` (copy from `backend/.env.example`):

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Live Rosie + risk perception (falls back to heuristics) |
| `TWILIO_*` | Real SMS (falls back to demo toast + `demo_sent`) |

## Architecture

```
Senior phone ──► Rosie (Vapi / demo script / GPT-4o)
                      │
                      ▼
              Transcript + perception (LLM)
                      │
                      ▼
              Hard-rule risk engine ──► RiskReport JSON
                      │
          ┌───────────┴───────────┐
          ▼                       ▼
   Caregiver SMS              Live dashboard
   (Twilio / demo)            (React + WebSocket)
```

Five components in this repo:

1. **Rosie agent** — prompts + demo scripts (`backend/app/prompts/rosie.py`)
2. **Perception / risk analyst** — LLM or heuristics (`prompts/risk_analyst.py`, `services/llm.py`)
3. **Hard-rule engine** — scores, actions, audit (`services/risk_engine.py`)
4. **FastAPI + SQLite** — seniors, check-ins, alerts, WebSocket bus
5. **React dashboard** — live transcript, SMS buzz, risk panel

## Demo for judges (≈3 minutes)

1. Open the dashboard on Dorothy.
2. Click **Fall (demo climax)**.
3. Watch Rosie use the **continuity trick** (“How did bridge club go?”).
4. Dorothy reports a fall → rules fire → alert banner + SMS toast buzz.
5. Say the line: *“The model never texts anyone. Hard rules decide. Humans act.”*

## Risk report contract

See `RiskReport` in `backend/app/schemas.py`. Key fields: `perception`, `rules_fired`, `risk_score`, `recommended_action`, `human_must_act`, `caregiver_message`.

## Tests

```bash
cd backend && . .venv/bin/activate
PYTHONPATH=. python -m pytest tests/ -q
```

## Hackathon notes

- Swap demo scripts for **Vapi** inbound/outbound phone when keys are ready.
- Continuity notes on `seniors.continuity_notes` power the “judges audibly react” opener.
- Freeze code before the final pitch; keep the fall scenario as the reliable path.
