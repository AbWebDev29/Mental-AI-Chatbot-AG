# Write-Up & Decisions

## Current State
Chat, email/Google sign-in, saved sessions and mini-games exist in code. Findings below come from reading the code; nothing was run.

## Architecture Decisions
- **Chat moved from local Ollama to Groq cloud** (commit `95f8261`). *Why:* [TBD]
- **Static frontend on Vercel, API on Render.** *Why:* [TBD]

- **Puzzle and bloom theme (2026-12-25).** Shared styles in `frontend/styles/`, artwork scripts in `frontend/theme/`, images in `frontend/assets/theme/`. `theme/ui.js` must load before `auth.js`. Added `DELETE /session/{session_id}` for the chat list's delete button; like the other routes it has no auth check.

## Data & Pipeline Contract
- **Flow:** `POST /chat` → load latest session → Groq reply → clinical analysis → repetition guard → save to Mongo → response
- **Request:** query params `user_id`, `message`, `session_id` (default `"default"`)
- **Response:** `{reply, analysis, markers}`
- **Analysis:** `emotion_tag, emotion_cluster, clinical_label, clinical_category, intensity (1-10), trigger_source, is_recurring, functional_impact (1-10), reasoning`
- **`sessions` document:** `user_id, session_id, timestamp, message, ai_reply, clinical_markers`

## ML Experiments & Metrics
No evaluation or baseline metrics found in the repo.

## Known Bugs & Gotchas
- `.env` is tracked in git and in pushed history; `.gitignore` does not affect tracked files.
- Clinical tagging always uses the keyword fallback: the `ollama` import is commented out but still called at `backend/clinical_analyzer_llama.py:105`, and the error is swallowed.
- Google client IDs differ: `backend/main.py:426` vs uncommitted `frontend/signin.html:290`. Google sign-in fails until they match.
- Passwords stored and compared in plaintext: `backend/main.py:152`, `:161`.
- No auth check on `/history`, `/sessions`, `/session`, `/memory`, `/greeting`, `/auth/delete`: `backend/main.py:171-322`.
- Test user seeded on every startup if missing: `backend/main.py:41`.
- `/chat` labels its model `llama-3.2-3b`, but Groq runs `llama-3.1-8b-instant`.
