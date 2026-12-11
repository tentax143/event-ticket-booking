# Event Ticket Booking System — Project Plan

> **Status:** approved 11 Dec 2026 · **Source:** Incubyte "TDD Kata: Event Ticket Booking System" brief · **Deadline:** 13 Dec 2026, 10 PM · **Target submission:** 12 Dec 2026, morning
>
> This is the single source of truth for scope, rules and process. Every acceptance criterion has an ID (e.g. `BK-03`). Test docstrings and commit messages quote these IDs, so each rule can be traced from brief → test → commit.

---

## 1. Project summary

This is a full-stack web app for finding and booking tickets to events such as concerts, conferences, sports and theatre. **Users** register, log in, browse and search upcoming events, book a number of tickets, and view or cancel their bookings. **Admins** manage the catalogue: they create, update and delete events and add seats.

The backend is a RESTful **FastAPI** service on a real database (SQLite locally, PostgreSQL when deployed) and is secured with **JWT**. The frontend is a **React + Tailwind** single-page app. Everything is built test-first. Every business rule below is an acceptance criterion with a failing test written before the code, and the commit history shows **Red → Green → Refactor**.

**Done means:**
- every criterion from the brief is covered by a passing test
- backend coverage is at least 90 %
- public functions document the rule they enforce
- CI is green on SQLite and PostgreSQL, and the app is deployed
- the README has setup steps, demo accounts, screenshots, a test report and **My AI Usage**
- the raw AI chat history is in `prompts/`

---

## 2. User stories

**User (attendee)**
- **US-01** As a visitor, I want to register with my name, email and password, so that I can book tickets.
- **US-02** As a registered user, I want to log in and stay logged in during my session, so that I can use protected features.
- **US-03** As a user, I want to see all upcoming events, soonest first, with price and seats left, so that I can decide what to attend.
- **US-04** As a user, I want to search and filter events by name, venue, category, date range and price range, so that I find relevant events quickly.
- **US-05** As a user, I want to choose how many tickets to book and see the total price, so that I can attend with others.
- **US-06** As a user, I want to see all my bookings, confirmed and cancelled, with what I paid, so that I can keep track of them.
- **US-07** As a user, I want to cancel a booking before the event starts, so that the seats are released when my plans change.
- **US-08** As a user, I want a clear message when an action is refused (sold out, already started, too many tickets), so that I know what to do next.

**Admin**
- **AD-01** As an admin, I want to create an event with a unique event code, so that every event can be identified unambiguously.
- **AD-02** As an admin, I want to update an event's details, so that I can fix mistakes or reschedule.
- **AD-03** As an admin, I want to delete an event created by mistake.
- **AD-04** As an admin, I want to add seats to an event, so that more people can book when capacity grows.
- **AD-05** As an admin, I want admin actions to be impossible for normal users, so that the catalogue cannot be tampered with.
- **AD-06** As an admin, I can also browse and book like any user.

---

## 3. Business rules as acceptance criteria

### 3.0 Conventions used below

**Time**
- **Domain clock.** "now" for business rules comes from an injectable `Clock`, which is fixed in tests.
  - An event has **started** when `now >= starts_at`.
  - It is upcoming, bookable and cancellable only while `now < starts_at`.
  - The boundary `starts_at == now` counts as started and is always tested.
- **Token clock.** JWT `exp` is issued and checked against **real** UTC time, which is PyJWT's behaviour.
  - Moving the fixed clock never affects authentication.
  - Expiry tests mint a token whose expiry is already in the past (a negative lifetime).
- **Past events in tests** are made by creating an event through the API and then moving the fixed clock past its start. Tests never insert rows the API would refuse.

**Responses**
- **Errors.** `→ 409 INSUFFICIENT_SEATS` means status 409 with `"code": "INSUFFICIENT_SEATS"` in the error envelope (§5.5). Tests assert the status and `code`, never the wording.
- **Unchanged** means the test checks it by reading back after the failed request: seats, booking rows and booking status are the same as before.
- **Precedence.** When several rules fail at once, the order is 401 → 403 (role) → 400 → 404 → 403 (ownership) → 409.
  - Among 409s, `EVENT_ALREADY_STARTED` wins.
  - This order holds because the 401/403 checks run as FastAPI dependencies, and service-level 400 checks (such as "start time must be in the future") run before the database lookup.
  - The one exception is a body that is not valid JSON. FastAPI parses the body before running auth, so it gets 400 even without a token. An empty body without a token still gets 401. This was observed on FastAPI 0.167, and tests pin it.

**Limits**
- **Bounds.** The limits are named constants. Values beyond them → 400, and no request may ever return 500. Each bound is tested at the maximum (accepted) and at maximum + 1 (rejected).

  | Constant or field | Allowed range |
  |---|---|
  | `MAX_SEATS` | 100 000 |
  | `MAX_PRICE_PAISE` | 10 000 000 (₹1,00,000) |
  | `name`, `venue` | at most 200 characters after trimming |
  | `starts_at` | at most 5 years ahead |
  | path ids | 1 … 2 147 483 647 |

- **[H] = hardening.** These criteria go beyond the brief's text.
  - **All of them are deferred** to the final Slice H, which runs after deployment and the README, and are cut if no time is left.
  - Slices 1–12 implement only untagged criteria.
  - The 13 [H] criteria are AUTH-08, AUTH-10, AUTH-11, EVT-04, SRCH-02, UPD-06, DEL-05, BK-11, SEAT-05, SEAT-06, CAN-07, CONC-02 and ERR-02.
  - Cheap infrastructure that some of them rely on still lands early, because the core criteria need it too: SQLite `PRAGMA foreign_keys=ON` in Slice 0, and the unique index on `code` in Slice 4.
- **Untagged criteria are the core contract.** They are the brief's rules plus the decisions needed to make those rules testable, such as normalisation, bounds, ordering, the date-range semantics and the error envelope. Some of these decisions are ours rather than the brief's, and §8 lists them so they can be challenged.

### 3.1 Authentication — AUTH
- **AUTH-01** Register with a valid `name`, `email` and `password` → 201 `{id, name, email, role: "user"}`. The response never contains the password or its hash.
- **AUTH-02** The whole email is trimmed and lower-cased; `EmailStr` on its own only lower-cases the domain. Registering an email that already exists, in any letter case → 409 `EMAIL_TAKEN`, and no second user is created.
- **AUTH-03** Each of these → 400 `VALIDATION_ERROR` with field-level details:
  - a missing or blank name, or one longer than 100 characters
  - an invalid email
  - a password outside 8–128 characters
