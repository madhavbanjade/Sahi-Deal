`# Baseline security audit

## Triage (2026-12-17)

**Fix now** (critical and high):

- H-1: the published dev JWT secret is accepted unless COOKIE_SECURE is on, so sessions can be forged

**Known debt** (fix when the related area is touched, or before a public deploy):

- M-1 rate limiting on login and signup · M-2 session revocation · M-3 cookie defaults and the `__Host-` prefix
- M-4 Postgres bound to all interfaces with default credentials (move to Fix now if this compose file is used anywhere but local dev)
- M-5 user enumeration through signup
- L-1 to L-6: security headers, `/docs` and 422 bodies echoing input, image-host allow-list, scraper SSRF (suspected), password policy, login CSRF (suspected)
- I-1 JWT `iss`/`aud` and the unused CORS methods · I-2 reviews will need ownership checks when they are built

Not yet audited: git history for secrets, `npm audit` and uv dependency audit, full scraper adapters, CI config.

Whole-codebase audit of `main` at b7633df (2026-12-17). Report only; nothing was changed. Map: `02-architecture.md`.
Model: anonymous vs signed-in only, no roles. The only authenticated endpoint is `GET /auth/me`, and no owned
resources are exposed, so there is no IDOR or tenant surface today (it will appear with reviews).

Verdict: FAIL on the deploy-readiness bar (1 high, 5 medium). No critical findings. No SQL injection, XSS or open redirect found.

## Findings (by severity)

### H-1 High: published dev JWT secret accepted unless COOKIE_SECURE is on

- `apps/api/src/sahi_deal/config.py:34,38,50-58`
- Problem: `jwt_secret` defaults to a public constant. The guard rejects it only when `cookie_secure` is true, and `cookie_secure` defaults to false. A deploy that forgets both variables boots with the public secret and a non-Secure cookie.
- Exploit: anyone who reads the repo runs `jwt.encode({"sub":"1","exp":...}, DEV_JWT_SECRET, "HS256")`, sends it as `sahi_session`, and `GET /auth/me` returns that user's email and display name. IDs are sequential, so they can walk every account.
- Fix: reject `DEV_JWT_SECRET` unless an explicit `ENV=dev` flag is set (fail closed), instead of keying it on `cookie_secure`.

### M-1 Medium: no rate limiting or lockout on login and signup

- `apps/api/src/sahi_deal/api/auth.py:86-117`, `services/auth.py:18,37-75`
- Problem: no per-IP or per-account throttle. The argon2 work is capped at 4 concurrent threads at 64 MiB each.
- Exploit: (a) unlimited password guessing against a known email. (b) a flood of login or signup requests fills the 4-slot limiter, so every real login queues and times out (cheap DoS).
- Fix: add per-IP and per-email rate limits (reverse proxy or slowapi) on `/auth/*`, and a bounded queue wait.

### M-2 Medium: sessions cannot be revoked; logout does not invalidate the token

- `api/auth.py:120-125`, `services/security.py:45-51`, `services/auth.py:91-99`
- Problem: the JWT is stateless with a 7-day life. Logout only clears the cookie. There is no `jti`, no per-user token version, and no invalidation on password change (no change-password endpoint exists yet either).
- Exploit: a stolen cookie (shared machine, log leak, proxy) works for up to 7 days after the victim logs out.
- Fix: add a `token_version` column on users, put it in the token, and bump it on logout and password change. Or use a server-side session table.

### M-3 Medium: insecure cookie defaults (Secure off) and no cookie hardening

- `config.py:38`, `api/auth.py:58-68`
- Problem: `cookie_secure=False` by default. There is no `__Host-` prefix, so a sibling subdomain or an HTTP MITM can set or overwrite `sahi_session` (session fixation, login CSRF).
- Exploit: on an HTTP deployment, a network attacker sniffs the session cookie.
- Fix: default `cookie_secure` to true (opt out for local dev) and rename the cookie to `__Host-sahi_session`.

### M-4 Medium: Postgres published on all interfaces with default credentials sahi/sahi

- `docker-compose.yml:5-9`; defaults in `config.py:24-25`
- Problem: `"${POSTGRES_PORT:-5432}:5432"` binds 0.0.0.0, and the password is `sahi`.
- Exploit: anyone on the same LAN (cafe or office Wi-Fi) connects with `sahi:sahi`, reads password hashes and emails, or writes products.
- Fix: bind `127.0.0.1:${POSTGRES_PORT}:5432` and take the password from `.env`. Production must not reuse these defaults.

### M-5 Medium: user enumeration through signup (409) and timing

- `services/auth.py:44-45`, `api/auth.py:91`
- Problem: signup answers 409 "email taken", which confirms an account exists. The check also returns before the argon2 hash, so the timing differs too. Login itself is handled correctly.
- Exploit: scripted probes with a list of emails find who has an account, which feeds targeted phishing and credential stuffing. Combined with M-1 there is no throttle.
- Fix: accept the leak, or send a uniform "check your email" response (needs email verification). At minimum rate-limit signup.

### L-1 Low: no security headers (web and API)

- `apps/web/next.config.ts` (no `headers()`), `apps/api/src/sahi_deal/main.py`
- Problem: no CSP, `X-Content-Type-Options`, `Referrer-Policy`, `frame-ancestors` or HSTS.
- Exploit: clickjacking of the login form. No CSP backstop if an XSS ever lands.
- Fix: add a `headers()` block in `next.config.ts` (CSP, nosniff, DENY framing, HSTS in prod).

### L-2 Low: OpenAPI docs and 422 bodies echo input

- `main.py:40` (default `/docs`, `/redoc`, `/openapi.json` on); FastAPI 422 responses include `input` (the submitted value).
- Problem: a rejected signup or login returns the submitted password inside the 422 body. It only goes back to the same client, but any logging proxy or APM captures it.
- Exploit: passwords land in proxy or APM logs.
- Fix: disable docs in prod and add a `RequestValidationError` handler that drops `input`.

### L-3 Low: scraped image host not tied to the next/image allow-list

- `scrapers/base.py:39` (`HttpUrl`, any host), `apps/web/next.config.ts:9-12`, `deal-card.tsx:36`, `deals/[id]/page.tsx:47`
- Problem: the scraper accepts any http(s) image URL, but the web only allows two hosts and paths.
- Exploit: a compromised or changed store returns an off-list image host. In dev `next/image` throws and the card or detail page 500s (availability only). The allow-list itself is tight, so there is no image-proxy SSRF.
- Fix: validate that `image_url` host and path match the store's allow-list at ingest, and fall back to `None`.

### L-4 Low (suspected): pagination links and redirects in scrapers are not host-pinned

- `scrapers/base.py:77-93,160-171`, `mudita.py:21`
- Problem: `next_page()` URLs come from scraped HTML, and `follow_redirects=True`. Robots is checked on the redirect target only after the request is made. There is no host allow-list or private-IP block.
- Exploit: a hostile or compromised store page links "next" to `http://169.254.169.254/` or `http://localhost:...`. The worker issues a GET, and the response is parsed but not stored, so the main risk is blind SSRF. I did not read the adapters' `next_page` implementations in full.
- Fix: pin each fetch to the adapter's origin and reject private or link-local resolutions.

### L-5 Low: weak password policy

- `api/auth.py:24`
- Problem: length 8 to 128 only. No common-password or breach check.
- Exploit: credential stuffing and guessable passwords are accepted.
- Fix: add a breached-password or common-list check, or raise the minimum length.

### L-6 Low (suspected): login CSRF depends on FastAPI strict content-type

- `main.py:41-47`
- Problem: CORS and SameSite=Lax cover the browser, but no CSRF token or Origin check exists. Safe only if the JSON body parser rejects `text/plain` (FastAPI's strict content-type check). I did not verify the pinned FastAPI version.
- Exploit: an attacker site auto-submits a form that logs the victim into the attacker's account.
- Fix: verify the version enforces strict JSON, or add an `Origin` allow-list check on POST.

### I-1 Info: JWT has no `iss`/`aud`; `PATCH`/`DELETE` allowed in CORS with no such routes

- `security.py:48`, `main.py:45`
- Fix: add claims when a second consumer appears. Trim CORS methods to the routes that exist.

### I-2 Info: reviews will need ownership checks

- `ForbiddenError` and `OptionalUser` are defined but unused. When review endpoints land, enforce owner-only PATCH/DELETE in the service and add tests.

## Checked, OK

- SQL injection: `deals.py` repository uses bound parameters. `sort` is an enum mapped through a fixed dict, `category` is a Literal, and ILIKE wildcards are escaped. The trigram `q` is a bound literal. `page`, `page_size` and the price filters are bounded.
- Password storage: argon2id with rehash on login. Login timing is equalised with a dummy hash. Responses are a uniform 401, and the hash is never serialised.
- JWT verification: the algorithm is pinned to HS256, `exp` and `sub` are required, and `sub` is parsed strictly. Expired, forged and deleted-user tokens return None.
- CORS: `*` is rejected by validator, origins are exact, allowed headers are `Content-Type` only.
- Cookie flags: HttpOnly, SameSite=Lax, no Domain. (Secure default: see M-3.)
- Stored XSS: no `dangerouslySetInnerHTML` in `apps/web/src`. Product names render as React text. `product_url` is validated as http(s) (no `javascript:`), and external links use `noopener noreferrer`.
- Open redirects: all auth navigation is `router.push("/")` with fixed targets. There is no `next` or `returnTo` parameter.
- Authorization: the only protected route (`/auth/me`) returns the caller's own record. Deal reads are public by design and apply the deal predicate (inactive products and stores are not exposed). Store responses omit `scraper_key`.
- Error handling: domain errors map to fixed messages. No stack traces or SQL were seen in `detail`.
- Token exposure: the web never reads the token. Server fetches forward only the cookie header.
- Scraper politeness and bounds: robots.txt is enforced (fails closed), pages are capped at 50, and the timeout is 20 s.
- Secrets in git: only `apps/api/.env.example` and `apps/web/.env.example` are tracked. No `.env` was read.

## Not checked

- Git history for previously committed secrets (the history search command was blocked).
- Dependency vulnerabilities (`npm audit`, `uv pip audit` not run). Dependency pins were not reviewed.
- Full contents of `kapadaa.py`, `mudita.py`, `ingest/runner.py` and `worker.py` beyond grep. Alembic migrations. `.github` CI config. Playwright and e2e seeds.
- Real deployment config (reverse proxy, TLS, `X-Forwarded-For` handling), since none is in the repo.
