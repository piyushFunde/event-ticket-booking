# Event Ticket Booking System

An event ticket booking system for the Incubyte Software Craftsperson Intern take-home assessment. The original assessment defines the required booking behavior. The revised HLD/LLD provides the initial architecture.

## Planned technology stack

| Area | Tools |
| --- | --- |
| Backend | Python 3.14.10, FastAPI, Pydantic |
| Persistence | PostgreSQL, SQLAlchemy, Alembic |
| Testing | Pytest |
| Frontend | React, Tailwind CSS |
| Development and CI | Docker, GitHub Actions |

## Engineering principles

- Start each booking behavior with a failing test that expresses an assessment requirement.
- Implement the smallest change that passes the test, then refactor with the tests green.
- Add architecture as concrete requirements emerge.
- Keep AI conversation histories and record how AI-assisted changes were verified.

## Backend setup on Windows

Use 64-bit CPython 3.14.10 and PowerShell. The Python launcher selects the interpreter explicitly when several versions are installed. Run these commands from the repository root:

```powershell
Set-Location backend
py -3.14 --version
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip --version
python -m pip install --only-binary=:all: -c constraints-win-py314.txt --group runtime --group dev
```

The verified environment uses pip 26.2.2. Activation puts this environment's Python first on the current shell's path. If activation is unavailable, use `.\.venv\Scripts\python.exe` in place of `python` for the commands in this section.

The two groups in `pyproject.toml` declare the direct dependencies this service needs. The `runtime` group supplies FastAPI, Uvicorn, database access, settings, and migration tools. The `dev` group adds tools for HTTP tests, coverage, and linting. Omit `--group dev` for a runtime-only installation. The constraints file pins the exact direct and transitive versions resolved for Windows x64 on Python 3.14.10. A constraint selects a version only when a group or one of its dependencies requests that package.

Verify the active interpreter, imports, tools, pytest coverage plugin, and dependency consistency from `backend/`:

```powershell
python -c "import sys, fastapi, httpx; print(sys.executable, sys.version); print(fastapi.__version__, httpx.__version__)"
python -m uvicorn --version
python -m pytest --version
python -m ruff --version
python -m pytest --help | Select-String -SimpleMatch '--cov-report='
python -m pip check
```

## Backend tests and code quality

