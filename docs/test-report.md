# Seatline test report

13 December 2026 · Windows · Branch `codex/deployment-readiness`

The working tree was based on `6bf0a21`. It included local navigation and style edits. The frontend checks were repeated after narrowing the Vite development proxy. See [the setup guide](../README.md) for commands.

## Automated checks

| Check | Observed result |
| --- | --- |
| Docker Compose | Development and test PostgreSQL containers healthy on separate ports |
| pip check | No broken requirements |
| Alembic test database | `d17a20261213 (head)`. No new upgrade operations detected |
| Pytest | 50 passed, 1 warning in 11.92 seconds |
| Ruff lint | All checks passed |
| Ruff format check | 4 files would be reformatted, 32 already formatted |
| Vitest | 12 passed across 4 files |
| ESLint | Passed |
| Vite production build | Passed with a placeholder HTTPS API origin |

The Starlette warning concerns the deprecated HTTP client used by TestClient. The formatting check reported differences in `app/login.py` and the event access, login and navigation integration tests. No formatting changes were applied.

Backend tests used isolated PostgreSQL. They cover account validation, authentication, event permissions, price snapshots, inventory races, cancellations, ticket ownership, migration backfill and competing admissions. Frontend component tests use simulated responses.

## Browser evidence

These were scripted Chrome checks, separate from the 62 test cases. No manual browser run is claimed.

1. Before the proxy change, the development server returned 404 for `/apiUrl.js`. Chrome timed out waiting for View Ticket.
2. After the change, the module returned 200, the landing page loaded and an unauthenticated request to `/api/bookings/me` returned 401 through the proxy.
3. With simulated booking and staff responses, Chrome opened two passes and completed the check-in flow at 390, 768 and 1440 pixels. The desktop print check produced PDF output.

[My bookings screenshot](my-bookings.png) · [Digital tickets screenshot](digital-tickets.png)

The local helper's database identity check passed. This review did not create administrators, seed events, run a hosted deployment or test a live admission.
