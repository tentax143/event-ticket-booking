# Event Ticket Booking System

[![CI](https://github.com/tentax143/event-ticket-booking/actions/workflows/ci.yml/badge.svg)](https://github.com/tentax143/event-ticket-booking/actions/workflows/ci.yml)
[![Deploy](https://github.com/tentax143/event-ticket-booking/actions/workflows/deploy.yml/badge.svg)](https://github.com/tentax143/event-ticket-booking/actions/workflows/deploy.yml)

A full-stack web app for finding and booking tickets to concerts, conferences, sports and theatre.
It was built test-first for the Incubyte "TDD Kata: Event Ticket Booking System" by
**Manish Kumar**, with an AI pair programmer (see [My AI Usage](#my-ai-usage)).

- **Users** register, log in, browse and search upcoming events, book tickets with a live total,
  and view or cancel their bookings.
- **Admins** create, edit and delete events and add seats.

**Live app:** [https://tentax-tickets.duckdns.org](https://tentax-tickets.duckdns.org). To try it
without registering, log in as `reviewer-user@example.com` / `ReviewUser-2026` (a user with a
booking) or `reviewer-admin@example.com` / `ReviewAdmin-2026` (an admin). The demo data resets every
hour; see [Accounts and demo data](#accounts-and-demo-data).

The scope, every business rule as a numbered acceptance criterion (for example `BK-03`), the
architecture and the process are in **[PLAN.md](PLAN.md)**. Test docstrings and commit messages
quote those IDs, so each rule can be traced from the brief to its test and its commit.

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [API](#api)
- [Business rules in brief](#business-rules-in-brief)
- [Local setup](#local-setup)
- [Configuration](#configuration)
- [Accounts and demo data](#accounts-and-demo-data)
- [Running the tests](#running-the-tests)
- [Deployment](#deployment)
- [Design decisions & trade-offs](#design-decisions--trade-offs)
- [My AI Usage](#my-ai-usage)

## Features

**For users**
- Register and log in (JWT). The session survives a reload and ends on any refused token.
- Browse upcoming events, soonest first, with the price, seats left or a "Sold out" badge.
- Search and filter by name, venue, category, date range and price range.
- Book 1 to "seats left" tickets in a dialog that shows the total as you type. Book is disabled
  for sold-out and started events, and the API's refusals are still shown if the list is stale.
- My Bookings: every booking, confirmed or cancelled, with what was paid. Cancel (after a
  confirmation) until the event starts, and the seats go back.

**For admins**
- Create and edit events in forms that check the same rules as the API before sending.
- Delete an event. An event with bookings is refused with `EVENT_HAS_BOOKINGS`, and the dialog
  explains why and only offers Close.
- Add seats, for example to reopen a sold-out event.
- Admin screens are hidden from users and guarded by an `AdminRoute`; the API checks the role on
  every admin call.

**Everywhere**
- One error envelope from the API, field errors shown next to each field.
- Loading, empty and error states on every page, and a not-found page.
- A layout that works from 375 px phones to wide screens (checked in Chrome, see
  [Running the tests](#running-the-tests)).

## Screenshots

All screenshots come from [`frontend/scripts/screenshots.mjs`](frontend/scripts/screenshots.mjs),
run against a local API seeded with `seed-demo` (see [docs/screenshots/](docs/screenshots/)).

| Login | Dashboard |
|---|---|
| ![Login page](docs/screenshots/01-login.png) | ![Dashboard with the filter form and the event cards](docs/screenshots/02-dashboard.png) |

| Search with filters | Booking dialog with a live total |
|---|---|
| ![Concerts up to ₹2,000: one bookable, one sold out](docs/screenshots/03-dashboard-filtered.png) | ![Booking 3 tickets: ₹199.00 × 3 = ₹597.00](docs/screenshots/04-booking-dialog-live-total.png) |

| Sold out: Book is disabled | My Bookings with Cancel |
|---|---|
| ![A sold-out event card with a disabled Book button](docs/screenshots/05-sold-out-book-disabled.png) | ![My Bookings with a confirmed booking and its Cancel button](docs/screenshots/06-my-bookings.png) |

| Admin: events | Admin: create form |
|---|---|
| ![The admin event list with Edit, Add seats and Delete](docs/screenshots/07-admin-events.png) | ![The New event form](docs/screenshots/08-admin-create-form.png) |

| Admin: edit form | Admin: delete refused (EVENT_HAS_BOOKINGS) |
|---|---|
| ![The prefilled Edit form](docs/screenshots/09-admin-edit-form.png) | ![Delete refused because the event has bookings, with only a Close button](docs/screenshots/10-delete-refused-has-bookings.png) |

| Phone (390 × 844) | Phone: event cards |
|---|---|
| <img src="docs/screenshots/11-mobile-dashboard.png" alt="Dashboard on a phone" width="300"> | <img src="docs/screenshots/12-mobile-events.png" alt="Event cards on a phone" width="300"> |

## Tech stack

| Part | Choices |
|---|---|
| Backend | Python 3.12, **FastAPI**, Pydantic v2 + pydantic-settings, **SQLAlchemy 2** (sync, typed `Mapped[]`), **Alembic**, PyJWT (HS256), pwdlib (Argon2id), psycopg 3 |
| Database | **SQLite** file locally and in tests; **PostgreSQL 16** in CI and in production |
| Frontend | **React 19 + TypeScript** (strict), **Vite**, **Tailwind CSS 4**, React Router |
| Tests | pytest, pytest-cov, FastAPI `TestClient`; **Vitest**, React Testing Library, user-event, **MSW** (the API mocked at the network level); playwright-core + Chrome for layout checks and screenshots |
| Quality | ruff (lint + format); oxlint, Prettier, `tsc -b` |
| Delivery | GitHub Actions CI (SQLite + PostgreSQL + frontend + Docker smoke test); Docker Compose on one server behind host nginx + certbot; a self-hosted runner deploys `main` |

## Architecture

```text
HTTP ─▶ api/routes ─▶ services ─▶ repositories ─▶ models (SQLAlchemy) ─▶ DB
          │   ▲            │
          │   └ schemas    └ raises DomainError ──▶ api/errors maps it to the error envelope
          └ deps: session, clock, hasher, current user, admin guard (all overridable in tests)
```

| Layer | Owns | Never |
|---|---|---|
| `api/routes` | Paths, status codes, auth dependencies, mapping schemas to service calls | Business rules or SQL |
| `services` | **Business rules**, one transaction per use case, domain errors | FastAPI or HTTP |
| `repositories` | Queries and persistence, including the atomic seat updates | Deciding outcomes |
| `models` / `schemas` | Tables / request and response bodies with field validation | Behaviour beyond validation |

- Business rules ask an injected `Clock` for "now", so tests fix time and move it; no test sleeps.
- 401 and 403 checks run as FastAPI dependencies, so precedence is always
  401 → 403 → 400 → 404 → 409.
- Domain errors (`services/errors.py`) carry a code and a message; one handler turns each kind
  into its status. Adding a rule means adding an error class, not touching the handler.
- The layers were not designed up front: each was extracted in a `refactor:` commit once a test
  needed it (for example `refactor: extract BookingService and BookingRepository`).

### Folder map

```text
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── main.py            create_app(): routers, CORS, error handlers
│   │   ├── cli.py             python -m app.cli create-admin | seed-demo
│   │   ├── core/              settings, clock, JWT + password hashing, named limits
│   │   ├── db/                engine/session (SQLite pragmas), Base + naming convention, UTCDateTime
│   │   ├── models/            User, Event, Booking
│   │   ├── schemas/           request/response bodies
│   │   ├── repositories/      queries and atomic updates
│   │   ├── services/          business rules, domain errors, demo data
│   │   └── api/               deps.py, errors.py, routes/
│   ├── alembic/               migrations
│   ├── tests/                 api/ (HTTP level), unit/, cli/, concurrency/
│   ├── Dockerfile, docker-entrypoint.sh
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/               typed fetch client, ApiError, useFetch
│   │   ├── auth/              AuthProvider, ProtectedRoute, AdminRoute
│   │   ├── features/          auth/, events/, bookings/, admin/ (pages, dialogs, tests)
│   │   ├── components/        Button, Dialog, ConfirmDialog, fields, states
│   │   ├── lib/               pure helpers: canBook, canCancel, money, dates, search, event form
│   │   └── test/              MSW server, fixtures, render helpers
│   ├── config/                dev-server proxy target (API_PROXY_TARGET)
│   ├── scripts/               check-mobile.mjs, screenshots.mjs (drive a running app in Chrome)
│   └── Dockerfile, nginx.conf
├── deploy/                    docker-compose.prod.yml, .env.production.example, nginx/ site template
├── docs/                      screenshots/, test-report/
├── scripts/check-trailers.sh  every commit must end with the AI co-author trailer
├── .github/workflows/         ci.yml, deploy.yml
├── PLAN.md
└── README.md
```

## API

Every path is under `/api`. "user" means any logged-in account (admins included); send the token as
`Authorization: Bearer <token>`. Interactive docs: `http://localhost:8000/docs` when the API runs.

| Method | Path | Access | Success | Typical refusals |
|---|---|---|---|---|
| GET | `/api/health` | public | 200 `{"status": "ok"}` | |
| POST | `/api/auth/register` | public | 201 user | 400, 409 `EMAIL_TAKEN` |
| POST | `/api/auth/login` | public | 200 `{access_token, token_type, user}` | 401 `INVALID_CREDENTIALS` |
| GET | `/api/auth/me` | user | 200 user | 401 |
| GET | `/api/events` | user | 200 upcoming events, soonest first | 401 |
| GET | `/api/events/search` | user | 200 filtered upcoming events | 400 |
| POST | `/api/events` | admin | 201 event | 400, 403 `ADMIN_REQUIRED`, 409 `EVENT_CODE_TAKEN` |
| PUT | `/api/events/{id}` | admin | 200 event | 400, 404 `EVENT_NOT_FOUND`, 409 `EVENT_CODE_TAKEN` |
| DELETE | `/api/events/{id}` | admin | 204 | 404, 409 `EVENT_HAS_BOOKINGS` |
| POST | `/api/events/{id}/book` | user | 201 booking | 400, 404, 409 `INSUFFICIENT_SEATS` / `EVENT_ALREADY_STARTED` |
| POST | `/api/events/{id}/add-seats` | admin | 200 event | 400, 403, 404 |
| GET | `/api/bookings/me` | user | 200 the caller's bookings, newest first | 401 |
| POST | `/api/bookings/{id}/cancel` | booking owner | 200 booking | 403 `NOT_BOOKING_OWNER`, 404 `BOOKING_NOT_FOUND`, 409 `BOOKING_ALREADY_CANCELLED` / `EVENT_ALREADY_STARTED` |

Search parameters: `name`, `venue` (case-insensitive substrings), `category`, `date_from` and
`date_to` (ISO-8601 with an offset, half-open range), `price_min` and `price_max` (paise,
inclusive). Blank values are ignored; unknown parameters are a 400.

Every error has the same envelope; `errors` appears only for validation errors. Booking 0 tickets
gives:

```json
{
  "code": "VALIDATION_ERROR",
  "detail": "tickets: Input should be greater than or equal to 1",
  "errors": [{ "field": "tickets", "message": "Input should be greater than or equal to 1" }]
}
```

## Business rules in brief

The full, testable list is [PLAN.md §3](PLAN.md#3-business-rules-as-acceptance-criteria).

- **Accounts:** emails are trimmed and lower-cased; passwords are 8 to 128 characters, stored only
  as salted Argon2 hashes. Registration can never create an admin. Login does not say whether the
  email or the password was wrong.
- **Event codes** are 3 to 20 ASCII letters, digits or hyphens, unique regardless of case, and
  stored upper-case. Categories are concert, conference, sports, theatre and other.
- **Times:** an event must start in the future and at most 5 years ahead. It has **started** when
  `now >= starts_at`; only events that have not started are listed, bookable or cancellable.
- **Money** is integer paise (₹1 = 100 paise), up to ₹1,00,000 per ticket. A booking keeps the
  unit price and total from the moment it was made, even if the admin changes the price later.
- **Booking:** `tickets` must be a JSON integer of at least 1 (`2.0`, `"2"` and `true` are
  refused). Seats never go below zero and are never oversold, even with 30 bookings racing for 10
  seats.
- **Cancelling:** only the owner (not even an admin) may cancel, only a confirmed booking, and only
  before the event starts. The whole booking is cancelled and its seats go back once.
- **Deleting** an event with any booking, confirmed or cancelled, is refused, so booking records
  are kept. A started event without bookings can still be deleted.
- **Status codes:** 400 means the request is wrong whatever is stored; 409 means it is valid but
  conflicts with the current state. FastAPI's 422 is never used.

## Local setup

You need **Python 3.12** and **Node.js 22.12 or newer** (CI uses Node 24). Git Bash, Linux and
macOS use the bash commands; Windows PowerShell uses the PowerShell ones.

### Backend (API on http://localhost:8000)

bash:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate            # Git Bash on Windows: source .venv/Scripts/activate
pip install -e ".[dev]"
cp .env.example .env                 # then set JWT_SECRET, ADMIN_EMAIL and ADMIN_PASSWORD
python -c "import secrets; print(secrets.token_urlsafe(48))"   # a value for JWT_SECRET
alembic upgrade head                 # creates the SQLite file event_booking.db
python -m app.cli create-admin       # the admin account from ADMIN_EMAIL / ADMIN_PASSWORD
python -m app.cli seed-demo          # optional: six demo events
uvicorn app.main:create_app --factory --reload
```

PowerShell:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env          # then set JWT_SECRET, ADMIN_EMAIL and ADMIN_PASSWORD
python -c "import secrets; print(secrets.token_urlsafe(48))"
alembic upgrade head
python -m app.cli create-admin
python -m app.cli seed-demo
uvicorn app.main:create_app --factory --reload
```

`create_app` is a factory (`--factory`), so settings are read when the app starts and importing it
never needs secrets.

### Frontend (http://localhost:5173)

The dev server forwards `/api` to the API, so the browser stays on one origin and needs no CORS.

bash:

```bash
cd frontend
npm ci
npm run dev                                              # proxies /api to http://localhost:8000
API_PROXY_TARGET=http://localhost:8001 npm run dev       # an API on another port
```

PowerShell:

```powershell
cd frontend
npm ci
npm run dev
$env:API_PROXY_TARGET = "http://localhost:8001"; npm run dev
```

`API_PROXY_TARGET` can also go in `frontend/.env.local` (see `frontend/.env.example`).
`npm run build` type-checks and writes the production bundle to `frontend/dist/`.

## Configuration

### Backend (`backend/.env` or environment variables)

| Variable | Required | Default | Meaning |
|---|---|---|---|
| `DATABASE_URL` | no | `sqlite:///./event_booking.db` | SQLAlchemy URL. PostgreSQL: `postgresql+psycopg://user:password@host:5432/db` |
| `JWT_SECRET` | **yes** (API) | none | Signs access tokens; at least 32 characters. There is deliberately no default. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | `60` | Token lifetime |
| `CORS_ORIGINS` | no | empty | Comma-separated origins allowed to call the API from another origin. Not needed when the frontend shares the API's origin (dev proxy, or nginx in production). |
| `ADMIN_EMAIL` | **yes** (`create-admin`) | none | The admin account's email |
| `ADMIN_PASSWORD` | **yes** (`create-admin`) | none | 8 to 128 characters |
| `ADMIN_NAME` | no | `Admin` | The admin's display name |

`alembic` and `seed-demo` need only `DATABASE_URL`. Tests ignore `.env`; `TEST_DATABASE_URL` makes
them run on that database instead of a fresh SQLite file (CI uses it for PostgreSQL).

### Frontend

| Variable | Default | Meaning |
|---|---|---|
| `API_PROXY_TARGET` | `http://localhost:8000` | Where `npm run dev` and `npm run preview` forward `/api`. It has no `VITE_` prefix on purpose: it never reaches the bundle. |

### Browser scripts (`frontend/scripts/`)

| Variable | Meaning |
|---|---|
| `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD` | A normal user with at least one confirmed upcoming booking |
| `DEMO_ADMIN_EMAIL`, `DEMO_ADMIN_PASSWORD` | The admin |
| `CHROMIUM_PATH` | Optional: a Chromium-based browser to use instead of the installed Google Chrome |

### Production (`deploy/.env.production.example`)

`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` for the database container, plus the backend
variables above with `DATABASE_URL` pointing at the `db` service. See
[Deployment](#deployment).

## Accounts and demo data

There are no built-in accounts: nothing secret is in the repository.

- **Admin:** set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `backend/.env`, then run
  `python -m app.cli create-admin`. It is safe to re-run: it creates the admin once, never resets
  the password, and refuses (exit 1) if the email already belongs to a normal user, because it
  never promotes accounts. There is no other way to become an admin.
- **Users:** open http://localhost:5173/register and create one.
- **Demo events:** `python -m app.cli seed-demo` adds six upcoming events (3 to 14 days from now)
  covering every category, priced in rupees, with **Jazz by the Bay** sold out (0 seats). It is
  safe to re-run: events whose code already exists are skipped and never changed.

So a typical local demo is: create the admin, run `seed-demo`, register a user, log in as the user
and book something, then log in as the admin to see the admin screens. To try the
`EVENT_HAS_BOOKINGS` refusal, delete the event the user booked.

**Live app ([https://tentax-tickets.duckdns.org](https://tentax-tickets.duckdns.org)):** two demo
logins are published for reviewers:

| Login | Password | Role |
|---|---|---|
| `reviewer-user@example.com` | `ReviewUser-2026` | user, with a confirmed booking for *Hamlet* (so deleting that event shows the `EVENT_HAS_BOOKINGS` refusal) |
| `reviewer-admin@example.com` | `ReviewAdmin-2026` | admin |

Anyone can also register their own user (please use a throwaway email). The real admin is created
from the server's env file, and its password is not published.

The demo data resets every hour. A cron job on the server (not part of this repository) compares
the database with a saved baseline and logs what changed. If something changed, it restores the six
demo events and the demo booking, removes other events and bookings, and keeps registered accounts.
It waits while the site was used in the last 15 minutes, so a session is not reset mid-test. Once a
day it also moves the event dates forward, so the demo events stay upcoming.

## Running the tests

```bash
# Backend (from backend/, venv active)
pytest                                   # the whole suite on fresh SQLite files
pytest --cov --cov-report=term-missing   # with coverage; fails under 90 %
ruff check . && ruff format --check .
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_test pytest

# Frontend (from frontend/)
npm test                 # Vitest
npm run coverage         # with coverage
npm run lint && npm run format:check && npm run typecheck
```

In PowerShell, set the PostgreSQL URL with `$env:TEST_DATABASE_URL = "postgresql+psycopg://..."`
before `pytest`.

### Test summary

From the reports in [docs/test-report/](docs/test-report/), regenerated after the last code change:

| Suite | Tests | Coverage |
|---|---|---|
| Backend: `pytest -v --cov=app --cov-report=term-missing` ([backend.txt](docs/test-report/backend.txt)) | **310 passed** (137 test functions, many parametrised) | **98.87 %** statements and branches (gate: 90 %) |
| Frontend: `vitest run --coverage` ([frontend.txt](docs/test-report/frontend.txt)) | **117 passed** in 23 files | **96 %** statements, **90.74 %** branches, **94.3 %** functions, **97.73 %** lines |

- Most backend tests drive the real app over HTTP (`TestClient`) on a fresh database per test and
  check status, error code and side effects (seats and rows read back). Unit tests cover the UTC
  column type, limits, `require_admin`, CHECK constraints and that the migrations match the models.
- `tests/concurrency/` releases 30 threads at once to book 10 seats: exactly 10 succeed and 20 get
  `INSUFFICIENT_SEATS`. Before the atomic `UPDATE`, a scratch run of the naive version oversold in
  6 runs out of 6.
- CI runs the same backend suite on **PostgreSQL 16** too, plus a migrations up/down check.
- Frontend tests render the whole app with the API mocked by MSW and use the pure helpers
  (`canBook`, `canCancel`, money and date-range helpers) directly.
- jsdom does no layout, so the layout is checked in Chrome with
  [`frontend/scripts/check-mobile.mjs`](frontend/scripts/check-mobile.mjs): it visits every screen
  and dialog at 375 and 390 px and fails if anything scrolls sideways. It needs a running app, so
  it is not part of CI.
- The CI `docker` job builds both production images, starts the production compose file and checks
  the API, the admin login, `seed-demo` on PostgreSQL and the SPA fallback.

## Deployment

```text
            internet
               │ 80/443
        ┌──────▼──────┐  host nginx + certbot (deploy/nginx/event-ticket-booking.conf)
        │    nginx    │
        └──┬───────┬──┘
   /api/ → │       │ → everything else
 127.0.0.1:8020  127.0.0.1:8021
   ┌───────▼──┐  ┌─▼──────────────┐
   │ backend  │  │ frontend       │   deploy/docker-compose.prod.yml
   │ uvicorn  │  │ nginx + dist/  │
   └────┬─────┘  └────────────────┘
        │ compose network only
   ┌────▼─────┐
   │ postgres │  named volume pgdata
   └──────────┘
```

- **Images.** `backend/Dockerfile` (python:3.12-slim, non-root user) starts with
  `docker-entrypoint.sh`: `alembic upgrade head`, then `python -m app.cli create-admin`, then
  uvicorn on 0.0.0.0:8000. Any failing step stops the container. `frontend/Dockerfile` builds the
  bundle with Node and serves `dist/` from nginx:alpine with the SPA fallback
  (`try_files $uri $uri/ /index.html`).
- **Stack.** `deploy/docker-compose.prod.yml` runs postgres:16 (named volume, health check), the
  API published only on `127.0.0.1:8020` and the frontend only on `127.0.0.1:8021`. Nothing but
  host nginx is reachable from outside.
- **Settings.** Every value comes from an env file **outside the repository**
  (`/srv/event-ticket-booking/.env` on the server; keep it `chmod 600`), passed with `--env-file`.
  [`deploy/.env.production.example`](deploy/.env.production.example) documents each variable.
- **Host nginx.** [`deploy/nginx/event-ticket-booking.conf`](deploy/nginx/event-ticket-booking.conf)
  is a server block with a `DOMAIN` placeholder: `/api/` goes to the API, everything else to the
  frontend, with proxy headers, `client_max_body_size` and gzip. Its header comment has the install
  commands; `sudo certbot --nginx -d <domain>` then adds HTTPS and the redirect.
- **Seeding the live app** (once, on the server):
  `docker compose -f deploy/docker-compose.prod.yml --env-file /srv/event-ticket-booking/.env -p event-ticket-booking exec backend python -m app.cli seed-demo`

### How a merge to main deploys

1. A push or merge to `main` runs **CI** (`.github/workflows/ci.yml`) on GitHub-hosted runners:
   backend on SQLite and PostgreSQL, frontend, the Docker image smoke test and the trailer check.
2. When CI succeeds, **Deploy** (`.github/workflows/deploy.yml`) starts on the **self-hosted
   runner** on the server (labels `self-hosted, event-ticket-booking`). It checks out exactly the
   commit CI tested, runs
   `docker compose -f deploy/docker-compose.prod.yml --env-file /srv/event-ticket-booking/.env -p event-ticket-booking up -d --build`,
   polls `http://127.0.0.1:8020/api/health` until it answers 200 (failing after about 60 s, with
   the API's logs), then runs `docker image prune -f`.
3. Deploys run one at a time, in order. Deploy can also be started by hand (`workflow_dispatch`),
   but only for `main`.
4. Each deploy is recorded under the repository's **production** environment (Deployments on the
   repository page), with a link to https://tentax-tickets.duckdns.org.

### Why the runner never runs for pull requests

The repository is public and the runner executes repository code on the server, so code from a
pull request must never reach it.

- Deploy never triggers on `pull_request` or `pull_request_target`: only on `workflow_run` after CI,
  and on `workflow_dispatch`, which needs write access.
- CI itself does run for pull requests, and `workflow_run` fires after those runs too. Its
  `branches: [main]` filter would match a fork's branch that is simply named `main`. So the job also
  requires that CI succeeded for a **push** to `main` **of this repository**
  (`workflow_run.event == 'push'` and `head_repository == github.repository`).
- `workflow_run` always runs the workflow file from `main`, so a pull request cannot edit these
  checks. The token is read-only and is not stored in the server's checkout.
- A fork's pull request could still add a workflow of its own that asks for the self-hosted labels.
  Therefore the repository setting **Settings → Actions → General → fork pull request workflows:
  "Require approval for all external contributors"** (older wording: "all outside collaborators")
  must stay on, so no such workflow runs without the owner's approval.

## Design decisions & trade-offs

The full list, with the reasoning, is [PLAN.md §8](PLAN.md#8-open-questions-and-assumptions).

- **UTC everywhere.** Times are stored and compared as UTC instants by a `UTCDateTime` column type
  (plain `DateTime(timezone=True)` silently drops offsets on SQLite). The API requires an offset
  (`Z` or `+05:30`); the UI shows the viewer's local time and searches by local days.
- **Money in integer paise**, in BIGINT columns: exact arithmetic, nothing through floats, and no
  32-bit overflow on PostgreSQL for large totals.
- **400 vs 409.** 400: the request is wrong whatever is stored (bad input, unknown field, tickets
  `0` or `"2"`). 409: valid, but it conflicts with the current state (sold out, started, code
  taken, has bookings). 422 is never returned.
- **Seats are not editable through PUT.** Bookings and cancels change the count concurrently, so
  writing an absolute value could undo a booking. Capacity only grows, through add-seats.
- **Atomic seat updates.** Booking is one conditional
  `UPDATE … SET seats_available = seats_available - n WHERE seats_available >= n AND starts_at > now RETURNING price`;
  cancel and add-seats add in one statement. CHECK constraints are only a backstop.
- **403 rather than 404** for someone else's booking: clearer, at the cost of revealing that the
  booking id exists.
- **Admins only from the seed command**, which never promotes an existing account. Admins can
  book like anyone, but cannot cancel other people's bookings.
- **Delete refuses events with bookings** to keep booking records; cancelling a whole event with
  refunds is future work. No partial cancellation: cancel and book again.
- **Event endpoints need a login**, as the brief marks them protected, so browsing starts at the
  login page.
- **A 60-minute JWT in `localStorage`**, with no refresh token: simple for the kata, with the
  known XSS trade-off. Any 401 for a stored token ends the session.
- **Strict integers and named bounds** (`MAX_SEATS` 100 000, `MAX_PRICE_PAISE` ₹1,00,000, names up
  to 200 characters, starts at most 5 years ahead): anything beyond them is a 400, never a 500.
- **One origin in production** (host nginx in front of both containers), so CORS stays off.
  `CORS_ORIGINS` exists only for a frontend hosted elsewhere.
- **Hardening deferred.** PLAN.md tags 13 criteria beyond the brief as [H] (for example timing-safe
  login for unknown emails, LIKE-wildcard escaping, a 409 when a duplicate code loses a race). They
  were scheduled last and are **not implemented**; every untagged (core) criterion is.

## My AI Usage

### Tools

- **Claude Code with Claude Opus** (Anthropic), in this repository, as the main pair programmer for
  the whole project: planning, tests, code, refactors, documentation, CI and deployment files.
- **Claude Code's plan-critique and slice-review workflows**, which run separate Claude subagents:
  they critiqued the plan against the brief before any code, and reviewed slices of work.
- **A separate general-purpose Claude assistant** (outside this repository) for scheduling, progress
  reviews, drafting several of the prompts given to Claude Code in this repository (each approved
  by me before it was sent), a manual end-to-end smoke test in the browser, and the server-side
  deployment work: the app server's nginx site, the Let's Encrypt certificate and its renewal
  hand-off to the institutional reverse proxy, the production env file with secrets generated on
  the server, registering the self-hosted runner, and the live demo's reviewer logins and hourly
  data reset. It did not write application code.

### How they were used

- **Plan.** Claude drafted [PLAN.md](PLAN.md) from the brief: user stories, every rule as a numbered
  acceptance criterion, the architecture, HTTP conventions, the slice order and the commit rules.
  AI reviewers critiqued it against the brief, and I decided what changed: for example, deferring
  the 13 hardening criteria to an optional last slice and re-timing the plan.
- **TDD, slice by slice.** For every rule Claude wrote the failing test first and ran it, and the
  failure had to be an assertion or an expected status, not an import error. Then came a `test:`
  commit whose body records the red failure, the least code to pass, the whole suite green and a
  `feat:` commit, and a `refactor:` commit when something was worth improving. Tests that already
  passed were never shown as red: they were marked as characterisation and first proven able to
  fail by temporarily breaking the code. The history has 123 `test:`, 116 `feat:` and 13 `refactor:`
  commits.
- **Reviews and refactors.** Review subagents read the slices; Claude proposed and applied the
  refactors that extracted the services and repositories, the shared test helpers and the atomic
  seat statements.
- **Checks beyond unit tests.** Claude ran a scratch experiment showing the naive booking code
  oversells (6 runs out of 6) before writing the concurrency test. It walked through the real app
  in Chrome (which found the cut-off date pickers fixed in `6a90a1b`), wrote and ran the mobile
  layout check and the screenshot script, and checked the nginx configs with `nginx -t` and the
  workflows with actionlint.
- **Docs and deployment.** Claude wrote the Dockerfiles, the compose file, the nginx template, the
  CI Docker smoke test, the deploy workflow, this README and the test reports, and watched the
  first deploy run.

### What I decided, checked or changed by hand

- I reviewed and approved the plan and made its decisions, such as deferring the hardening
  criteria, using the brief's commit trailer, and the self-hosted deployment and its ports.
- I did not write every instruction to Claude Code myself. Several of the prompts given to Claude
  Code in this repository were drafted by the separate assistant and approved by me before they
  were sent: the kickoff prompt that produced PLAN.md, the slice prompts after the plan, and the
  final finish-the-remaining-work, resume and README-correction prompts.
- I reviewed progress between stages with the separate assistant.
- The manual end-to-end smoke test in the browser (register, book 2 tickets, cancel, search, admin
  list, refused delete) was run by the separate assistant, not by me by hand; I reviewed its
  results.
- The separate assistant did the server-side deployment work: the app server's nginx site, the
  Let's Encrypt certificate and its renewal hand-off to the institutional reverse proxy, the
  production env file with secrets generated on the server, registering the self-hosted runner,
  and the live demo's reviewer logins and hourly data reset. I ran the two setup scripts it prepared on the reverse proxy myself, because they need
  my sudo password there.

### Reflection

- **Speed.** AI made the scope possible in the time: the history from the plan to the deployed
  app has more than 270 small commits, almost all made on 11 Dec 2026.
- **Quality.** Claude was very good at listing edge cases: exact boundaries, strict JSON integers,
  error precedence, UTC on SQLite, 32-bit totals on PostgreSQL. It also needed guardrails, because
  a test written by the same model as the code can share its blind spots. The safeguards were
  separate review agents, the PostgreSQL CI job and real-browser checks; the browser walkthrough,
  for example, found cut-off date pickers that no jsdom test could see.
- **TDD discipline.** Writing the process down in PLAN.md (red must fail on an assertion, a test
  that already passes must first be shown able to fail, push only on green) made the loop
  checkable. In the history, every one of the 116 `feat:` commits directly follows its `test:`
  commit.
- **Cost.** The volume takes time to review. The commit bodies record each red failure and the
  rule IDs, which is what makes the AI's work reviewable commit by commit.

### Attribution and chat history

- Every AI-assisted commit ends with two empty lines and the trailer the brief asks for:
  `Co-authored-by: Claude <AI@users.noreply.github.com>`. `scripts/check-trailers.sh` checks every
  commit, locally before each push and in CI.
- GitHub shows a user called `ai` as a co-contributor only because the brief's example address
  `AI@users.noreply.github.com` belongs to that GitHub account. It is not a person who worked on
  this project.
- [`prompts/`](prompts/) contains the raw transcripts of every Claude Code session used in this
  repository, including the first, aborted kickoff session and the subagent and workflow
  transcripts. How the separate general-purpose assistant's history is provided is described in
  [prompts/INDEX.md](prompts/INDEX.md).