- **AUTH-04** Registration can never create an admin. A body containing `role` or `is_admin` → 400, because unknown fields are rejected, and no user is created.
- **AUTH-05** Passwords are stored only as a salted Argon2 hash. The stored row never contains the plain password.
- **AUTH-06** Login with correct credentials → 200 `{access_token, token_type: "bearer", user}`. The login email is normalised too: register `Alice@Example.com`, log in with `" alice@example.com "` → 200.
- **AUTH-07** Login with a wrong password **or** an unknown email → 401 `INVALID_CREDENTIALS`, with the same message in both cases.
- **AUTH-08** [H] An unknown email still triggers a password check against a dummy hash, so response timing does not reveal which accounts exist. The test uses a spy hasher.
- **AUTH-09** Calling a protected endpoint with a missing, malformed, wrongly-signed or expired token → 401 `NOT_AUTHENTICATED` with the header `WWW-Authenticate: Bearer`.
- **AUTH-10** [H] Each of these also → 401, never 500:
  - an `alg: none` token
  - a token without `sub` or without `exp`
  - a non-numeric `sub`
  - an empty `Bearer` value, or the `Basic` scheme
  - a valid token whose user no longer exists
- **AUTH-11** [H] The token holds only `sub` (the user id as a string, because PyJWT rejects non-string subjects) and `exp`. It is decoded with `algorithms=["HS256"]`, and both claims are required. The role is read from the database on every request. A user token with an extra `role: "admin"` claim still gets 403 on admin endpoints.
- **AUTH-12** `GET /api/auth/me` returns the current user. The SPA uses it to restore a session after a reload.

### 3.2 Admin role guard — ROLE
- **ROLE-01** A non-admin calling any admin endpoint → 403 `ADMIN_REQUIRED`, and nothing changes.
  - The test is parametrised over an `ADMIN_ENDPOINTS` list that grows as the endpoints are built:
    - `POST /api/events` (Slice 3)
    - `PUT` and `DELETE /api/events/{id}` (Slice 7)
    - `POST /api/events/{id}/add-seats` (Slice 9)
- **ROLE-02** The same calls without a token → 401, because authentication is checked before authorisation.
- **ROLE-03** Admins come only from the seed command `python -m app.cli create-admin`, which reads `ADMIN_EMAIL` and `ADMIN_PASSWORD`. It is safe to re-run:

  | State of `ADMIN_EMAIL` | Result |
  |---|---|
  | No user with that email | Creates the admin |
  | Already an admin | Does nothing and exits 0 |
  | Already a normal user | Aborts with a non-zero exit and changes nothing |

  The last case means the command never promotes an account that someone else registered with that email.
- **ROLE-04** Admins can use every user endpoint. This is tested in each slice where the user endpoint exists.

### 3.3 Create event, unique event code — EVT
- **EVT-01** An admin calls `POST /api/events` with these fields → 201 with the stored event and a server-generated `id`:
  - `code`, `name`, `venue`, `category`, `starts_at`
  - `ticket_price_paise`, `seats_available`
- **EVT-02** Event codes are unique and case-insensitive.
  - The trimmed raw input must match `^[A-Za-z0-9][A-Za-z0-9-]{2,19}$` (ASCII only). It is then upper-cased for storage and comparison.
  - Creating `rock-2026` when `ROCK-2026` exists → 409 `EVENT_CODE_TAKEN`, and no event is created.
  - `ß-rock`, `---` and `ab` → 400.
- **EVT-03** Each of these → 400:
  - a required field is missing
  - `name` or `venue` is blank or too long
  - `category` is not one of `concert`, `conference`, `sports`, `theatre`, `other`
  - `starts_at` has no timezone offset, is not after the domain "now", or is more than 5 years ahead
  - `ticket_price_paise` is not an integer in 0 … `MAX_PRICE_PAISE`
  - `seats_available` is not an integer in 0 … `MAX_SEATS`. Zero is allowed, so an event can be announced now and get seats later through add-seats.
  - the body has an unknown field, such as a client-supplied `id`
- **EVT-04** [H] A database unique index also enforces uniqueness. If a create or update loses a race, the integrity error becomes the same 409.

### 3.4 List upcoming events — LIST
- **LIST-01** Requires a valid token, because the brief marks every event endpoint as protected. Without one → 401.
- **LIST-02** Returns only events with `starts_at > now`. Past events, and an event starting exactly now, are excluded.
- **LIST-03** Results are ordered by `starts_at` ascending, then by `id`.
- **LIST-04** Sold-out upcoming events are included with `seats_available: 0`, so the UI can show them as sold out.
- **LIST-05** No upcoming events → 200 `[]`.

