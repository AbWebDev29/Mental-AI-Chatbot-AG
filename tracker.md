# Tracker

## In Progress
- [ ] Google client ID change in `frontend/signin.html` (uncommitted; backend still has the old ID)

## To Do
*(Proposed from the code on 2026-12-23; reorder as needed.)*
- [ ] Rotate MongoDB, JWT, Google and Groq credentials, then untrack `.env`
- [ ] Hash passwords (bcrypt is already in requirements) and remove the seeded test user
- [ ] Require an auth token on user data, session and delete routes
- [ ] Move clinical tagging from Ollama to Groq
- [ ] Untrack `__pycache__/` and `.DS_Store`

## Blocked
- [ ] Public deploy of the theme: needs permission for the four source pictures

## Done (Recent — Keep Last 10 Only)
- [x] [2026-12-25] Puzzle and bloom theme applied to all frontend pages (9 new games, team section, chat delete). Undo copy: `backups/2026-12-25-before-puzzle-bloom/`
- [x] [2026-12-23] Initialized 4-file session handoff setup
