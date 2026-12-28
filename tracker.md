# Tracker

## In Progress
- [ ] Security pass and Google sign-in: code done locally on 2026-12-28, not committed or deployed

## To Do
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
