---
name: next-features
description: List the next features to build from docs/roadmap.md, the unfinished boxes of the current phase in dependency order, each scoped by layer with size and blockers, and recommend what to build first. Read-only.
argument-hint: "[phase number or how many features, optional]"
---

# Next features

Work out what to build next and hand me a short, ordered list. `/build-features <phase>` builds this list in this order.
**Read only:** don't edit, create, commit or tick anything in this skill.

`$ARGUMENTS` may be a phase number (list that phase's features) or a count (for example `3`: list
that many, carrying into the next phase if the current one runs out). With no argument, list every
unfinished feature of the current phase.

## 1. Gather

- Read `docs/roadmap.md`, `docs/architecture.md`, the root `CLAUDE.md`, and the app `CLAUDE.md` and
  `.claude/rules/*.md` that the features will touch.
- The current phase is the first one with an unchecked box. Its unchecked boxes, **except** the
  `Done gate`, are the candidate features.
- For each candidate, check the code to see if it's partly or fully done already. Drop the ones that are fully done
  and say they just need ticking.

## 2. Shape each feature

For each remaining feature, give:

- **Name:** a short kebab-case slug.
- **Roadmap box:** the exact text.
- **Layers:** db, api, types, web, each with a few words or "none".
- **Size:** S (under an hour), M (one session) or L (more than a session; suggest how to split it).
- **Depends on:** other features in the list or earlier phases.
- **Blocked:** anything that needs me first (a "Blocked on you" box, a decision, credentials,
  store URLs). A blocked feature can't be built until that's resolved.

## 3. Order and recommend

- Sort by dependency first, then by risk (wiring and foundations before UI polish).
- Group features that only make sense together (for example, an endpoint and its tests) into one item.
- Recommend which to build first and why, in one or two sentences.

## 4. Report

- **Phase:** N, name.
- A numbered table with columns slug, roadmap box, layers, size, depends on, blocked.
- **Already done, needs ticking:** if any.
- **Recommended next:** the command to run, `/build-features <phase number>` (for example
  `/build-features 3`), plus anything I have to do first (unblock a box, start the database).
