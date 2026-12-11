export const meta = {
  name: 'plan-critique',
  description: 'Critique PLAN.md against the kata brief from 4 lenses and empirically fact-check its technical claims',
  phases: [
    { title: 'Critique', detail: 'brief coverage, testability, API/architecture, process/feasibility' },
    { title: 'Fact-check', detail: 'run small experiments in a scratch venv to verify technical claims' },
  ],
}

const PLAN = 'D:/GIT REPO MAIN/event-ticket-booking/PLAN.md'
const BRIEF = 'D:/GIT REPO MAIN/Incubyte_docs/assessment.pdf'
const FAQ = 'D:/GIT REPO MAIN/Incubyte_docs/faq.pdf'
const KICKOFF = 'D:/GIT REPO MAIN/Incubyte_docs/kickoff_prompt.txt'
const SCRATCH = 'C:/Users/Administrator/AppData/Local/Temp/claude/s/339722774832/scratchpad/factcheck'

const COMMON = `
Context: a candidate is doing the Incubyte "Event Ticket Booking System" TDD kata (deadline 13 Dec 2026 10 PM; today is 11 Dec 2026).
Files (read them yourself; do NOT edit any of them):
- The brief: ${BRIEF} (read every page with the Read tool)
- Hiring FAQ (what evaluators value): ${FAQ}
- The user's own requirements for the plan (8 required sections, fixed tech stack, fixed slice order): ${KICKOFF}
- The plan under review: ${PLAN}
The plan is a planning document only (no code yet). The tech stack and slice order were dictated by the user and are NOT up for debate; everything else (rules, status codes, data model, decisions, assumptions) is.
Rules for you: read-only on the repository — never create or modify files in D:/GIT REPO MAIN. Report only concrete, actionable problems: something wrong, missing, contradictory, untestable, or likely to be challenged in an interview. No stylistic nitpicks, no rewriting the whole plan, no scope explosion (the candidate has ~2.5 days). For each finding cite the plan section/ID and give the exact change you'd make. If something is fine, don't report it. Return at most 12 findings, most important first.`

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          location: { type: 'string', description: 'plan section or AC id' },
          issue: { type: 'string' },
          evidence: { type: 'string', description: 'quote from brief/plan or reasoning' },
          suggested_change: { type: 'string' },
        },
        required: ['severity', 'location', 'issue', 'evidence', 'suggested_change'],
      },
    },
  },
  required: ['findings'],
}

const LENSES = [
  { key: 'coverage', prompt: `${COMMON}
Your lens: BRIEF COVERAGE & FIDELITY. Build a checklist of every requirement in the brief (each endpoint and its semantics, each event field, each business rule clause, each frontend functionality bullet, each process guideline, each deliverable) and of each item the kickoff_prompt.txt demands the plan contain. Find anything the plan omits, contradicts, weakens, or over-reaches on (e.g. adds a restriction the brief does not imply without flagging it as an assumption). Pay special attention to the exact wording of the business rules (unique event code on add AND update; ticket count whole number >=1 and <= seats available, seats unchanged on invalid; no past events; booking record fields incl. total price at time of booking, date/time of booking, status; cancellation only by owner, only before start, marks cancelled, returns seats, not twice) and to the frontend bullets (Book button disabled if sold out or started; Cancel button only on cancellable bookings; admin add/update/delete/add-seats UI).` },
  { key: 'testability', prompt: `${COMMON}
Your lens: TESTABILITY & EDGE CASES of section 3 (acceptance criteria). For each AC ask: could a developer write a deterministic automated test from this sentence alone, with an unambiguous expected status/code/side effect? Find ACs that are ambiguous, untestable, contradict each other (e.g. precedence rules vs individual ACs, validation 400 vs 409 rule), or are missing important edge cases (boundaries, idempotency, ordering ties, normalisation, unicode/whitespace, very large numbers, concurrency between different operations such as booking vs add-seats vs cancel vs update price vs delete, deleting an event while a booking is in flight, time-zone boundaries in search, token edge cases). Also check that the test strategy in section 6.1 can actually produce the states the ACs need (e.g. past events created via a moving fixed clock).` },
  { key: 'api-architecture', prompt: `${COMMON}
Your lens: API DESIGN, HTTP SEMANTICS, DATA MODEL, SECURITY and ARCHITECTURE — as a senior Incubyte interviewer who will grill the candidate on every choice. Scrutinise: the 400-vs-409 rule and each assignment of a status to an error; 403 vs 404 for another user's booking; PUT semantics (full replacement minus seats); delete policy; money as integer minor units; UTC handling; strict integer tickets; JWT design (claims, expiry, role from DB); password hashing choice; account enumeration; layering (routes -> services -> repositories -> models/schemas), where transactions live, where the atomic conditional UPDATE belongs, domain error mapping; SOLID claims; data model constraints/indexes; anything that would be awkward to implement in FastAPI + SQLAlchemy 2.0 on both SQLite and PostgreSQL. Flag choices that are indefensible or inconsistent, and decisions that are missing entirely. Do not flag choices that are reasonable and already justified.` },
  { key: 'process', prompt: `${COMMON}
Your lens: TDD PROCESS, COMMITS, PLAN FEASIBILITY and DELIVERABLES. Check: the slice order and whether each slice can start with a red test that fails for the right reason (not ImportError/collection error) given what earlier slices built; whether the role-guard slice before create-event is workable; whether the concurrency slice's red/green story is honest; commit conventions vs the brief's exact co-author instructions (two empty lines then the trailer; the user wants 'Co-authored-by: Claude <AI@users.noreply.github.com>'); the push/CI strategy with red commits; the timeline realism and cut line; the deliverables checklist vs the brief (README sections, screenshots, test report, prompts/ folder rules, git bundle, fresh repo first-commit date, optional deployment); the frontend testing plan; CI/deploy/docker-compose plan (note: Docker is NOT installed on the dev machine; Python 3.12, Node 26, npm 11, gh CLI are; uv is not). Point out gaps that would cost the candidate marks.` },
]