From `backend/` with the virtual environment active, run:

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m ruff format .
```

Pytest discovers standard test files (`test_*.py` and `*_test.py`) under `tests/`. Put isolated behavior checks in `tests/unit/` and checks that exercise components together in `tests/integration/`. Pass either directory to pytest to run just that group. Importlib mode lets both directories use the same test filenames.

Ruff checks import and statement errors (`E4`, `E7`, `E9`), undefined names and unused imports or variables (`F`), and import ordering (`I`). Two additional rules catch mutable argument defaults (`B006`) and closures that capture a changing loop variable (`B023`). The formatter uses Ruff's defaults. The `--check` command reports formatting differences, and `ruff format .` applies them.

Once application code and tests exist, generate a terminal report with missing line numbers and an HTML report:

```powershell
python -m pytest --cov --cov-report=term-missing --cov-report=html
```

Open `backend/htmlcov/index.html` after running from `backend/`. Coverage measures backend source and omits tests, the virtual environment, and generated build and report directories. Coverage is opt-in and has no minimum threshold.

## Local PostgreSQL

Start Docker Desktop with its Linux engine. From the repository root, copy the environment template once if you are setting up a new checkout:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `POSTGRES_PASSWORD` in the ignored `.env` file to a unique local password before the first start. The example selects database `event_ticket_booking` and user `booking_dev`. PostgreSQL initializes these credentials when it creates the data directory.

```powershell
docker compose up -d --wait db
docker compose ps db
docker compose exec -T db psql -U booking_dev -d event_ticket_booking -Atc "SELECT 1"
```

The query should print `1`. If you change the example user or database name, use those values with `psql`. Host clients connect to `127.0.0.1:5433` with the password from `.env`. To use a different free host port, set `POSTGRES_PORT` before running Compose.

Compose runs PostgreSQL 17.12 with a `pg_isready` health check. The named volume `postgres_data` stores the cluster at `/var/lib/postgresql/data`. Use `docker compose stop db` to stop it or `docker compose down` to remove the container and keep the volume. Adding `-v` to `down` deletes the volume and its database contents.

### Development and test connections

Both environments use the same Compose definition. The test project has its own PostgreSQL cluster, role, password, and named volume. For a fresh checkout, prepare the ignored test configuration from the repository root:

```powershell
if (!(Test-Path .env.test)) { Copy-Item .env.test.example .env.test }
```

Set a separate `POSTGRES_PASSWORD` in `.env.test`. Keep the test database and role names ending in `_test`. Run Compose from the repository root:

```powershell
docker compose --env-file .env.test -p event-ticket-booking-test up -d --wait db
```

| Target | Root settings file | Default host port | Database | Role |
| --- | --- | --- | --- | --- |
| Development | `.env` | 5433 | `event_ticket_booking` | `booking_dev` |
| Test | `.env.test` | 5434 | `event_ticket_booking_test` | `booking_test` |

Pydantic Settings reads `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_PORT` from the selected file. `POSTGRES_HOST` defaults to `127.0.0.1`. Paths are resolved relative to the project; exported environment variables take precedence. Keep project-specific PostgreSQL variables in the two files when switching targets so shell overrides cannot mix their settings.

The application defaults to development. Pytest selects the test target before collecting modules. Test mode rejects development settings and requires the test database and role suffixes. The application builds a `postgresql+psycopg` URL from its individual fields so passwords with URL punctuation can be passed directly.

From `backend/` with the virtual environment active, verify development connectivity and run the infrastructure tests:

```powershell
@'
from contextlib import contextmanager
from sqlalchemy import text
from app.database import get_session

with contextmanager(get_session)() as session:
    print(session.scalar(text("SELECT 1")))
'@ | python -
python -m pytest -q tests/unit
python -m pytest -q tests/integration
```

### Migrations and transaction ownership

PostgreSQL stores the data. Psycopg is the database driver, comparable to the PostgreSQL JDBC driver. SQLAlchemy provides the engine, connection pool, and ORM session; the session fills a role similar to JPA's persistence context. Each request gets a separate synchronous session. The use case owns its transaction, for example with `with session.begin():`. Ending a request closes the session and rolls back outstanding work.

Alembic versions schema changes, much like Flyway. From `backend/`, inspect the selected database and compare it with `Base.metadata`:

```powershell
python -m alembic -x target=development current
python -m alembic -x target=test current
python -m alembic -x target=test check
```

Once a failing assessment-defined test calls for a schema change, register the model with `Base.metadata` by importing its module in `migrations/env.py`. Generate a candidate revision against an up-to-date development database, review its upgrade and downgrade operations, apply it to test, and run the relevant tests before applying it to development:

```powershell
python -m alembic -x target=development revision --autogenerate -m "describe the schema change"
python -m alembic -x target=test upgrade head
python -m pytest -q tests/integration
python -m alembic -x target=development upgrade head
```

From the repository root, use the backend interpreter and add `-c backend/alembic.ini` before `-x`. Connection credentials come from the selected settings file or environment.

## Current development status

### Digital tickets and entry

Run the Alembic upgrade for each local database before using tickets. Revision
`d17a20261213` issues one random ticket number per seat, including earlier
bookings. Repeating the backfill preserves the original numbers and statuses.

In **My bookings**, select **View Ticket** to see the passes for a confirmed
booking. The holder is the account email. **Print tickets** opens the browser
print dialog, where supported browsers also offer Save as PDF. Keep the numbers
private. A cancellation invalidates every pass, and using any pass closes
cancellation for that booking.

Administrators open **Verify tickets**, select the event, enter a number and
choose **Check ticket**. **Mark as used** rechecks eligibility under the same
booking lock used during cancellation. Admit the attendee only after seeing
**Entry recorded**. Staff can select events after their scheduled start.

Owners use `GET /api/bookings/{booking_id}/tickets`. Staff use
`GET /api/tickets/events`, then `POST /api/tickets/lookup` and
`POST /api/tickets/verify` with JSON fields `event_id` and `number`.

### Run Seatline locally

Use Node.js 22.17 and npm 10.9, Python 3.14.10 and Docker Desktop. Complete the backend dependency and root `.env` setup described above, including the JWT key below. From the repository root in PowerShell, run

```powershell
docker compose up -d --wait db
Set-Location backend
.\.venv\Scripts\python -m alembic -x target=development upgrade head
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal from the repository root, run

