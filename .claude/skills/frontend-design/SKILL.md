---
name: frontend-design
description: Load the Sahi Deal Figma file (where the UI is designed) and build or update web UI in apps/web to match it - screens, components, colors, type and spacing. Use when building or restyling any page or component in apps/web, or when asked to match the design or Figma.
argument-hint: "[screen or component name, or a Figma link to a frame, optional]"
---

# Frontend design from Figma: $ARGUMENTS

The UI for Sahi Deal is designed in Figma. This skill loads that file and builds the web UI to match it.

## The Figma file

- **File:** Sahi Deal – UI v2
- **File URL:** https://www.figma.com/design/AkQKFEcZpCLELX8dcVbYrc/Sahi-Deal-%E2%80%93-UI-v2
- **fileKey:** `AkQKFEcZpCLELX8dcVbYrc`

### Screen index (checked 2026-12-05, auth screens added)

Pages: **Components** `0:1` (OfferCard, TopBar, Chip/Tab, ...) and **Screens** `2:2`.
Use these node ids directly instead of calling `get_metadata` to search. Prefer **v3** over **v2** where both
exist. If a node id fails or a screen is missing, call `get_metadata` on `2:2` once and update this table.

| Screen                  | Node     | Size                      |
| ----------------------- | -------- | ------------------------- |
| v3/Home-Web-1440        | `6:406`  | 1440 wide                 |
| v3/Home-Web-1024        | `12:301` | 1024 wide                 |
| v3/Home-Web-768         | `12:475` | 768 wide                  |
| v3/Home-Web-390         | `12:649` | 390 wide (mobile)         |
| v3/Auth-SignIn-1440     | `22:504` | 1440 wide                 |
| v3/Auth-SignUp-1440     | `22:583` | 1440 wide                 |
| v3/Auth-SignIn-390      | `22:665` | 390 wide (mobile)         |
| v3/Auth-SignUp-390      | `22:735` | 390 wide (mobile)         |
| v4/Home-Concept-1440    | `25:538` | 1440 wide (concept)       |
| v4/Home-Concept-390     | `26:543` | 390 wide (concept)        |
| v2/Home                 | `3:221`  | mobile                    |
| v2/Category-Clothing    | `2:127`  | mobile                    |
| v2/Category-Food        | `2:187`  | mobile                    |
| v2/Category-Electronics | `2:224`  | mobile                    |
| v2/Product-Comparison   | `2:264`  | mobile                    |
| v2/Store                | `2:300`  | mobile                    |
| v2/Sign-In              | `2:357`  | mobile                    |
| v2/Share-Offer          | `2:371`  | mobile                    |
| v2/Review-Internal      | `2:406`  | 1280 wide (internal tool) |

If I give you a link to a different file or a branch (`/branch/<branchKey>/`), use that one instead
(the branchKey is the fileKey).

The Figma account is on a Starter plan with a View seat, which has a low monthly limit on Figma MCP calls.
Make as few calls as you can: one `get_metadata` per session, and only the nodes you are building.
If a call is rate limited, run `whoami`, tell me, and stop.

## 1. Open the file

1. Load the Figma design-to-code guidance first: the `/figma-design-to-code` skill if it's listed, otherwise
   read the MCP resource `skill://figma/figma-design-to-code/SKILL.md` (load `ReadMcpResourceTool` with
   ToolSearch if needed). It's required before `get_design_context`. Load the Figma MCP tool schemas with one
   ToolSearch call: `create_session`, `get_metadata`, `get_screenshot`, `get_design_context`, `get_variable_defs`.
2. Call `create_session` with the fileKey and a one-line task description. Reuse its session id on every later Figma call.
3. If a Figma tool fails because the Figma connector isn't connected or signed in, tell me and stop.

## 2. Find what to build

- **`$ARGUMENTS` is a Figma link with `node-id`:** use that node (convert `-` to `:` in the id).
- **`$ARGUMENTS` is a screen name** (for example `home`, `store`, `sign in`): look it up in the screen index
  above and tell me which node you picked. For responsive screens (Home), use every breakpoint frame.
- **`$ARGUMENTS` is a component** (for example `offer card`, `top bar`): call `get_metadata` on the
  Components page `0:1` once, find the match, and tell me which node you picked. If several match, ask.
- **Nothing given:** list the screens from the index (no Figma call needed), and which ones already
  exist in `apps/web/src/app/` or `src/components/`. Ask what to build and stop.

## 3. Read the design

For the chosen node:

- `get_screenshot`: the visual reference. Keep it to compare against at the end.
- `get_design_context`: layout, styles and generated reference code. **It's a reference to adapt, not code to paste.**
- `get_variable_defs`: colors, type, spacing and radius tokens.

Note the states the design shows (hover, empty, loading, error, signed in or out) and the breakpoints
(mobile and desktop frames).

## 4. Map it to this codebase

Before writing, read `apps/web/CLAUDE.md`, `apps/web/AGENTS.md`, `src/app/globals.css`, `src/components/ui/`
and `src/components/`. Then:

- **Tokens:** map Figma variables to the Tailwind theme / CSS variables in `globals.css`. Add a missing token
  there once, by name; never hard-code a hex value, font size or spacing in a component.
- **Components:** reuse an existing component or shadcn/ui primitive (`src/components/ui/`) when one fits; restyle it
  rather than writing a new one. Add new shadcn primitives with the shadcn CLI, not by hand.
- **Data:** the design's sample text and prices are placeholders. Real data comes from the API through the
  typed helper in `src/lib/api/` and the generated types. If the design needs data the API doesn't return, say so;
  don't invent fields.
- **Images and icons:** store product images through `next/image`. Export icons or illustrations from Figma
  only if they're real assets; save them under `apps/web/public/`.

## 5. Build

Follow `apps/web/CLAUDE.md`: server components fetch, client components only for interactivity, URL search
params for filters, `loading.tsx` / `error.tsx` / empty states. Build mobile first and match each breakpoint
in the design. Keep it accessible: semantic elements, labels, keyboard use, alt text, enough contrast (flag any
design color pair that fails contrast instead of silently changing it).

## 6. Compare and check

- Run `npm run dev:web` (with `dev:api` if the page loads data), open the page in the browser (Claude in Chrome)
  at mobile and desktop widths, take screenshots and compare them with the Figma screenshot.
  List any differences you couldn't close and why.
- Run `npm run typecheck:web` and `npm run lint:web` (run `npm run format` first if Prettier complains).

## 7. Report

- The Figma node(s) built, with links.
- Files changed, and tokens or components added.
- Screenshots compared, and the differences that remain.
- Design gaps: missing states, breakpoints or data the API doesn't have.
- Don't commit. Wait for me to ask.