### 3.5 Search and filter — SRCH
`GET /api/events/search?name=&venue=&category=&date_from=&date_to=&price_min=&price_max=`
- **SRCH-01** `name` and `venue` are trimmed and matched as case-insensitive substrings. Case-insensitivity covers ASCII only on SQLite but all of Unicode on PostgreSQL, so test data stays ASCII.
- **SRCH-02** [H] `%`, `_` and `\` in the input are matched literally, because LIKE wildcards are escaped.
- **SRCH-03** `category` must match exactly.
- **SRCH-04** The date range is half-open: `date_from <= starts_at < date_to`.
  - Both values are ISO-8601 with an offset and are compared as instants. Tests cover `Z` and URL-encoded `%2B05:30`.
  - The UI sends the local start of the first chosen day and the local start of the day after the last chosen day. An event at 23:30 on the last chosen day is therefore included.
- **SRCH-05** `price_min <= ticket_price_paise <= price_max`. Both bounds are inclusive integers.
- **SRCH-06** Filters combine with AND. Omitted or blank values (an empty string or only spaces) are ignored. A search with no filters returns the same result as the list endpoint.
- **SRCH-07** Only upcoming events are searched, and results use the list ordering.
- **SRCH-08** Each of these → 400:
  - an unknown category
  - a price that is not an integer (`10.5`, `abc`) or is negative
  - `price_min > price_max`
  - `date_from >= date_to`
  - a date without a timezone offset
  - an unknown query parameter
- **SRCH-09** No match → 200 `[]`. Without a token → 401.

### 3.6 Update and delete events — UPD, DEL
- **UPD-01** An admin calls `PUT /api/events/{id}` with the full set of editable fields → 200 with the updated event.
  - The editable fields are `code`, `name`, `venue`, `category`, `starts_at` and `ticket_price_paise`.
  - The `EventUpdate` schema has no `seats_available`, so sending it → 400 (see §8).
- **UPD-02** Changing the code to one used by **another** event, in any letter case → 409 `EVENT_CODE_TAKEN`, and the event is unchanged.
- **UPD-03** Saving an event with its **own** code, unchanged or in a different case → 200. An event never conflicts with itself.
- **UPD-04** The validation from EVT-02 and EVT-03 applies → 400, and the event is unchanged.
- **UPD-05** Unknown id → 404 `EVENT_NOT_FOUND`.
- **UPD-06** [H] An event that has already started cannot be edited → 409 `EVENT_ALREADY_STARTED`. This code wins over `EVENT_CODE_TAKEN`.
- **DEL-01** An admin calls `DELETE /api/events/{id}` on an event with no bookings → 204. The event no longer appears in list or search, and `PUT` on it → 404.
- **DEL-02** An event with any booking, confirmed or cancelled → 409 `EVENT_HAS_BOOKINGS`, and nothing is deleted, so booking records are kept. The confirmed case is tested in Slice 8 and the cancelled case in Slice 11.
- **DEL-03** Unknown id → 404 `EVENT_NOT_FOUND`.
- **DEL-04** A started event with no bookings can still be deleted → 204. Only editing is blocked for started events.
- **DEL-05** [H] Foreign keys are enforced.
  - On SQLite, every connection runs `PRAGMA foreign_keys=ON`, and a test asserts it.
  - A delete that races a new booking hits the foreign key, and the result is 409 `EVENT_HAS_BOOKINGS`, never 500.

### 3.7 Book tickets — BK
`POST /api/events/{id}/book` with body `{"tickets": n}`
- **BK-01** For an upcoming event with at least `n` seats → 201 with the booking, and the event's `seats_available` drops by exactly `n`. The booking contains:
  - `id`, `event_id`, `user_id`, `tickets`
  - `unit_price_paise`, `total_price_paise`
  - `status: "confirmed"`, `booked_at`
  - an `event` summary
- **BK-02** Boundary: when `n` equals the seats available → 201 and seats become 0. Any later booking → 409 `INSUFFICIENT_SEATS`.
- **BK-03** When `n` is the seats available + 1 → 409 `INSUFFICIENT_SEATS`. Seats are unchanged and no booking row is created.
- **BK-04** When `n` is 0 or negative → 400 `VALIDATION_ERROR`. Seats are unchanged and no booking row is created.
- **BK-05** When `n` is not a JSON integer → 400. Seats are unchanged and no booking row is created.
  - This covers `2.0`, `"2"`, `true`, `2.5`, `null` and a missing value.
  - Plain `int` already rejects `2.5`, `null` and a missing value. The test that drives the strict typing must therefore use `2.0`, `"2"` or `true`, which plain `int` would coerce.
- **BK-06** When `n > MAX_SEATS` → 400. This request can never succeed, so it is a 400, never a 500.
- **BK-07** For an event that has already started (including exactly now) → 409 `EVENT_ALREADY_STARTED`, and seats are unchanged. An event that has started **and** is sold out also gets `EVENT_ALREADY_STARTED`.
- **BK-08** Unknown or deleted event → 404 `EVENT_NOT_FOUND`. Without a token → 401.
- **BK-09** The booking record is checked in the 201 response and in the stored row:
  - the user is the caller, and the event is the one booked
  - `tickets` is `n`
  - `unit_price_paise` is the event's price at booking time
  - `total_price_paise = unit_price_paise × tickets`
  - `booked_at` is the injected clock's "now", never sent by the client, serialised as ISO-8601 UTC with `Z`
  - `status` is `confirmed`
- **BK-10** The price is captured at booking time. Book 2 tickets at 1 000 → total 2 000. An admin then changes the price to 1 500. The booking still shows 2 000, and a new booking of 2 tickets → 3 000.
- **BK-11** [H] All or nothing: if inserting the booking fails after the seats were decremented, neither change is saved.
  - The test overrides the booking repository so that `add()` raises.
  - It uses `TestClient(raise_server_exceptions=False)` and expects 500 `INTERNAL_ERROR`, unchanged seats and zero booking rows.
- **BK-12** A user may book the same event more than once. Each booking is a separate record.

### 3.8 Add seats — SEAT
- **SEAT-01** An admin calls `POST /api/events/{id}/add-seats` with `{"seats": n}` → 200 with the updated event, and `seats_available` grows by exactly `n`.
- **SEAT-02** When `n` is 0, negative, not a JSON integer (same strictness as BK-05) or above `MAX_SEATS` → 400, and seats are unchanged.
- **SEAT-03** Non-admin → 403. Without a token → 401. Unknown event → 404 `EVENT_NOT_FOUND`.
- **SEAT-04** Adding seats to a sold-out event makes it bookable again.
- **SEAT-05** [H] If the result would exceed `MAX_SEATS` → 409 `SEAT_LIMIT_EXCEEDED`, and seats are unchanged.
- **SEAT-06** [H] For an event that has started → 409 `EVENT_ALREADY_STARTED`.

### 3.9 My bookings — MY
- **MY-01** `GET /api/bookings/me` returns only the caller's bookings. With two users, each sees only their own.
- **MY-02** Both confirmed and cancelled bookings are returned. The cancelled case is tested in Slice 11.
  - The order is newest first: `booked_at` descending, then `id` descending.
  - Test (a): book A at T+1 min, move the clock back to T, then book B. The expected order is [A, B], even though B has the higher id.
  - Test (b): two bookings at the same instant → the one with the higher id comes first.
- **MY-03** Each item embeds an event summary (`id`, `code`, `name`, `venue`, `category`, `starts_at`), so the UI needs no extra calls. Totals are the stored totals.
- **MY-04** No bookings → 200 `[]`. Without a token → 401.

### 3.10 Cancel a booking — CAN
`POST /api/bookings/{id}/cancel`
- **CAN-01** The owner cancels a confirmed booking before the event starts → 200 with `status: "cancelled"` and `cancelled_at` set to the clock's "now". The event's `seats_available` grows by the booking's `tickets`.
- **CAN-02** Any other user, including an admin → 403 `NOT_BOOKING_OWNER`. The booking and seats are unchanged.
- **CAN-03** A booking that is already cancelled → 409 `BOOKING_ALREADY_CANCELLED`. Seats are not returned a second time.
- **CAN-04** If the event has already started (including exactly now) → 409 `EVENT_ALREADY_STARTED`. The booking stays confirmed and seats are unchanged.
- **CAN-05** Unknown booking → 404 `BOOKING_NOT_FOUND`. Without a token → 401.
- **CAN-06** A cancelled booking is kept, never deleted, with its original tickets and total. The whole booking is cancelled; there is no partial cancellation.
- **CAN-07** [H] When several of these apply, the order is: 404 → 403 → already cancelled → event started.

### 3.11 Concurrency and integrity — CONC
- **CONC-01** No overselling.
  - Setup: an event with 10 seats on a file-backed SQLite database with a busy timeout. 30 threads, each with its own session, are released together and each book 1 ticket.
  - Expected: exactly 10 × 201 and 20 × 409, no 5xx, final seats 0, and exactly 10 confirmed bookings.
  - This is a real red. In a scratch experiment, naive read-modify-write code oversold in 6 of 6 runs (17–25 bookings for 10 seats). The atomic version gave exactly 10 every time.
- **CONC-02** [H] No double refund. Two concurrent cancels of the same booking → one 200 and one 409, and the seats are returned once.
- **CONC-03** Every seat or status change is a single conditional statement built with SQLAlchemy Core.
  - Never use raw `text()` with a datetime parameter. It bypasses `UTCDateTime`, and on SQLite the exactly-now comparison then goes wrong.
  - **Book:**
    - The statement is `update(Event).where(Event.id == id, Event.seats_available >= n, Event.starts_at > now).values(seats_available=Event.seats_available - n).returning(Event.ticket_price_paise)`.
    - Because of `RETURNING`, the price and the seats come from one snapshot.
    - If no row matches, the service re-reads the event and answers 404, then `EVENT_ALREADY_STARTED`, then `INSUFFICIENT_SEATS`, in that order.
  - **Add-seats and cancel** add `n` with `seats_available + n`. Cancel also flips the status with `… WHERE status = 'confirmed'`.
- **CONC-04** Database `CHECK` constraints are a backstop: `seats_available >= 0`, `tickets >= 1`, and the allowed `status` and `category` values. They stop negative values, not lost updates; the guarantee comes from CONC-03.

### 3.12 Error format — ERR
- **ERR-01** Every error uses the envelope `{"code": "...", "detail": "human-readable message", "errors": [...]}`. The `errors` list of `{field, message}` appears only for validation errors.
  - Framework errors use the same envelope:
    - an unknown route → 404 `NOT_FOUND`. This is a different code from the resource 404s, so a missing route can never satisfy a resource test.
    - a wrong method → 405 `METHOD_NOT_ALLOWED`
  - Headers such as `WWW-Authenticate` are preserved.
- **ERR-02** [H] An unexpected exception → 500 `INTERNAL_ERROR` with a generic message. No traceback or SQL reaches the client.

### 3.13 Frontend — UI
- **UI-01** Register and login forms show field errors from the 400 envelope next to each field, and show `EMAIL_TAKEN` and `INVALID_CREDENTIALS` clearly.
- **UI-02** The dashboard lists upcoming events. Each shows the name, venue, category, date and time in local time, price, and either the seats left or a "Sold out" badge.
- **UI-03** The search and filter form sends only the filters that are filled in, built with `URLSearchParams`. Date pickers turn into the half-open local-day bounds from SRCH-04.
- **UI-04** The Book button is disabled when `seats_available == 0` or `now >= starts_at`, using the pure helper `canBook`. A 409 from the API is still handled, because the state can change.
- **UI-05** The booking dialog accepts a whole-number ticket count from 1 to the seats available and shows a live total. On success the seat count updates; API errors are shown in the dialog.
- **UI-06** My Bookings lists each booking's event, tickets, total and status.
  - Cancel appears only when `status == "confirmed"` and `now < starts_at`, using the pure helper `canCancel`.
  - Cancelling asks for confirmation, and the list refreshes afterwards.
- **UI-07** Admin-only screens:
  - create and edit forms, with the same validation as the API
  - delete, with `EVENT_HAS_BOOKINGS` explained
  - add seats
  - all of them hidden from non-admins and blocked by an `AdminRoute`
- **UI-08** The API client sends `Content-Type: application/json`. Any 401 clears the session and redirects to the login page.
- **UI-09** The layout works at 375 px and at 1280 px and wider, with loading, empty and error states on every page. **This is required by the brief and is never cut.**

---

## 4. Tech stack

### Backend
| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Installed locally; modern typing. |
| Web framework | **FastAPI** (≥ 0.122) | Typed validation through Pydantic v2. Dependency injection lets tests override auth, clock and database. OpenAPI docs come free. Since 0.122, a missing bearer header returns 401 instead of 403. |
| ORM | **SQLAlchemy 2.x** (pinned `>=2.0,<2.2`; typed `Mapped[]`, sync sessions) | Portable between SQLite and PostgreSQL. Core `update()` gives atomic conditional updates. Sync sessions keep tests simple. |
| Database | **SQLite** file locally and in tests; **PostgreSQL** in CI and when deployed | The brief requires a real database, not an in-memory one. |
| Migrations | Alembic, with a `MetaData` naming convention | Every model change ships with a migration. A test checks that the migrations match the models. |
| Auth | **JWT** with PyJWT (HS256); passwords hashed with pwdlib (Argon2) | This is what FastAPI's current security tutorial recommends. |
| Validation extras | `pydantic[email]` | `EmailStr` needs email-validator. |
| Config | pydantic-settings | Reads `DATABASE_URL`, `JWT_SECRET` (required, at least 32 bytes, no default), `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`. |
| Tests | **pytest**, pytest-cov, FastAPI `TestClient` | |
| Quality | ruff (lint and format) | |
| Packaging | `pyproject.toml` + venv + pip | uv is not installed on this machine. |

### Frontend
| Concern | Choice |
|---|---|
| Build | **Vite + React + TypeScript** (strict) |
| Styling | **Tailwind CSS** |
| Routing | React Router |
| Data | Typed `fetch` client with small hooks; `AuthContext`; token in `localStorage` |
| Tests | **Vitest + React Testing Library** + user-event + MSW (mocks the API at the network level) |
| Quality | oxlint (the Vite template's linter, warnings as errors), Prettier, `tsc -b`. ESLint was the original choice, but the template now ships TypeScript 7 and typescript-eslint supports only TypeScript < 6.1. |

### Delivery
- **CI (GitHub Actions)** from Slice 0. A PostgreSQL service job is added in Slice 4.
- **Hosting** (changed on 11 Dec 2026 from the original Render + Vercel plan):
  - one server runs `deploy/docker-compose.prod.yml`: PostgreSQL 16, the API image and an nginx image with the built SPA, published on 127.0.0.1 only (API 8020, frontend 8021)
  - host nginx serves both on one domain (`/api/` to the API, everything else to the SPA), with TLS from certbot, so no CORS is needed
  - a self-hosted GitHub Actions runner on the server deploys each push to `main` after CI passes (`.github/workflows/deploy.yml`); it never runs for pull requests
- **Containers:** Docker is not installed on this machine, so the images are built and smoke-tested in CI (the `docker` job) before any deploy.

---

## 5. Architecture

### 5.1 Layers
```
HTTP ─▶ api/routes ─▶ services ─▶ repositories ─▶ models (SQLAlchemy) ─▶ DB
          │   ▲            │
          │   └ schemas    └ raises DomainError ──▶ api/errors maps it to the error envelope
          └ deps: session, clock, hasher, current user, admin guard (all overridable in tests)