```powershell
Set-Location frontend
npm ci --legacy-peer-deps
npm run dev
```

Open the URL printed by Vite. Its development server forwards `/api` to `http://127.0.0.1:8000`. Set `$env:API_TARGET` before starting Vite to select another trusted backend. A built SPA needs same-origin routing for `/api` and an index fallback for client routes. Keep secrets exclusively on the server.

Create a regular account with **Create account**. Provision a separate administrator using the interactive command below, sign in and create a future event under **Admin**. Administrators can edit details, add seats and confirm deletion. Regular users can search upcoming events, review the total before booking and cancel eligible tickets under **My bookings**.

The SPA stores the bearer token in `sessionStorage` so refreshing the page preserves the active session until the 15-minute token expires or the user signs out. The login response header `X-Account-Role` controls navigation. PostgreSQL remains authoritative for permissions. Dates use the browser's local time, with UTC offsets sent to the API. The UI assumes INR because the API has no currency field.

From `frontend/`, run `npm test`, `npm run lint` and `npm run build`. The sprint verified six mocked component cases and 43 backend tests. Chrome exercised the live API against isolated PostgreSQL, including inventory conflicts, cancellation and expiry. The sign-in photograph is from [Unsplash](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3).

### Authentication and events

Send the login token as an `Authorization: Bearer <token>` header. Event routes verify the signature, expiration and current account in PostgreSQL. Missing or invalid credentials return 401. A signed-in user without the administrator role receives 403 on event writes.

Run `python -m alembic -x target=development upgrade head` from `backend/` to create the event table. An operator with database access can create an administrator by running `python -m app.provision_admin admin@example.com` in an interactive terminal. The command prompts for the password and rejects an existing email. Public registration always creates a regular user.

| Endpoint | Access | Success |
| --- | --- | --- |
| `POST /api/events` | Administrator | 201 with the created event |
| `GET /api/events` | Signed-in user | 200 with upcoming events |
| `GET /api/events/search` | Signed-in user | 200 with matching upcoming events |
| `PUT /api/events/{id}` | Administrator | 200 with the replacement event |
| `DELETE /api/events/{id}` | Administrator | 204 |

Event writes take `code`, `name`, `venue`, `category`, `scheduled_at`, `ticket_price` and `available_seats`. Codes are trimmed and unique, with case preserved. Use a timestamp with a UTC offset and a nonnegative decimal price with up to two fractional digits. Responses represent prices as decimal strings. Duplicate codes return 409, invalid input returns 422 and missing event IDs return 404.

Search combines case-insensitive substring matches for `name`, `venue` and `category` with inclusive `date_from`, `date_to`, `min_price` and `max_price` bounds. Date bounds use timestamps with a UTC offset. Results are ordered by scheduled time and then ID.

### Booking and inventory

Apply migration `5e0fadd966d0` with the upgrade command above. Use a bearer token for every request and replace the example IDs with UUIDs.

| Request | JSON body | Success |
| --- | --- | --- |
| `POST /api/events/{id}/book` | `{"tickets": 2}` | 201 with the confirmed booking |
| `GET /api/bookings/me` | None | 200 with the caller's booking history |
| `POST /api/bookings/{id}/cancel` | None | 200 with the cancelled booking |
| `POST /api/events/{id}/add-seats` | `{"seats": 50}` | 200 with the updated event, administrators only |

