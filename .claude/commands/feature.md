---
description: Build a feature end to end - explore, plan (wait for approval), failing tests, implement db → api → types → web, check, summarise
argument-hint: <feature name or short description>
---

# Feature: $ARGUMENTS

Build **$ARGUMENTS** using the steps below, in order. Don't skip a step or merge two together.
If `$ARGUMENTS` is empty, ask which feature to build and stop.

## 1. Explore

- Find the feature in `docs/roadmap.md` (which phase, which boxes) and `docs/architecture.md`.
  If neither covers it, say so.
- Read the code it will touch in each layer: models and migrations, services, routers and schemas,
  web routes and components, and the existing tests.
- Note what already exists, what is missing and any blockers (for example a phase that isn't done yet).
- Read only. Don't edit anything in this step.

## 2. Plan, then stop

Present a short plan:

- **Scope:** what is in and what is out.
- **Changes by layer:** files to add or change for db, api, types and web. Mark any layer with nothing to do as "none".
- **API contract:** new or changed endpoints, with request and response shapes and status codes.
- **Tests:** the test cases you will write, named and grouped by file.
- **Risks and open questions.**

Then **stop and wait for my approval.** Don't write tests or code until I approve.
If I ask for changes, revise the plan and wait again.

## 3. Write failing tests

- Write the tests from the approved plan first: pytest under `apps/api/tests/`, and Playwright under
  `apps/web/e2e/` for UI flows.
- Run them and show they **fail for the right reason** (the feature is missing), not because of
  import errors or a broken fixture. Fix the test until it fails the right way.

## 4. Implement, one layer at a time

Go in this order. Finish each layer and run its checks before starting the next:

1. **db:** SQLAlchemy models and a new Alembic revision (autogenerate it, then review it by hand) in `apps/api`.
2. **api:** Pydantic schemas, then repository, service and router. Follow `.claude/rules/api-design.md`.
   Run `npm run test:api` and `npm run typecheck:api`.
3. **types:** regenerate the web client types from the API's OpenAPI spec (`npm run gen-types`, into
   `apps/web/src/lib/api/generated/`). Never hand-write or hand-edit them. If `gen-types` doesn't exist yet, say so.
4. **web:** routes and components following `apps/web/CLAUDE.md`. Run `npm run typecheck:web` and `npm run lint:web`.

There are no shared packages: types flow from the API to the web through generated OpenAPI types,
which is why they come after the API. Skip any layer the plan marked "none" and say you skipped it.
If the plan turns out to be wrong, stop and tell me rather than quietly changing scope.

## 5. Run checks

Run them all from the repo root, then report what passed and what failed, with the output of any failure:

- `npm run lint`
- `npm run typecheck`
- `npm run test`
- `npm run build`
- Playwright e2e, if the feature has UI and the suite exists.

For UI changes, also check the feature by hand in the browser (Claude in Chrome) and take a screenshot.
Fix failures and re-run. Don't call the work done while anything is red.

## 6. Summarise

- What was built, in one or two sentences.
- Files changed, grouped by layer.
- Tests added, and the check results.
- Anything left undone, any follow-ups, and which `docs/roadmap.md` boxes this ticks. Tick them only if every check passed.
- Don't commit. Wait for me to ask.
