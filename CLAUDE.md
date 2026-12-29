# Project Rules

## Overview
- **Goal:** Mirra AI, a mental wellness chatbot with emotion/clinical tagging, conversation memory and calming mini-games.
- **Stack:** LLM: Gemini `gemini-3.5-flash-lite` | Backend: FastAPI 0.128, Python 3.13 | Frontend: static HTML/CSS/JS, no build step | DB: MongoDB Atlas via Motor | Hosting: Vercel (frontend), Render (backend)

## Repo Map
- `backend/main.py` — all API routes, CORS
- `backend/security.py` — passwords, login tokens, rate limits
- `backend/llm_service.py` — chat replies, greeting; `gemini_client.py` — Gemini calls
- `backend/mirra_prompt.py` — how Mirra talks; `backend/crisis.py` — risk checks, helplines, safety replies; `backend/languages.py` — the same beyond English
- `backend/nlp_engine.py`, `clinical_analyzer_llama.py`, `taxonomy.py` — clinical tagging
- `backend/database.py` — Mongo connection, session read/write
- `backend/monthly_report_*.py` — report queries/formatting (not exposed as an API route)
- `frontend/auth.js` — API base URL, session helpers; pages are `frontend/*.html`
- `snapshots/` — frozen session logs (write-only history)

## Do Not Read Directly
- `.env*`, `venv/`, `__pycache__/`, `node_modules/`, `logs/`
- Root-level `*_REPORT.md`, `*_COMPLETE.md`, `DOCUMENTATION_INDEX*.md`: dated June docs that still describe Ollama. Trust the code over them.

## Key Commands
- Setup: `source venv/bin/activate && pip install -r requirements.txt`
- Backend: `cd backend && python -m uvicorn main:app --reload --port 10000` (`auth.js` expects 10000 on localhost; README says 8000)
- Frontend: `cd frontend && python -m http.server 3000`
- Test: `cd backend && python test_taxonomy_system.py` / `python test_integration.py` (not verified)
- Security tests: `cd backend && pip install pytest mongomock-motor && python -m pytest test_security.py`
- Reply tests: `python -m pytest test_chat_replies.py` (offline), `python eval_chat.py` (live Gemini). Run both after changing the prompt or crisis rules.
- Lint/Format: none configured

## Hard Conventions
- Validate API boundaries with Pydantic schemas.
- Never commit secrets.
- Env vars: `MONGODB_URL` (or `MONGO_URI`), `JWT_SECRET`, `GOOGLE_API_KEY` (or `GEMINI_API_KEY`). `JWT_SECRET` needs 32+ characters. Optional: `ALLOWED_ORIGINS`, `GOOGLE_CLIENT_ID`.
- New user-data routes must take the user from `Depends(current_user_id)`.
- Keep diffs minimal; never dump raw logs into main chat.

## Session Handoff
- Start sessions with `/continue`; save state and close with `/wrap-up`.
- State files: `CLAUDE.md` (rules), `tracker.md` (tasks), `writeup.md` (decisions & contracts), `snapshots/` (frozen logs).
