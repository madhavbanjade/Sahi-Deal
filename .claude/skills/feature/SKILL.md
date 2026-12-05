---
name: feature
description: Build a feature or a docs/roadmap.md phase on a feature branch - short plan, approval, then db → api → types → web in this session, targeted checks, one review pass. Takes a phase number or a feature description; with none, the current phase.
argument-hint: "[phase number or feature description, optional]"
disable-model-invocation: true
---

# Feature: $ARGUMENTS

Build it yourself in this session. Don't spawn agents except `reviewer` at the end.

## 1. Scope

- A number → that roadmap phase; nothing → the first phase with an unchecked box. Its features are the
  unchecked boxes except the `Done gate`. Skip boxes blocked on me and say which.
- Read only the code the feature touches (grep first, then open the few files that matter). Read
  `docs/architecture.md` only for the section you need (data model or endpoint list), not the whole file.

## 2. Branch

`git status`. On `main` and clean: `git switch -c feature/phase-<N>-<slug>` (or `feature/<slug>`).
Uncommitted changes or another branch: ask first. Never push.

## 3. Plan, then stop

Up to ~15 lines: files per layer (db / api / types / web, "none" where nothing changes), the API contract
(method, path, request, response, status codes) and the test names. **Wait for my approval.**
For a one-layer change with no new endpoint, skip the wait: state the plan in two lines and go.

## 4. Build in layer order

Per feature: **db** (model + `npm run migrate:new`, fix the revision by hand, round-trip it) →
**api** (schemas, service, router, tests) → **types** (`npm run gen-types` if the spec changed) →
**web** (route, components, e2e spec if it's a main flow).

- Write the tests with the code, not as a separate pass.
- Reuse what exists (`src/lib/forms.ts`, `src/components/ui/`, repositories, `DomainError`s) before adding new pieces.
- Simplest working version. No new abstraction for a single use, no options nobody asked for.
- While iterating, run only the affected test file (`uv run --directory apps/api python -m pytest tests/<file>`).
- If the plan turns out wrong, stop and tell me instead of growing the scope.

## 5. Check

Run `npm run lint`, `npm run typecheck`, `npm run test`, plus `npm run test:e2e` if the UI changed
(not at the same time as pytest). For UI, open the page on `localhost` in the browser and check it.
Then run the `reviewer` agent once on the diff and fix Critical/High findings.

## 6. Report

A few lines: what was built, files by layer, check results, review verdict, follow-ups. Tick the roadmap
boxes only if everything is green (never "CI is green" or "Reviewed by you"). Don't commit; wait for `/push`.