Quantities must be positive JSON integers. Each booking snapshots the event code, name, venue, scheduled time and decimal unit and total prices. The current event start time governs booking and cancellation. Only the owner can cancel. A missing or unowned booking returns 404. Insufficient seats, a started event, repeated cancellation and capacity overflow return 409.

PostgreSQL locks the event row with `SELECT FOR UPDATE` before changing inventory. Cancellation then locks the booking and checks its status. One transaction records cancellation and restores its seats exactly once. Seat additions reserve integer capacity for outstanding cancellations.

The original assessment and revised HLD/LLD were unavailable. Project decisions include the field names, search semantics and a 409 deletion conflict for any booking history, including cancelled tickets. Events without bookings can be deleted. Once a booking exists, PUT rejects changes to available seats so stale edits cannot overwrite inventory.

Phase 2.1 implements the login endpoint identified in the phase brief. Send JSON with `email` and `password` to `POST /api/auth/login`. Success returns HTTP 200 with `access_token` and `token_type` set to `bearer`. An unknown email and an incorrect password both return HTTP 401 with the same generic error and a `WWW-Authenticate: Bearer` header.

For local setup, generate two independent 32-byte random keys with a secure generator and encode each as 64 hexadecimal digits. Store the development key as `JWT_SIGNING_SECRET` in the ignored root `.env` and the test key as `TEST_JWT_SIGNING_SECRET` in `.env.test`. Both tracked templates leave the values blank. Keep these keys private.

The project uses HS256 and limits access tokens to 15 minutes. The signed claims contain the account UUID (`sub`), UTC issuance time (`iat`) and expiration (`exp`). Future protected endpoints will look up the current role in PostgreSQL. These contract and token choices follow the phase brief. The original assessment and revised HLD/LLD remain unavailable for independent verification.

The registration integration suite covers email normalization, missing and invalid fields, password length boundaries, validation-error privacy, and committed Argon2id hashes. Two simultaneous requests for the same normalized email must produce one HTTP 201, one HTTP 409, and one committed account. The concurrency test synchronizes independent PostgreSQL connections immediately before insert.

The project returns HTTP 409 Conflict when a registration repeats a normalized email. The original account keeps its ID, role, and password. This is a project design decision pending verification against the assessment.

Phase 1.1 implements `POST /api/auth/register`. Send a JSON object with `email` and `password`. A successful registration returns HTTP 201 with a UUID `id`, the lowercase email and the role `user`. The database enforces email uniqueness. Extra fields are rejected. The local password policy accepts 15–128 characters with no composition rules. This policy is an implementation choice pending verification against the original assessment and revised HLD/LLD, which were unavailable.

Before running registration tests on a new database, run `python -m alembic -x target=test upgrade head` from `backend/`. Registration uses Argon2id with a library-generated salt. Password verification checks a candidate against the stored hash; there is no decryption key.

## Production configuration

Build from `frontend/` with `npm ci` and `npm run build`. Set `VITE_API_ORIGIN` to the public HTTPS backend origin without a path or trailing slash. This public value is compiled into the bundle. Keep secrets out of Vite. Serve `dist/` with the included Vercel rewrite.

Run the backend from `backend/` with Python 3.14.10. Set `BOOKING_DB_TARGET=production`, `FRONTEND_ORIGIN` (one HTTPS origin), a random 32-byte `JWT_SIGNING_SECRET` encoded as 64 hex digits, and separate `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` variables. Use Render's internal database hostname in the same region. Production requires TLS and ignores local dotenv files.

1. Install with `python -m pip install --only-binary=:all: -c constraints-win-py314.txt --group runtime` using pip 25.1 or newer.
2. Confirm a recovery point and run `python -m alembic -x target=production upgrade head` once before releasing the new service version.
3. Start with `python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"`. Check `/health` and verify a real login from the configured frontend.

## My AI Usage

Codex also assisted with local demo event seeding, administrator troubleshooting and the conversation archive audit. The local helper scripts are outside the committed application. The dated JSONL files in `prompts/` continue the frontend archive through the deployment audit. Their numeric filename prefixes identify the first native message ordinal. The final-sprint brief records a request, not evidence that every submission step ran.

