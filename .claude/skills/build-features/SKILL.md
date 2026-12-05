---
name: build-features
description: Build a docs/roadmap.md phase end to end on a feature branch using the project agents - planner plans (wait for approval), test-writer writes failing tests, db-engineer → api-engineer → types → web-engineer implement, reviewer reviews, then checks and summary. Takes a phase number; with none, builds the current phase.
argument-hint: "[phase number, optional]"
disable-model-invocation: true
---

# Build features: Phase $ARGUMENTS

Build the features of one roadmap phase using these steps, in order. Don't skip a step or merge two together.

You are the **coordinator**. The project agents in `.claude/agents/` do the planning, tests and code.
You keep the branch, my approval, type generation, the final checks and the summary. Don't write feature
code or tests yourself; if an agent can't do its part, tell me.

## How to use the agents

- Run them **one at a time** and wait for each to finish before starting the next. They share one
  working tree, so never run two agents that edit files at the same time.
- Each agent starts with no memory of this conversation. Give it everything it needs in the prompt:
  the phase and feature, **its part of the approved plan copied in full** (layer changes, API contract,
  test names), the branch name, and the relevant points from earlier agents' reports.
- Read every report. If an agent reports failing checks, a blocker or a needed change in another layer,
  deal with it before going on (see "When something goes wrong").

## 1. Pick the phase and its features

- **The argument is a phase number** from `docs/roadmap.md` (for example `/build-features 3`).
  With no argument, use the **current phase**: the first phase with an unchecked box.
- If the argument isn't a number, or no phase has that number, list the phases with their status and stop.
- If the phase is already fully ticked, say so and stop.
- If an earlier phase still has unchecked boxes (other than its `Done gate`), warn me and ask whether to
  go on before doing anything else.
- The features are the phase's unchecked boxes, **except** the `Done gate`.
- Leave out anything **blocked on me** (a "Blocked on you" box, missing URLs, credentials or a decision)
  and list what you left out and why.

## 2. Create the feature branch

Before any agent runs, put the work on its own branch:

- **Name:** `feature/phase-<N>-<slug>`, where `<slug>` is the phase name in short lowercase kebab-case
  (for example `feature/phase-3-web-api-wiring`). Tell me the name you chose.
- Run `git status` and `git branch --show-current` first.
  - If I'm already on a `feature/*` branch for this same work, stay on it and say so.
  - If I'm on another non-`main` branch, ask whether to branch from it or from `main`, and stop until I answer.
  - If there are uncommitted changes, list them and ask whether to carry them onto the new branch,
    stash them, or stop. Don't discard anything.
- Otherwise, from `main`: `git pull --ff-only` (skip it and say so if there is no remote or it fails),
  then `git switch -c <branch>`.
- If the branch already exists, ask whether to switch to it or pick a new name. Never delete or reset it.
- Don't push the branch. Every later step happens on this branch.

## 3. Plan with `planner`, then stop

- Run the **planner** agent with the phase number and the feature list from step 1 (including what you
  left out as blocked). Ask for its full plan: scope, changes by layer, API contract, tests, build order,
  risks, boxes already done that just need ticking, and doc conflicts.
- Check the plan against `docs/roadmap.md` yourself: every feature covered, nothing out of scope added.
  If something is missing, send it back to the planner.
- Present the plan to me, adding for each feature **which agents will run** (layers marked "none" mean
  that agent is skipped).

**Stop and wait for my approval.** No agent writes anything until I approve.
If I ask for changes, have the planner revise it and wait again. The approved plan is the contract
for every later step.

## 4. Build, one feature at a time

Build the features in the approved order. Finish one (its tests pass) before starting the next.
Skip any agent whose layer the plan marked "none", and say you skipped it.

### a. Failing tests: `test-writer`

- Run the **test-writer** agent with the feature's test list from the plan and the API contract.
  Tell it the feature isn't built yet, so the tests must **fail for the right reason**
  (a missing route or function, or an assertion), not an import error or a broken fixture.
- Check its report shows that. If not, send it back to fix the tests.

### b. Database: `db-engineer`

- Run the **db-engineer** agent with the plan's db changes.
- Expect back: files changed, the Alembic revision and its round-trip result, new repository methods
  and their signatures, and green `test:api`, `typecheck:api`, `lint:api`.

### c. API: `api-engineer`

- Run the **api-engineer** agent with the plan's api changes and API contract, plus the repository
  methods the db-engineer reported.
- Expect back: endpoints as built, green `test:api`, `typecheck:api`, `lint:api`, and whether the
  OpenAPI spec changed. The test-writer's API tests should now pass.

### d. Types: you

- If the OpenAPI spec changed, run `npm run gen-types` yourself (into `apps/web/src/lib/api/generated/`).
  Never hand-edit the generated files. If `gen-types` doesn't exist yet, say so; in Phase 3 creating it is
  part of the work, so give it to the web-engineer with the API's `/openapi.json` URL.

### e. Web: `web-engineer`

- Run the **web-engineer** agent with the plan's web changes, the endpoints the api-engineer built, and
  the fact that types are regenerated.
- Expect back: routes and components built, green `typecheck:web`, `lint:web` and web build, and what
  to check in the browser.

## 5. Review with `reviewer`

Once every feature in the phase is built, run the **reviewer** agent on the uncommitted diff.

- **Critical** and **High** findings: send each to the agent that owns that layer (db-engineer,
  api-engineer, web-engineer, or test-writer for tests) to fix, then run the reviewer again.
- **Medium** and **Low**: fix if the owning agent can do it quickly, otherwise list them in the summary.

## 6. Run checks

Run these yourself from the repo root, then report what passed and what failed, with the output of any failure:

- `npm run lint`
- `npm run typecheck`
- `npm run test`
- `npm run build`
- Playwright e2e, if the phase has UI and the suite exists.

For UI changes, also check the feature by hand in the browser (Claude in Chrome) and take a screenshot,
using the web-engineer's list of what to look at. Send any failure to the agent that owns it and re-run.
Don't call the work done while anything is red.

## 7. Summarise

- Per feature: what was built, in one or two sentences, and the files changed, grouped by layer.
- Which agents ran for each feature, and any that were skipped.
- Tests added, the reviewer's verdict, and the check results.
- Anything left undone, and any follow-ups (including Medium/Low review findings not fixed).
- The `docs/roadmap.md` boxes this ticks. Tick them only if every check passed. Never tick the
  `Done gate` boxes "CI is green" or "Reviewed by you": those are mine.
- **Don't commit or push.** Wait for me to ask.

## When something goes wrong

- **An agent reports failing checks:** send it back once with the failure output. If it still fails, stop and tell me.
- **An agent needs a change in another layer** (for example the api-engineer needs a new column): go back
  to that layer's agent, then carry on from there. If it changes the approved plan's scope or API contract,
  stop and ask me first.
- **The plan turns out to be wrong** or a feature is bigger than planned: stop and tell me rather than
  quietly changing scope.
- **Postgres isn't up:** ask me to run `npm run db:up`. No agent starts, stops or resets the database.