const FACT = {
  type: 'object',
  properties: {
    environment: { type: 'string', description: 'package versions actually installed and used' },
    checks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          claim: { type: 'string' },
          verdict: { type: 'string', enum: ['confirmed', 'refuted', 'nuanced', 'could_not_verify'] },
          evidence: { type: 'string', description: 'exact observed output / doc quote' },
          implication_for_plan: { type: 'string' },
        },
        required: ['claim', 'verdict', 'evidence', 'implication_for_plan'],
      },
    },
  },
  required: ['environment', 'checks'],
}

const factPrompt = `${COMMON}
Your job is different: EMPIRICALLY FACT-CHECK the technical claims the plan relies on, by running small experiments. Work ONLY inside the scratch directory ${SCRATCH} (create it). Create a Python venv there with the system Python 3.12 (python -m venv), pip install the latest fastapi, uvicorn is not needed, httpx, sqlalchemy, pydantic, pydantic-settings, pyjwt, "pwdlib[argon2]". Write tiny scripts there and run them; quote exact outputs. The machine is Windows with Git Bash and PowerShell available. Never touch the repository at D:/GIT REPO MAIN (for the git experiment, git init a throwaway repo inside the scratch dir).
Check each of these and anything else in the plan you suspect is technically wrong:
1. FastAPI's default status for request validation errors (expect 422) and that a custom RequestValidationError handler can return 400 for body, query and path-param errors (e.g. non-integer path id).
2. Precedence: for an endpoint with an auth dependency (HTTPBearer(auto_error=False) + a dependency that raises HTTPException 401 when no credentials) and a JSON body model: (a) missing token + invalid-but-well-formed body -> which status? (b) missing token + syntactically malformed JSON -> which status? (c) a second dependency require_admin raising 403 + invalid body -> which status?
3. HTTPBearer() with default auto_error=True and NO Authorization header: does the installed FastAPI return 401 or 403?
4. Pydantic v2: for a field typed StrictInt (or Annotated[int, Strict()]) with Field(ge=1): what happens for JSON inputs 2, 2.0, 2.5, "2", true, null, 0, -1? And for plain int (lax): which of those are coerced? Check in JSON mode via model_validate_json since FastAPI validates JSON bodies — note whether FastAPI uses python-mode or json-mode validation for bodies in the installed version (test it through a real FastAPI TestClient request too).
5. Pydantic model_config extra='forbid' -> unknown field error in FastAPI body (status with the custom handler).
6. SQLAlchemy on SQLite: (a) Numeric column -> does it emit the 'does not support Decimal objects natively' warning? (b) DateTime(timezone=True): is the returned value naive? (c) Is a ForeignKey with ondelete='RESTRICT' enforced without PRAGMA foreign_keys=ON? (d) Are CHECK constraints enforced? (e) Does a conditional UPDATE ... WHERE seats_available >= :n return a correct rowcount via session.execute(update(...)) in SQLAlchemy 2.0? (f) Does ilike on SQLite work for case-insensitive matching, and how does it escape %/_ (autoescape=True on contains())?
7. Git: create a throwaway repo, commit with a message file containing body + two empty lines + 'Co-authored-by: X <x@y>' using (a) git commit -F file (default cleanup) and (b) git commit --cleanup=verbatim -F file; show with git log -1 --format=%B piped through od -c or python repr how many blank lines survive. Also check (c) git commit -m with the same multi-line string. Also confirm git interpret-trailers --parse still recognises the trailer in case (b).
8. Whether FastAPI's current docs/tutorial recommend PyJWT and pwdlib (if you cannot browse, check the installed packages import fine and say could_not_verify for the docs part).
9. FastAPI support for a Pydantic model as a group of query parameters (Annotated[Model, Query()]) in the installed version, incl. extra='forbid' behaviour on unknown query params.
Return what you actually observed; verdict could_not_verify if something failed to run.`

phase('Critique')
const critiques = parallel([
  ...LENSES.map(l => () => agent(l.prompt, { label: `critique:${l.key}`, phase: 'Critique', schema: FINDINGS }).then(r => ({ lens: l.key, ...(r || { findings: [] }) }))),
  () => agent(factPrompt, { label: 'fact-check', phase: 'Fact-check', schema: FACT }).then(r => ({ lens: 'factcheck', ...(r || {}) })),
])
const results = await critiques
return results.filter(Boolean)
