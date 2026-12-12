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

The two groups in `pyproject.toml` declare the direct dependencies this service needs. The `runtime` group supplies FastAPI and its ASGI server, Uvicorn. The `dev` group adds tools for HTTP tests, coverage, and linting. Omit `--group dev` for a runtime-only installation. The constraints file pins the exact direct and transitive versions resolved for Windows x64 on Python 3.14.10. A constraint selects a version only when a group or one of its dependencies requests that package.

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

## Current development status

The dependency pins were verified on Windows x64 with Python 3.14.10. Test discovery, linting, formatting, and coverage are configured. Phase 0.4 adds the local PostgreSQL service. The original assessment and revised HLD/LLD are still needed to select the first application behavior for TDD.

## My AI Usage

ChatGPT assisted with the initial architecture review and development planning. I used Codex to check the GitHub repository, clone it into the project folder, inspect Git history, and check Docker Engine availability. Codex also drafted the repository layout, ignore rules, README, and project instructions. It checked sample paths with `git check-ignore` to verify that local artifacts are ignored and that conversation histories and test reports can be tracked.

GitHub linked the shared noreply address used during the earlier repository setup to an unrelated person's account. Future Codex-assisted commits use `Co-authored-by: Codex <noreply@openai.com>` under the project's [Git attribution rules](AGENTS.md#git-attribution).

For Phase 0.2, ChatGPT assisted with the development plan. Codex created the virtual environment, resolved and installed the dependencies, checked all 26 installed dependency versions against the pins, verified the tools and coverage plugin, and documented the setup.

ChatGPT reviewed the Phase 0.2 execution report. For Phase 0.3, Codex configured pytest, Ruff, and coverage and documented how to run each tool.

For Phase 0.4, Codex configured PostgreSQL with Docker Compose and verified an authenticated host connection on Windows. A stored verification marker survived a container restart. Codex removed the marker afterward.
