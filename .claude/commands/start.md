---
description: Start the web app (:3000) and the API (:8000) together in the background
allowed-tools: Bash
---

Start the Sahi Deal dev servers. Run everything from the repo root.

1. **Already running?** Check whether ports 3000 and 8000 are in use
   (`netstat -ano | grep -E ':(3000|8000) .*LISTENING'`). If both are, say the app is already up at
   http://localhost:3000 and http://localhost:8000 and stop. If only one is, say which one and ask
   before going on. Don't kill any process.
2. **Postgres.** Check that the dev database container is up (`docker compose ps --status running`).
   If it isn't, tell me to run `npm run db:up` (Docker Desktop must be running), but still start the
   servers: the web app and `/health` work without it.
3. **Start both apps** with `npm run dev` using the Bash tool's `run_in_background`, so it keeps
   running after this turn.
4. **Wait until they answer**, up to about 60 seconds: `curl -s http://127.0.0.1:8000/health` and
   `curl -s -o /dev/null -w "%{http_code}" http://localhost:3000`. If one doesn't come up, show the
   last lines of the background output and stop.
5. **Report** in two or three lines: the web URL (use `localhost`, not `127.0.0.1`, so the auth cookie
   works), the API URL and `/docs`, and whether Postgres is up.
