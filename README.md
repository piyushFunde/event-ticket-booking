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

## Current development status

Phase 0.1 establishes the repository layout. Application development and dependency installation are pending. The original assessment and revised HLD/LLD were unavailable in the workspace during setup.

## My AI Usage

I used Codex to check the GitHub repository, clone it into the project folder, inspect Git history, and check Docker Engine availability. Codex also drafted the repository layout, ignore rules, README, and project instructions. It checked sample paths with `git check-ignore` to verify that local artifacts are ignored and that conversation histories and test reports can be tracked.

GitHub linked the shared noreply address used during the earlier repository setup to an unrelated person's account. This repository uses `Co-authored-by: Codex <codex@ai.invalid>` to credit Codex for its contributions without reusing that person's address.
