---
name: next
description: Where the project stands on docs/roadmap.md - the current phase, each box checked against the code, and what to build next in dependency order. Read-only. Pass "gate" to also run the Done-gate checks.
argument-hint: "[phase number] [gate]"
---

# Next: $ARGUMENTS

**Read only.** Don't edit, tick or commit anything.

1. Read `docs/roadmap.md`. The current phase is the first with an unchecked box (or the number given).
   Run `git branch --show-current` and `git status --short`.
2. For each box of that phase, grep for evidence (file, script, model, route, test) instead of reading
   whole files. Status: done, partly (what exists), not started, or ticked but missing.
3. Only if `gate` was passed: run `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build` and
   report pass/fail. "CI is green" and "Reviewed by you" are mine.
4. Report, short:
   - **Phase N:** one line on its state, then a table: box, status, evidence.
   - **Build next:** unfinished boxes in dependency order, each with layers touched (db/api/web), size
     (S/M/L) and blockers that need me.
   - **Command:** usually `/feature <N>`.