The original ChatGPT planning and review exports are missing. Commit `864a846` credits Codex, but no matching conversation was located for that work. Local paths were redacted in the current archive files. Earlier Git revisions retain their original contents.

Codex audited deployment configuration, added production settings, CORS, a database readiness probe and Vercel routing, and ran local tests and build checks. No hosted deployment was performed.

Codex traced a local ticket lookup failure to an outdated API process, reran the existing ticket backfill, and tested the View Ticket link and icon.

Codex added per-seat ticket issuance, backfill, printable passes and staff
verification. It tested competing admissions with PostgreSQL and checked the
responsive screens in Chrome using mocked API responses.

Codex implemented the React interface, Vite proxy, role response header and mocked component tests. Codex ran the backend regression suite, exercised the SPA with Chrome at three viewport widths and documented the local workflow.

ChatGPT assisted with the initial architecture review and development planning. I used Codex to check the GitHub repository, clone it into the project folder, inspect Git history, and check Docker Engine availability. Codex also drafted the repository layout, ignore rules, README, and project instructions. It checked sample paths with `git check-ignore` to verify that local artifacts are ignored and that conversation histories and test reports can be tracked.

GitHub linked the shared noreply address used during the earlier repository setup to an unrelated person's account. Future Codex-assisted commits use `Co-authored-by: Codex <noreply@openai.com>` under the project's [Git attribution rules](AGENTS.md#git-attribution).

For Phase 0.2, ChatGPT assisted with the development plan. Codex created the virtual environment, resolved and installed the dependencies, checked all 26 installed dependency versions against the pins, verified the tools and coverage plugin, and documented the setup.

ChatGPT reviewed the Phase 0.2 execution report. For Phase 0.3, Codex configured pytest, Ruff, and coverage and documented how to run each tool.

For Phase 0.4, Codex configured PostgreSQL with Docker Compose and verified an authenticated host connection on Windows. A stored verification marker survived a container restart. Codex removed the marker afterward.

For Phase 0.5, Codex resolved the database dependencies, configured synchronous sessions and Alembic, and prepared an isolated PostgreSQL test cluster. It checked both cluster identities, ran real database connectivity and rollback checks, and documented the setup.

For registration preparation, Codex added the FastAPI entry point used by TestClient.

Codex wrote and ran the first registration acceptance test. The request returned HTTP 404 at the assertion expecting 201. The five infrastructure tests passed on the isolated test configuration.

For GREEN, Codex reproduced that failure, implemented registration and the users migration, and verified the unchanged test, committed row, password hash, and test cleanup against isolated PostgreSQL.

For Phase 1.2, Codex added a duplicate-registration acceptance test. It passed on its first run against the existing implementation.

For Phase 1.3, Codex added and ran a regression test verifying that a public registration request with `"role": "admin"` returns HTTP 422 and leaves no account for that email in PostgreSQL.

For Phase 1.4, Codex added the validation, persistence, and concurrency tests. All ten new cases passed on first execution against the existing registration implementation.

For Phase 2.1, Codex wrote and ran the first login acceptance test. Registration succeeded on isolated PostgreSQL, then login returned HTTP 404 at the assertion expecting 200. The original 18 tests passed separately.

For the login GREEN commit, Codex implemented password verification, JWT signing and separate environment keys. Codex ran the unchanged acceptance test and all 19 tests, verified the signature, claims and invalid-credential responses against isolated PostgreSQL, and checked Ruff, dependencies and Alembic schema drift.

For the deadline sprint, Codex added login regression coverage, reconciled the parallel login merges and implemented the tested bearer authorization, offline administrator provisioning and PostgreSQL event operations. Codex wrote and ran the acceptance cases, verified the test migration and documented the event contract decisions.

Codex wrote and executed the booking and cancellation acceptance tests, implemented the API and migration, and verified inventory races with independent PostgreSQL connections. The booking sprint suite passed 42 tests, including three concurrency cases for inventory. The existing Starlette TestClient deprecation warning remains.
