---
name: push
description: Check, commit and push the current work to GitHub - runs lint, typecheck and test, commits with a conventional message, and pushes the current branch (never main). Only runs when the user types /push.
argument-hint: "[commit message, optional]"
disable-model-invocation: true
---

# Push: $ARGUMENTS

Commit the current changes and push the branch to `origin` (GitHub). Typing `/push` is my go-ahead to
commit and push, so don't ask again unless one of the **stop** cases below happens.

## 1. Look at the state

Run `git branch --show-current`, `git status --short`, `git diff HEAD --stat` and `git log --oneline -5`
in one command.

- **Nothing to commit and nothing unpushed:** say so and stop.
- **Nothing to commit but unpushed commits:** skip to step 5 (push).
- **On `main` (stop):** never commit or push to `main`. Suggest a branch name from the changes
  (`feature/...`, `fix/...`, `chore/...`, `docs/...`) and ask whether to create it. After I answer,
  `git switch -c <branch>` (the changes come with it) and carry on.
- **Detached HEAD, a rebase or merge in progress (stop):** tell me and stop.

## 2. Check what's going in

Read the list of changed and untracked files. **Stop and ask** if any of these show up:

- Secrets or local-only files: `.env` or `.env.*` (except `.env.example`), `CLAUDE.local.md`,
  `.claude/settings.local.json`, keys, tokens, credentials, `*.pem`.
- Generated or build output: `node_modules/`, `.next/`, `.venv/`, `dist/`, `__pycache__/`.
- Large binaries, or files that look unrelated to the work on this branch.

Also scan the diff for hard-coded secrets (API keys, passwords, connection strings with a password).
Deleted files are fine, but list them so I see them.

## 3. Run the checks

From the repo root: `npm run lint`, `npm run typecheck`, `npm run test`. If these already passed in this
session and nothing changed since, say so and skip them.

- All green: carry on.
- `lint` fails only on formatting: run `npm run format`, then re-run `lint`.
- **Anything still red (stop):** show the failing output and ask whether to fix it first or push anyway.
  Never push red without my say-so, and say in the summary if I chose to.
- Tests need Postgres. If it isn't up, ask me to run `npm run db:up`; don't count that as a pass.

## 4. Commit

- Stage the files by name (`git add <paths>`), not `git add -A`, so nothing unexpected sneaks in.
- Message: if `$ARGUMENTS` is given, use it (add a `type:` prefix if it has none). Otherwise write one
  from the diff in this repo's style: `<type>: <summary>`, lowercase, under 72 characters, where type is
  `feat`, `fix`, `chore`, `docs`, `test`, `refactor` or `style`. Add a short body (a few `- ` lines) if the
  change spans several areas.
- End the message with the co-author trailer from the current attribution instructions.
- Commit with a heredoc so the message keeps its lines. Never use `--no-verify` or `--amend` on a commit
  that's already pushed.

## 5. Push

- `git push -u origin <branch>` (the `-u` only matters the first time).
- **Never force-push.** If the push is rejected because the remote has new commits, run
  `git pull --rebase origin <branch>`; if that conflicts, `git rebase --abort`, tell me and stop.
- If it fails on auth or network, show the error and stop.

## 6. Report

- Branch, commit hash and message, and the files committed.
- Check results (or which red checks I chose to push anyway).
- The pull request link: GitHub prints one on the first push of a branch. If not, give
  `https://github.com/madhavbanjade/Sahi-Deal/compare/<branch>?expand=1`.
- Don't open or merge a pull request. `gh` isn't installed; for a PR with review and CI watching, use `/ship`.
