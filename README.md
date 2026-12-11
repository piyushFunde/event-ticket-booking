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

## Current development status

Phase 0.2 establishes the backend development environment. The dependency checks succeeded on Windows x64 with Python 3.14.10. Application behavior and its tests are pending. The original assessment and revised HLD/LLD were unavailable in the workspace during setup.

## My AI Usage

I used Codex to check the GitHub repository, clone it into the project folder, inspect Git history, and check Docker Engine availability. Codex also drafted the repository layout, ignore rules, README, and project instructions. It checked sample paths with `git check-ignore` to verify that local artifacts are ignored and that conversation histories and test reports can be tracked.

GitHub linked the shared noreply address used during the earlier repository setup to an unrelated person's account. Future Codex-assisted commits use `Co-authored-by: Codex <noreply@openai.com>` under the project's [Git attribution rules](AGENTS.md#git-attribution).

For Phase 0.2, ChatGPT assisted with the development plan. Codex created the virtual environment, resolved and installed the dependencies, checked all 26 installed dependency versions against the pins, verified the tools and coverage plugin, and documented the setup.
