export const meta = {
  name: 'review-slice-3',
  description: 'Read-only multi-lens review of Slice 3 (seed command + admin guard) with adversarial verification',
  phases: [
    { title: 'Review', detail: '3 read-only reviewers, one lens each' },
    { title: 'Triage', detail: 'merge duplicates, drop known/deferred items' },
    { title: 'Verify', detail: '2 skeptics per finding: refute by reading, refute by running' },
  ],
}

const REPO = 'D:/GIT REPO MAIN/event-ticket-booking'
const PY = 'D:/GIT REPO MAIN/event-ticket-booking/backend/.venv/Scripts/python.exe'
const SCRATCH = 'C:/Users/Administrator/AppData/Local/Temp/claude/s/339722774832/scratchpad/review'

const CONTEXT = `
You are reviewing "Slice 3" of a TDD kata: an Event Ticket Booking API (FastAPI 0.167, SQLAlchemy 2.1, Pydantic 2.14,
pydantic-settings 2.16, PyJWT, pwdlib Argon2, pytest; Python 3.12 on Windows, Git Bash available).
Repo: ${REPO}. Backend code in backend/app, tests in backend/tests. The plan with acceptance criteria is ${REPO}/PLAN.md
(read §3.0 conventions, §3.1 AUTH, §3.2 ROLE, §5.1 architecture, §5.5 error conventions, §8 assumptions).
Slice 3 is the git range 111e684..HEAD on main (run: git -C "${REPO}" log --oneline 111e684..HEAD ; git -C "${REPO}" diff 111e684..HEAD).
Slice 3 scope: ROLE-03 seed command \`python -m app.cli create-admin\` (reads ADMIN_EMAIL, ADMIN_PASSWORD, optional ADMIN_NAME;
creates the admin if absent; no-op exit 0 if already admin; refuses exit 1 and changes nothing if the email belongs to a normal
user; normalises the email like registration; validates with registration rules, exit 2 naming the variable),
ROLE-02 (admin endpoint without token -> 401 NOT_AUTHENTICATED + WWW-Authenticate: Bearer), ROLE-01 (normal user -> 403
ADMIN_REQUIRED) on POST /api/events, the require_admin unit test, and two refactors (AdminService extracted from the CLI;
password hasher injected, cheap Argon2 in tests).

KNOWN AND INTENTIONAL - do NOT report these as findings:
- POST /api/events is a placeholder answering 501 NOT_IMPLEMENTED for admins until Slice 4 (EVT-01); it has no body model yet.
- ROLE-01 "nothing changes" is not asserted yet because no events exist; Slice 4 adds it.
- Deferred hardening ([H]) items: AUTH-08 (login timing for unknown emails), AUTH-10 (alg none, missing sub/exp, non-numeric sub,
  token without exp accepted, deleted user -> 500, Basic scheme), AUTH-11, ERR-02 (generic 500 envelope), the §3.0 precedence
  tests, concurrent-registration race on email (IntegrityError -> 500).
- ERR-01's 404/405 framework envelope lands in Slice 4.
- The users.role CHECK constraint and users.created_at are not built yet.
Everything else is in scope, including problems in pre-existing code that Slice 3 relies on or makes worse.

STRICT RULES: You are READ-ONLY on the repository. Never edit, create or delete files inside ${REPO}. Never run git commands
that change state (checkout, switch, stash, reset, commit, worktree, clean, restore). You MAY run read-only git commands,
read files, and run Python experiments: put any script or temp file under ${SCRATCH}/<your-own-subfolder> and run it with
${PY} (set PYTHONPATH to "${REPO}/backend" and use a temporary SQLite file under your scratch folder; never point anything
at a database inside the repo). You may run the existing test suite read-only: cd "${REPO}/backend" && "${PY}" -m pytest -q -p no:cacheprovider.
Report only concrete, checkable defects (wrong behaviour, a security hole, a rule from PLAN.md not met, a test that a wrong
implementation would still pass, a misleading message/doc/commit claim). No style nits, no "consider adding". Each finding needs
a concrete failure scenario (inputs/state -> wrong outcome) and evidence (file:line quotes or experiment output).`