```
| Layer | Owns | Must not |
|---|---|---|
| `api/routes` | Paths, status codes, auth dependencies, mapping schemas ⇄ service calls | Contain business rules or SQL |
| `services` | **Business rules**, the unit of work (an explicit `commit()` per use case), domain errors | Import FastAPI or know about HTTP |
| `repositories` | Queries and persistence, including atomic seat updates that return success/failure. Calls `flush()`, and turns `IntegrityError` into a domain error based on the operation, not on parsed constraint names (SQLite and PostgreSQL word them differently). | Decide outcomes; the service picks the error |
| `models` / `schemas` | ORM tables / request and response DTOs with field validation (field-level `StrictInt`, `AwareDatetime`) | Hold behaviour beyond validation |

- **Dependency rule:** imports point only downwards. Services get their repositories, `Clock` and password hasher through FastAPI `Depends`. Tests override them, for example with cheap Argon2 settings, without monkey-patching.
- **Where checks run:**
  - Authentication and role checks (401/403) live in dependencies, never in services. That keeps the precedence order in §3.0.
  - "Start time must be in the future" is a service check against the injected clock. Pydantic's `FutureDatetime` would use the real wall clock and ignore `FixedClock`.
- **Sessions:** `get_session` only closes the session, and rolls back if an exception escaped.
- **Domain errors:**
  - They live in `services/errors.py`: `DomainError(code, message)` with subclasses `InvalidInputError`, `AuthenticationError`, `PermissionDeniedError`, `NotFoundError` and `ConflictError`.
  - `api/errors.py` maps each class to a status, and adds `WWW-Authenticate` on 401.
  - A new rule means adding a subclass; the handler does not change.
- **Layers emerge through refactoring.** Slice 0 scaffolds only the app factory, settings, the database session and the test setup. Services and repositories are extracted in `refactor:` commits once a test needs them (§6.3).

### 5.2 Folder structure
```
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── main.py              # create_app(): routers, CORS, exception handlers
│   │   ├── cli.py               # create-admin, seed-demo
│   │   ├── core/                # config.py, security.py (hasher, JWT), clock.py
│   │   ├── db/                  # engine/session (+ SQLite pragmas), Base + naming convention, UTCDateTime
│   │   ├── models/              # user.py, event.py, booking.py
│   │   ├── schemas/             # auth.py, event.py, booking.py, error.py
│   │   ├── repositories/        # user_repository.py, event_repository.py, booking_repository.py
│   │   ├── services/            # auth_service.py, event_service.py, booking_service.py, errors.py
│   │   └── api/
│   │       ├── deps.py          # get_session, get_clock, get_hasher, get_current_user, require_admin
│   │       ├── errors.py        # exception handlers → error envelope
│   │       └── routes/          # health.py, auth.py, events.py, bookings.py
│   ├── alembic/
│   ├── tests/
│   │   ├── conftest.py          # app with fresh DB per test, FixedClock, user/admin/token helpers
│   │   ├── api/                 # HTTP-level tests, one file per slice
│   │   └── unit/                # security, UTCDateTime, migrations-match-models, pure helpers
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/                 # typed client, DTO types, error parsing
│   │   ├── auth/                # AuthContext, ProtectedRoute, AdminRoute
│   │   ├── features/            # events/, bookings/, admin/ (pages + components)
│   │   ├── components/          # shared UI: Button, Dialog, Toast, …
│   │   ├── lib/                 # pure functions: canBook, canCancel, formatMoney, formatDate, dayRange
│   │   └── test/                # setup, MSW handlers, render helpers
│   ├── Dockerfile, nginx.conf   # production image: vite build served by nginx with the SPA fallback
│   └── package.json
├── scripts/check-trailers.sh    # verifies every commit ends with the co-author trailer
├── docs/                        # screenshots/, test-report/
├── prompts/                     # raw AI chat exports + INDEX.md (required by the brief)
├── .github/workflows/           # ci.yml (tests + image smoke test), deploy.yml (self-hosted deploy)
├── deploy/                      # docker-compose.prod.yml, .env.production.example, nginx/ site template
├── PLAN.md
└── README.md
```

### 5.3 Data model
| Table | Columns and constraints |
|---|---|
| `users` | `id` PK · `name` · `email` UNIQUE (lower-case) · `password_hash` · `role` CHECK in (`user`, `admin`) · `created_at` |
| `events` | `id` PK · `code` UNIQUE (upper-case) · `name` · `venue` · `category` (CHECK, allowed values) · `starts_at` (indexed) · `ticket_price_paise` BIGINT ≥ 0 · `seats_available` INT, CHECK ≥ 0 · `created_at` · `updated_at` |
| `bookings` | `id` PK · `user_id` FK NOT NULL · `event_id` FK NOT NULL (ON DELETE RESTRICT, indexed) · `tickets` INT, CHECK ≥ 1 · `unit_price_paise` BIGINT · `total_price_paise` BIGINT · `status` CHECK in (`confirmed`, `cancelled`) · `booked_at` · `cancelled_at` NULL · index on (`user_id`, `booked_at`) |

- **Timestamps:** every timestamp comes from the injected `Clock`. None comes from a database default.
- **Time storage:**
  - A `UTCDateTime` column type converts to UTC on write and returns timezone-aware UTC on read; a `+05:30` input reads back as the same instant in `Z`.
  - On SQLite, a plain `DateTime(timezone=True)` silently drops the offset without converting: 10:00+05:30 is stored as 10:00 and read back as a naive value.
  - Comparing naive and aware values then breaks the ORM `update()`.
- **Money:** integer paise (₹1 = 100 paise) in BIGINT columns. Arithmetic is exact, and nothing passes through floats.
  - On SQLite, SQLAlchemy `Numeric` round-trips through float, silently.
  - A 32-bit INTEGER total would overflow on PostgreSQL at ordinary values, e.g. 2 500 000 × 1 000.
- **Foreign keys:**
  - SQLite enforces them only with `PRAGMA foreign_keys=ON`, which a connect listener runs on every connection. The same listener sets `busy_timeout`.
  - The `Event.bookings` relationship uses `passive_deletes="all"`, so the ORM never nulls the foreign key on delete.

### 5.4 API contract
| Method | Path | Access | Success |
|---|---|---|---|
| GET | `/api/health` | public | 200 (for deploy health checks) |
| POST | `/api/auth/register` | public | 201 user |
| POST | `/api/auth/login` | public | 200 token + user |
| GET | `/api/auth/me` | user | 200 user |
| GET | `/api/events` | user | 200 upcoming events |
| GET | `/api/events/search` | user | 200 filtered upcoming events |
| POST | `/api/events` | admin | 201 event |
| PUT | `/api/events/{id}` | admin | 200 event |
| DELETE | `/api/events/{id}` | admin | 204 |
| POST | `/api/events/{id}/book` | user | 201 booking |
| POST | `/api/events/{id}/add-seats` | admin | 200 event |
| GET | `/api/bookings/me` | user | 200 bookings |
| POST | `/api/bookings/{id}/cancel` | booking owner | 200 booking |

Every endpoint in the brief is included. `health` and `auth/me` are small additions for deployment and for restoring a session.

### 5.5 Error and HTTP status conventions
**Rule of thumb: 400 means the request is wrong whatever is in the database. 409 means the request is well-formed but conflicts with the current state of a resource.**

| Status | Meaning | Error codes |
|---|---|---|
| 200 / 201 / 204 | Success, created, deleted | — |
| **400** Bad Request | Malformed or invalid input | `VALIDATION_ERROR`, e.g. tickets `0` or `"2"`, an unknown field, a bad category, `date_from >= date_to`, a non-integer id |
| **401** Unauthorized | Not authenticated | `NOT_AUTHENTICATED`, `INVALID_CREDENTIALS` |
| **403** Forbidden | Authenticated but not allowed | `ADMIN_REQUIRED`, `NOT_BOOKING_OWNER` |
| **404** Not Found | The resource or route does not exist | `EVENT_NOT_FOUND`, `BOOKING_NOT_FOUND`, `NOT_FOUND` (route) |
| 405 | Wrong method on an existing route | `METHOD_NOT_ALLOWED` |
| **409** Conflict | A valid request that conflicts with current state | `EMAIL_TAKEN`, `EVENT_CODE_TAKEN`, `INSUFFICIENT_SEATS`, `EVENT_ALREADY_STARTED`, `BOOKING_ALREADY_CANCELLED`, `EVENT_HAS_BOOKINGS`, `SEAT_LIMIT_EXCEEDED` |
| 500 | Unexpected | `INTERNAL_ERROR` (generic message) |

- **No 422 responses.** FastAPI answers validation failures with **422** by default. A `RequestValidationError` handler returns **400** with the envelope instead, for body, query and path errors alike, so clients handle one "your input is wrong" status.
  - The handler builds `field` from the error location defensively, because unparseable JSON has no field name.
- **One place for authentication failures.** We use `HTTPBearer(auto_error=False)` and raise our own `AuthenticationError`, so missing, malformed and expired tokens all produce the same envelope with `WWW-Authenticate: Bearer`.
- **Framework errors use the envelope too.** A handler for Starlette's `HTTPException` puts unknown routes and wrong methods into the envelope and keeps their headers.

---

## 6. TDD plan

### 6.1 Testing strategy
- **Outside-in.** Most backend tests drive the real app through `TestClient` against a fresh SQLite database per test. They assert the status, the error `code` and the side-effects (seats and rows, read back). We don't mock our own database.
- **Unit tests** cover what is pure or security-sensitive:
  - the password hasher, and JWT encode/decode/expiry
  - `UTCDateTime`, and money arithmetic
  - `require_admin` (it returns an admin and refuses a user)
  - a check that `alembic upgrade head` on an empty database matches the models
- **Time:**
  - Domain rules use the `FixedClock` dependency override; no test sleeps.
  - Token expiry uses real time with a negative lifetime (§3.0).
- **Test fixtures** use real-looking email domains (`example.com`), because email-validator rejects `.test` and `localhost`. Hashing uses cheap Argon2 settings.
- **Traceability.** Every criterion has at least one test, with its ID in the docstring, e.g. `"""BK-03: …"""`.
- **Coverage gate.** The backend runs with `pytest --cov --cov-fail-under=90`. Frontend coverage is reported by Vitest.
- **Two databases.** The same backend suite runs on SQLite locally and on PostgreSQL in CI, from Slice 4 on. Differences such as ILIKE, constraint errors, timezones and 32-bit integers therefore show up before deployment.
- **Frontend tests** are written test-first for:
  - the `lib/` helpers: `canBook`, `canCancel`, `dayRange` and `formatMoney`
  - the Book button's disabled states
  - the booking dialog's ticket limits
  - Cancel visibility
  - `AdminRoute`
  - the API client clearing the session on 401
  - showing API error codes

### 6.2 The loop for every slice
1. **Red.** Write one failing test, or a tight group for one rule, and run it. It must fail on an **assertion** or an expected status, not on an import or collection error. Commit with `test:`.
   - If the code under test doesn't exist yet, the red commit may add **signature-only stubs** (`raise NotImplementedError` / `throw new Error("not implemented")`). The commit body lists them.
2. **Green.** Write the least code that passes, then run the **whole** suite. Commit with `feat:` (or `fix:`).
3. **Refactor.** Improve names and structure, with the suite green before and after. Commit with `refactor:`. Skip this step when nothing is worth changing; never make empty commits.

**Tests that pass on the first run** are never presented as red.
- First prove the test can fail, by temporarily removing the production line or inverting the assertion.
- Then commit it as `test:` with a body like "Characterisation: already passes because of <sha>; verified it fails when … is removed".

**A criterion is tested in the first slice where every endpoint it needs exists.**

**Definition of done for a slice:**
- all its criteria have passing tests
- the full suite is green and ruff is clean
- new service and repository functions have a docstring naming the AC ID they enforce
- comments explain why, not what
- the commits follow §7

### 6.3 Slice order
| # | Slice | Covers | Notes and planned refactors |
|---|---|---|---|
| 0 | **Scaffold** | — | `chore:` commit with no behaviour:<br>• `pyproject.toml` with pinned dependencies, app factory, settings<br>• DB session with SQLite pragmas, `conftest` with a fresh DB per test<br>• Alembic with a naming convention<br>• ruff, pytest, and a minimal CI (ruff + pytest)<br>• `.gitignore`, `.gitattributes` (LF), `.editorconfig`, `commit.cleanup=verbatim`<br>Then `GET /api/health` test-first. |
| 1 | **User registration** | AUTH-01…05, ERR-01 (400 envelope) | Green may hash and insert inside the route; refactor extracts `AuthService` and `UserRepository`. Adds the first migration and the migrations-match-models test. |
| 2 | **Login + JWT + current user** | AUTH-06, AUTH-07, AUTH-09, AUTH-12 | Refactor moves the JWT helpers into `core/security`. |
| 3 | **Admin role guard** + seed command | ROLE-03 → ROLE-02 → ROLE-01 (`POST /api/events`) | Seed first, because the admin-token fixture uses it. Then the 401 test, the 403 test, and the `require_admin` unit test. |
| 4 | **Create event + unique code** | EVT-01…03 | Introduces `Clock` and `UTCDateTime`. Adds the PostgreSQL CI job. Refactor extracts the event factory fixture and the DomainError → HTTP handler. |
| 5 | **List upcoming events** | LIST-01…05, ROLE-04 (list) | Boundary cases with the fixed clock; a sold-out event is created with 0 seats. |
| 6 | **Search filters** | SRCH-01, SRCH-03…09 | One filter per red/green pair. Refactor extracts the query builder. |
| 7 | **Update / delete event** | UPD-01…05, DEL-01, DEL-03, DEL-04, ROLE-01 (PUT, DELETE) | Unique code on update, including the event's own code. |
| 8 | **Book tickets (all rules)** | BK-01…10, BK-12, DEL-02 (confirmed), ROLE-04 (book) | Green is **deliberately** the simplest read-modify-write in one transaction; Slice 12 replaces it. Refactor extracts `BookingService`. |
| 9 | **Add seats** | SEAT-01…04, ROLE-01 (add-seats) | |
| 10 | **My bookings** | MY-01, MY-02 (confirmed), MY-03, MY-04 | |
| 11 | **Cancel booking** | CAN-01…06, MY-02 (cancelled), DEL-02 (cancelled), ROLE-04 (cancel own) | |
| 12 | **Concurrency-safe booking and cancel** | CONC-01, CONC-03, CONC-04 | Red: the 30-thread test oversells. Green: Core conditional `UPDATE … RETURNING`. Refactor moves it into `EventRepository.try_reserve_seats()`. |
| F0 | Frontend scaffold | UI-08 | Vite, React, TypeScript, Tailwind, Router, Vitest + RTL + MSW, typed API client. Frontend jobs added to CI. |
| F1 | Auth pages | UI-01, UI-08 | Register, login and logout; session restore through `/auth/me`; protected and admin routes. |
| F2 | Events dashboard + search/filter | UI-02, UI-03, UI-09 | Responsive grid and filter panel with loading, empty and error states. |
| F3 | Booking flow | UI-04, UI-05 | |
| F4 | My Bookings | UI-06 | |
| F5 | Admin UI | UI-07 | |
| DEP | Deployment (tonight, after F5) | — | • The API image's entrypoint runs `alembic upgrade head`, then `python -m app.cli create-admin`, then uvicorn<br>• `seed-demo` for demo events<br>• docker-compose on one server behind host nginx, deployed by a self-hosted runner after CI (changed from Render + Vercel on 11 Dec 2026) |
| DOC | README + submission | — | §9 checklist: README, accounts, screenshots, test report and My AI Usage tonight; `prompts/` and submission on 12 Dec morning. |
| H | **Hardening (optional, last)** | AUTH-08, AUTH-10, AUTH-11, EVT-04, SRCH-02, UPD-06, DEL-05, BK-11, SEAT-05, SEAT-06, CAN-07, CONC-02, ERR-02; §3.0 precedence tests (including path ids) | Same Red-Green-Refactor loop. Cut whatever is left when time runs out. |
| F6 | Extra polish (optional) | — | Animations, toasts, more accessibility work, visual finish. |
| DC | docker-compose | — | postgres + backend + frontend (`deploy/docker-compose.prod.yml`). The CI `docker` job runs `docker compose up --build` and then curls `/api/health`. Now part of DEP. |

### 6.4 Timeline and cut line
| When | Milestone |
|---|---|
| **11 Dec, 15:00** | Backend Slices 0–12 green, untagged criteria only. CI green on SQLite and PostgreSQL. |
| **11 Dec, 21:00** | Frontend F0–F5 done. |
| **11 Dec, tonight** | Deployment (DEP), then the README with setup, accounts, screenshots, test report and My AI Usage. |
| **12 Dec, morning** | If time allows: Slice H, then F6, then docker-compose. Then the final pass:<br>1. regenerate the test report after the last code commit<br>2. export `prompts/` last, after closing every AI session<br>3. submit |

- **Hard deadline:** 13 Dec, 10 PM. It is a safety margin, not the plan.
- **Cut if there is no time, in this order:**
  1. docker-compose
  2. F6 polish
  3. whatever is left of Slice H
- **Never cut:**
  - the untagged (core) criteria, and the UI-09 responsive layout
  - the Red-Green-Refactor history and the co-author trailers
  - the PostgreSQL CI job
  - the README's AI section and `prompts/`

---

## 7. Commit conventions
- **Prefixes:**
  - `test:` for red; it adds failing tests, plus stubs only if needed (§6.2).
  - `feat:` for green; the minimal code that passes.
  - `refactor:` changes no behaviour and leaves the suite green.
  - `fix:`, `docs:`, `chore:`, `ci:`, `build:` and `style:` where they fit.
- **Subject:** at most 72 characters, imperative, naming the behaviour. Example: `test: reject booking that exceeds seats available`.
- **Body:**
  - why the change was made
  - for `test:` commits, the red failure that was observed
  - the acceptance-criterion IDs covered
  - one line on how AI was used, as in the brief's example
- **Small commits:** one rule, or a tight group of rules, per red/green pair.
- **Push after green or refactor,** never straight after a red commit. CI then checks a green tip, while the history still shows the red commits.
- **AI co-author trailer** on **every AI-assisted commit**: the body, then **two empty lines**, then exactly one trailer, as the brief requires. The AI tool's own default attribution lines are not added.

```text
test: reject booking that exceeds seats available

