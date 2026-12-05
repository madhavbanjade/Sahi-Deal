---
name: next-phase
description: Report which docs/roadmap.md phase is current, check each of its boxes against the actual code, and say what is left (including the Done gate) before the next phase can start. Read-only.
argument-hint: "[phase number, optional]"
---

# Next phase

Tell me where the project stands on the roadmap and what the next phase needs. **Read only:** don't edit,
create, commit or tick anything in this skill.

If `$ARGUMENTS` names a phase number, report on that phase instead of working it out.

## 1. Find the current phase

- Read `docs/roadmap.md` and `docs/architecture.md`.
- The **current phase** is the first phase, top to bottom, with any unchecked box (including its `Done gate`).
  The **next phase** is the one after it.
- Run `git branch --show-current` and `git status --short` and `git log --oneline -10` so you know what is
  in progress.

## 2. Verify the boxes, don't trust them

For every box in the current phase, look for evidence in the code. Don't take the checkbox at its word:

- `[x]` boxes: confirm the thing exists (file, script in `package.json`, model, migration, test, route).
  Flag any ticked box you can't find evidence for.
- `[ ]` boxes: say whether it's **not started**, **partly done** (name what exists) or **actually done but unticked**.
- **Done gate** for this phase: run `npm run lint`, `npm run typecheck`, `npm run test` and `npm run build`
  from the repo root and report each result. If the test DB isn't up, say so instead of calling tests red
  (`npm run db:up`; on this machine Postgres is on :5433). "CI is green" and "Reviewed by you" can't be
  checked from here: list them as waiting on me.

## 3. Look ahead at the next phase

- List its boxes and, for each, what it depends on in the current phase.
- Call out blockers that need me (for example "**Blocked on you**" boxes, store URLs, ToS checks, decisions
  `docs/architecture.md` leaves open).
- Note anything in the docs that contradicts the code or the root `CLAUDE.md` (paths, script names).

## 4. Report

Keep it short and in this shape:

- **Current phase:** N, name. One line on overall state.
- **Box by box:** a table with columns box, status (done / partly / not started / ticked but missing), evidence (file paths).
- **Done gate:** each check with pass, fail (first lines of the error) or waiting on me.
- **To finish phase N:** an ordered list of what's left.
- **Next phase:** N+1, name, its boxes, and blockers.
- **Suggested next step:** usually `/next-features` or `/build-features`.