const LENSES = [
  {
    key: 'seed-command',
    prompt: `LENS: the seed command and its configuration, as an attacker and as an operator deploying it.
Focus files: backend/app/cli.py, backend/app/services/admin_service.py, backend/app/services/errors.py, backend/app/core/config.py,
backend/app/core/security.py, backend/.env.example, backend/tests/cli/test_create_admin.py, PLAN.md §3.2 ROLE-03, §8 item 8, §6.4 DEP row.
Probe for example: ways to end up with an admin someone else controls or a second admin account; email normalisation gaps
(unicode, whitespace kinds, what EmailStr/email-validator returns vs what registration stores, IDN domains); exit codes that let a
deploy chain continue after a failure or stop it wrongly; secrets (ADMIN_PASSWORD) leaking into output; behaviour when
DATABASE_URL points at a database without tables or is unreachable (traceback? exit code?); the .env path being relative to the
current directory; argparse behaviour (no subcommand, unknown subcommand, -h) and its exit codes; concurrent runs; whether the
"already an admin" path ignores a changed ADMIN_NAME/ADMIN_PASSWORD and whether that is reported clearly. Run experiments.`,
  },
  {
    key: 'guard-and-http',
    prompt: `LENS: the authentication/authorisation guard and HTTP semantics.
Focus files: backend/app/api/deps.py, backend/app/api/errors.py, backend/app/api/routes/events.py, backend/app/api/routes/auth.py,
backend/app/main.py, backend/app/services/errors.py, backend/tests/api/test_admin_guard.py, backend/tests/unit/test_require_admin.py,
PLAN.md §3.0 (precedence 401 -> 403(role) -> 400 -> 404 -> 403(ownership) -> 409), §3.2, §5.1 "Where checks run", §5.5.
Probe for example: can a normal user reach the admin handler by any route variant (trailing slash /api/events/, HEAD/OPTIONS,
method override, case), does the role come from the database on every request (not from the token), what a token whose user was
promoted/demoted after issue gets, whether WWW-Authenticate appears exactly on 401s and never on 403, whether the 403 envelope
matches §5.5, whether the error-status table resolves subclasses correctly (MRO) for every DomainError subclass now defined,
including EmailBelongsToUserError, and whether any DomainError subclass lacks a mapping (TypeError -> 500). Use TestClient
experiments with create_app(Settings(database_url=..., jwt_secret='x'*40)) and Base.metadata.create_all(app.state.engine).`,
  },
  {
    key: 'tests-and-plan',
    prompt: `LENS: test strength, isolation, plan traceability, and refactor safety.
Focus: every test file changed in 111e684..HEAD (backend/tests/**), backend/tests/conftest.py, backend/tests/support.py,
backend/pyproject.toml, and the two refactor commits (find them with git log --oneline 111e684..HEAD | grep refactor; inspect with git show).
Probe for example: would a plausible WRONG implementation still pass each test (e.g. a CLI that promotes then demotes, that
resets the password on re-run, that stores the email un-normalised but compares normalised, a require_admin that checks the token
claim instead of the DB role); environment leakage between tests (monkeypatch vs os.environ, a developer .env file, ADMIN_NAME in
the subprocess test); whether the subprocess test can pass while the real deploy command would fail (cwd, .env, PYTHONPATH);
coverage exclusions hiding real code; whether the hasher-injection refactor really preserves production behaviour (production
create_app()/cli main() still use pwdlib recommended Argon2id; nothing in app code can end up using FAST_PASSWORD_HASHER);
whether every ROLE-01/02/03 bullet in PLAN.md has a test with its ID in the docstring; whether commit messages in the range make
claims the code contradicts.`,
  },
]

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          title: { type: 'string' },
          file: { type: 'string' },
          line: { type: 'integer' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          claim: { type: 'string' },
          failure_scenario: { type: 'string' },
          evidence: { type: 'string' },
          suggested_fix: { type: 'string' },
        },
        required: ['title', 'file', 'severity', 'claim', 'failure_scenario', 'evidence'],
      },
    },
  },
  required: ['findings'],
}

