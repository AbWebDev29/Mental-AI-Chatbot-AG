# Tracker

## In Progress
- [ ] Security pass and Google sign-in: code done locally on 2026-12-28, not committed or deployed

- [ ] Therapist-style replies and crisis handling: code done locally on 2026-12-29, live check (`eval_chat.py`) on 2026-12-29: 19 of 20 passed ("after crisis, still at risk" repeats the fixed safety reply), not committed or deployed

- [ ] Multilingual and slang support: code done locally on 2026-12-29, not committed or deployed. First live check 43 of 45 (Punjabi came back in English letters, one Gemini 503). After the fixes, 147 offline tests passed and the full live check gave 44 of 45: only Hinglish failed, on a Gemini 503, and it passed on one rerun. No wrong-script replies

## To Do
- [ ] Have native speakers check the phrases and safety lines in `backend/languages.py`, and the crisis replies in `backend/safety_translations.py`
- [ ] Before launch: have a mental health professional review the prompt, safety replies and helplines
- [ ] Before launch: resolve the Gemini API terms (18+, no medical advice, not for consumer use, no sensitive data on the free tier)
- [ ] Before deploying: set a new `JWT_SECRET` (32+ characters) in Render, or the backend will not start
- [ ] Rotate the MongoDB password and Google AI key (old values are in public git history)
- [ ] Google console: add the live and localhost origins to the web client ID in `frontend/auth.js`
- [ ] After deploying: `cd backend && python hash_existing_passwords.py --apply`, and delete `test@me.com` in Atlas
- [ ] Check Atlas backups
- [ ] Untrack caches: `git rm -r --cached backend/__pycache__` and the `.DS_Store` files
- [ ] Decide: email provider (password reset, email verification), Sentry, analytics, privacy policy and terms
- [ ] Onboarding flow

## Blocked
- [ ] Public deploy of the theme: needs permission for the four source pictures

## Done (Recent — Keep Last 10 Only)
- [x] [2026-12-25] Puzzle and bloom theme applied to all frontend pages (9 new games, team section, chat delete). Undo copy: `backups/2026-12-25-before-puzzle-bloom/`
- [x] [2026-12-23] Initialized 4-file session handoff setup
