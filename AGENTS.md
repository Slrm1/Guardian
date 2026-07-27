# AGENTS.md

## Cursor Cloud specific instructions

Guardian is a single product with two services (see `README.md` for the full overview and standard commands):

- Backend: FastAPI + Uvicorn + SQLite at `backend/` (port 8000). Start with `./scripts/dev-api.sh`. API docs at http://localhost:8000/docs, health at http://localhost:8000/api/health.
- Frontend: React + Vite at `frontend/` (port 5173). Start with `./scripts/dev-web.sh`.

Non-obvious notes:

- The update script already installs deps into `backend/.venv` and `frontend/node_modules`, so `./scripts/dev-api.sh` and `./scripts/dev-web.sh` start immediately without reinstalling. To run backend commands manually (e.g. tests), activate the venv first: `cd backend && . .venv/bin/activate && PYTHONPATH=. python -m pytest tests/ -q`.
- No API keys are required. The app runs in demo mode (`DEMO_MODE=true`): heuristic perception, scripted Rosie replies, and demo SMS (`demo_sent` + on-screen toast). `OPENAI_API_KEY` and `TWILIO_*` in `backend/.env` (copy from `backend/.env.example`) are optional upgrades only.
- SQLite (`backend/guardian.db`) is auto-created and seeded on API startup — no migrations or DB service needed. Delete the file to reset seed data.
- The Vite dev server proxies `/api` (including the WebSocket feed) to `http://127.0.0.1:8000`, so the backend must be running for the dashboard to work.
- The dashboard is driven by demo scenario buttons ("Fall (demo climax)", "Healthy morning", etc.) which hit `POST /api/demo/run`. This is the fastest way to exercise the full check-in → risk engine → alert flow end-to-end. The live transcript/risk panel updates over the WebSocket bus; on a fresh page load the panel reflects the most recent check-in until a new scenario is run.
- Frontend lint uses `oxlint` (`npm run lint`); build is `npm run build` (`tsc -b && vite build`).