const TRIAGE_SCHEMA = {
  type: 'object',
  properties: {
    unique: FINDINGS_SCHEMA.properties.findings,
    dropped: {
      type: 'array',
      items: {
        type: 'object',
        properties: { title: { type: 'string' }, reason: { type: 'string' } },
        required: ['title', 'reason'],
      },
    },
  },
  required: ['unique', 'dropped'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    refuted: { type: 'boolean' },
    reproduced: { type: 'boolean' },
    reasoning: { type: 'string' },
    corrected_claim: { type: 'string' },
  },
  required: ['refuted', 'reproduced', 'reasoning'],
}

phase('Review')
const reviews = await parallel(LENSES.map(l => () =>
  agent(`${CONTEXT}\n\n${l.prompt}\n\nUse the scratch subfolder ${SCRATCH}/${l.key}. Return every defect you can substantiate.`,
    { label: `review:${l.key}`, phase: 'Review', schema: FINDINGS_SCHEMA })))
const all = reviews.filter(Boolean).flatMap((r, i) => r.findings.map(f => ({ ...f, lens: LENSES[i].key })))
log(`${all.length} raw findings from ${reviews.filter(Boolean).length} reviewers`)
if (all.length === 0) return { confirmed: [], rejected: [], dropped: [] }

phase('Triage')
const triage = await agent(`${CONTEXT}\n\nBelow are raw findings from three independent reviewers (JSON). Merge duplicates
(same underlying defect, even if described differently or anchored to different lines) keeping the clearest wording and the
strongest evidence. Drop anything that is on the KNOWN AND INTENTIONAL list, is a style nit, or has no concrete failure scenario;
list each dropped item with the reason. Do not invent new findings. Do not verify; just triage.\n\n${JSON.stringify(all, null, 1)}`,
  { label: 'triage', phase: 'Triage', schema: TRIAGE_SCHEMA })
const unique = (triage && triage.unique) || all
log(`${unique.length} unique findings after triage; ${(triage && triage.dropped || []).length} dropped`)

phase('Verify')
const verified = await parallel(unique.map((f, i) => () =>
  parallel([
    () => agent(`${CONTEXT}\n\nYou are a SKEPTIC. Try to REFUTE this finding by reading the code, PLAN.md and the library
behaviour carefully. Default to refuted=true if the claim is wrong, overstated, out of scope (KNOWN AND INTENTIONAL list), or the
failure scenario cannot actually happen. Set reproduced=false (you are not running code). If the finding is real but partly wrong,
set refuted=false and give corrected_claim.\n\nFINDING:\n${JSON.stringify(f, null, 1)}`,
      { label: `refute-read:${i}`, phase: 'Verify', schema: VERDICT_SCHEMA }),
    () => agent(`${CONTEXT}\n\nYou are a SKEPTIC who only trusts experiments. Try to REPRODUCE this finding by running code in
your scratch folder ${SCRATCH}/verify-${i} (never inside the repo). reproduced=true only if you observed the failure scenario
yourself; include the command and output in reasoning. If the scenario does not happen, set refuted=true. If it cannot be
exercised by running code (e.g. a wording/claim issue), check it directly and say so.\n\nFINDING:\n${JSON.stringify(f, null, 1)}`,
      { label: `refute-run:${i}`, phase: 'Verify', schema: VERDICT_SCHEMA }),
  ]).then(vs => {
    const votes = vs.filter(Boolean)
    const reproduced = votes.some(v => v.reproduced)
    const refutedCount = votes.filter(v => v.refuted).length
    return { ...f, votes, survives: reproduced || refutedCount === 0 }
  })))

const results = verified.filter(Boolean)
return {
  confirmed: results.filter(r => r.survives),
  rejected: results.filter(r => !r.survives),
  dropped: (triage && triage.dropped) || [],
}