Red: expects 409 INSUFFICIENT_SEATS and unchanged seats when
tickets = seats_available + 1; currently returns 201.
Covers BK-03. AI: Claude drafted this test.


Co-authored-by: Claude <AI@users.noreply.github.com>
```

- **Keeping the two empty lines.** Git's default message cleanup merges consecutive blank lines. Even the brief's own `git commit -m` example ends up with only one. Two settings fix this:
  - `git config --local commit.cleanup verbatim` (Slice 0)
  - for this first commit, `git commit --cleanup=verbatim -F <file>`
- **Message files** are written with LF line endings and no BOM, using a Git Bash heredoc. PowerShell 5.1 `>` and `Out-File` would add a BOM, and CRLF files would store `\r` characters.
- **Checking.** `scripts/check-trailers.sh` checks every commit before a push.
- **No history rewrites.** Already-pushed commits are never amended, rebased or force-pushed, because that would rewrite the Red-Green-Refactor story.
- **No secrets:** `.env` is git-ignored, and `.env.example` documents every variable.

---

## 8. Open questions and assumptions
Each item is the default we will build. Challenge any of them before the slice that depends on it.

1. **Timezones:** everything is stored and compared in UTC. The API requires an offset (`Z` or `+05:30`), and the UI shows the viewer's local time.
2. **"Upcoming":** means `starts_at > now`. Events have no end time, so an event that has started is no longer listed, bookable, cancellable or editable.
3. **Partial cancellation:** not supported. A booking is cancelled as a whole; to get fewer seats, cancel and book again.
4. **Deleting an event with bookings:** refused with 409, to keep booking records. A started event with no bookings can be deleted. An admin "cancel event" flow that releases every booking is future work.
5. **Seats are not editable through PUT.** Booking and cancelling change the count concurrently, so writing an absolute value could undo a booking. Capacity only grows, through add-seats. A guarded "remove seats" is future work.
6. **Search:** only upcoming events are searched. Filters combine with AND, and blank values are ignored. Text matching is case-insensitive; on SQLite that covers ASCII only. The date range is half-open.
7. **Event endpoints need a login:** the brief marks them as protected, so browsing starts at the login page.
8. **Admin accounts:** come only from the seed command. It never promotes an existing account, and there is no role-management UI. Admins can book like anyone else.
9. **Money:** Indian rupees, stored as integer paise in `*_paise` columns. *Confirm the currency before Slice 4*, because the field names spread from there.
10. **Strict integers:** tickets and seats accept only JSON integers, so `2.0`, `"2"` and `true` are rejected. Beyond the technical bounds in §3.0, there is no cap per booking or per user.
11. **Someone else's booking:** gets 403 rather than 404. It is clearer, at the cost of revealing that the booking ID exists.
12. **Event data:**
    - codes are 3–20 ASCII letters, digits or hyphens, case-insensitive, and stored upper-case
    - categories are a fixed list: concert, conference, sports, theatre, other
    - new events must start in the future, at most 5 years ahead
    - an event may be created with 0 seats
13. **Account enumeration:** registration reveals that an email is taken (409). This is a UX trade-off, since there is no email verification. Login does not reveal it, by message or by timing.
14. **Session:** a 60-minute JWT stored in `localStorage`, with no refresh tokens. This is fine for the kata, and the XSS trade-off is noted.

---

## 9. Deliverables checklist (from the brief)
- [ ] The repo is public when submitted. Alternatively, a bundle is created with `git bundle create <full-name>.bundle --all` and checked with `git bundle verify`.
- [ ] A fresh repo whose first commit is dated after the assessment was received, with nothing reused from earlier katas.
- [ ] README contains:
  - [ ] a project explanation
  - [ ] local setup for the backend and the frontend, with PowerShell and bash commands
  - [ ] an API overview
  - [ ] **Accounts**: how to create an admin locally, and throw-away demo admin and demo user logins for the live app
  - [ ] the live URL, with a note about free-tier cold starts
  - [ ] screenshots
  - [ ] a test summary (test count and coverage)
  - [ ] **My AI Usage**: the tools used, how they were used, and a reflection
- [ ] The `python -m app.cli seed-demo` command, safe to re-run, creates about 6 upcoming events across categories, one of them sold out. It is used for screenshots and for evaluators.
- [ ] Screenshots:
  - [ ] login
  - [ ] dashboard with filters
  - [ ] booking dialog
  - [ ] sold-out (disabled) Book button
  - [ ] My Bookings with Cancel
  - [ ] admin forms
  - [ ] a mobile view
- [ ] The test report is regenerated after the last code commit:
  - `docs/test-report/backend.txt` from `pytest -v --cov=app --cov-report=term-missing`
  - `docs/test-report/frontend.txt` from `vitest run --coverage`
- [ ] **`prompts/`** contains every AI session, raw and unedited. Steps, done last, after every AI session is closed:
  1. Copy every session file in its original `.jsonl` form, never converted. Include:
     - the main sessions
     - the aborted kickoff session
     - every subagent and workflow transcript, such as the AI plan reviews
     - any other tool, as share links
  2. Redact only credentials, personal information and local paths. Use literal replacements that keep each line valid JSON, then check that every line still parses.
  3. Search for leftover secrets: `JWT_SECRET`, `ADMIN_PASSWORD`, `postgresql://` and API tokens.
  4. Add `prompts/INDEX.md` listing each file with its tool and session.
  5. Before submitting, check file sizes against GitHub's limits (a warning at 50 MB, a rejection at 100 MB). Don't use LFS, because LFS files are not included in bundles.
- [ ] The AI co-author trailer is on every AI-assisted commit, and `scripts/check-trailers.sh` passes.
- [ ] CI is green, on SQLite and PostgreSQL.
- [ ] Live deployment link (optional, for bonus points).
