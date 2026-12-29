# Write-Up & Decisions

## Current State
Chat, email/Google sign-in, saved sessions and mini-games exist in code. Findings below come from reading the code; nothing was run.

## Architecture Decisions
- **Chat moved from local Ollama to Groq cloud** (commit `95f8261`). *Why:* [TBD]
- **Static frontend on Vercel, API on Render.** *Why:* [TBD]

- **Puzzle and bloom theme (2026-12-25).** Shared styles in `frontend/styles/`, artwork scripts in `frontend/theme/`, images in `frontend/assets/theme/`. `theme/ui.js` must load before `auth.js`. Added `DELETE /session/{session_id}` for the chat list's delete button.

- **Login tokens (2026-12-28).** `backend/security.py` issues 7-day JWTs, sent as `Authorization: Bearer` by `api()` in `frontend/auth.js`. Routes take the user from the token, never from the request. *Why not cookies:* the site and API are on different domains, and browsers block those cookies.
- **Google sign-in.** The backend verifies the Google ID token and matches users on Google's `sub`. A Google login is not linked to an existing password account, because password signups do not prove who owns the email.
- **Rate limits are in memory.** They reset on restart and are per process; use Redis before running more than one instance.
- **Anonymous mode.** Nothing is stored; the browser sends the last 10 turns with each message.
- **Performance pass (2026-12-28).** A chat only sees its own session, so a new chat starts without the previous one's context. Indexes on `sessions` are created at startup. Fonts are served from `frontend/assets/fonts/`. `/assets` images are cached for a day, so rename a file when its picture changes. Undo copy: `backups/2026-12-28-before-perf/`.
- **Therapist-style replies (2026-12-29).** Done with the prompt and example exchanges in `backend/mirra_prompt.py`, not weight training: there is no reviewed, consented dataset, and the Gemini API no longer offers tuning. The last 20 turns go to the model as real conversation turns. Temperature is 1.0 (Google's advice for Gemini 3) with low thinking.
- **Crisis handling (2026-12-29).** `backend/crisis.py` checks each message first. Clear risk gets a fixed reply with helplines, without the model. Ambiguous phrases go to the model with a note to ask directly. The model can also raise risk by answering `[[RISK]]`. For the next 6 replies the chat stays in follow-up mode. KIRAN was merged into Tele MANAS (14416), so the old number was removed. Undo copy: `backups/2026-12-29-before-therapist/source.tgz`.
- **Multilingual chat (2026-12-29).** Replies follow the user's language, script and slang through the prompt. `backend/languages.py` holds risk phrases for Indian languages (native and some romanised), Spanish, French and Arabic, plus a helpline line in each Indian script and Hinglish that is put above the English safety reply. Not reviewed by native speakers. Romanised languages other than Hinglish get the English safety reply only. Undo copy: `backups/2026-12-29-before-multilingual/`.
- **Language fixes (2026-12-29).** A reply in the wrong script, or with stray letters from another script, is requested once more and the closer one is kept (`script_problem` in `backend/languages.py`; this can add one Gemini call to a message). Crisis replies are now shown in full in Hinglish, 12 Indian languages, Spanish and French, with the English under them (`backend/safety_translations.py`, not reviewed by native speakers). Undo copy: `backups/2026-12-29-before-language-fixes/`.

## Data & Pipeline Contract
- **Flow:** `POST /chat` → load this session's newest 50 messages → crisis check → Gemini reply and clinical analysis in parallel → repetition guard → save to Mongo → response
- **Request:** login token plus JSON body `{message, session_id, anonymous, recent}`
- **Response:** `{reply, analysis, markers}`
- **Analysis:** `emotion_tag, emotion_cluster, clinical_label, clinical_category, intensity (1-10), trigger_source, is_recurring, functional_impact (1-10), reasoning`
- **`sessions` document:** `user_id, session_id, timestamp, message, ai_reply, clinical_markers`

## ML Experiments & Metrics
`cd backend && python eval_chat.py` runs 20 made-up chats against live Gemini and writes `eval_results.md`. It has no baseline from the old prompt.

## Known Bugs & Gotchas
- Gemini free tier allows 15 requests a minute, and each chat message uses 2 (reply and analysis), so about 7 messages a minute across all users. Use a paid tier before launch.
- Clinical tagging always uses the keyword fallback: the `ollama` import is commented out but still called at `backend/clinical_analyzer_llama.py:105`, and the error is swallowed.
- `/chat` labels its model `llama-3.2-3b`, but Groq runs `llama-3.1-8b-instant`.
- Old `.env` values are still in public git history until the keys are rotated.
- A forgotten password cannot be reset yet; the dead "Forgot password?" link was removed.
