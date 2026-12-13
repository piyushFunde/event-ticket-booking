# Seatline — Application test report

**68 passed · 0 failed · 0 skipped** on 13 December 2026. A subsequent local CI rehearsal passed all 68 cases and the Ruff formatting check after formatting four files.

Windows, Python 3.14.10, PostgreSQL 17 and Vitest 4.1.12. This run used the working tree based on main commit `b3a5840` plus the test changes described below. No production database was used.

| Suite | Passed | Duration | Scope |
| --- | ---: | ---: | --- |
| Pytest | 56 | 15.60 s | Backend unit tests and FastAPI integration tests with isolated PostgreSQL |
| Vitest | 12 | 7.77 s | Four frontend test files, simulated browser and API responses |

The original 50 backend cases passed. Six new regression cases passed on their first run, then passed with the full suite. B06 and B07 cover staff event access and preview privacy. B45–B48 check each required password character type. F11 now checks both seat labels using numbered ticket fixtures.

## Coverage and checks

- Backend statement coverage was **93%** (499 of 538 statements in `app`). This is neither branch coverage nor a frontend coverage figure. The least covered module was the interactive admin command at 35%.
- All 11 core API operations are exercised across registration, login, events, booking, cancellation and seat management. Ticket checks include ownership, backfill, entry and concurrent verification.
- The isolated database used port 5434. Alembic reported `d17a20261213 (head)` with no pending schema changes. Dependency consistency, Ruff lint, ESLint and Vite production build passed. The build used a placeholder HTTPS API origin.
- Pytest emitted one Starlette TestClient deprecation warning. Ruff formatting reported differences in login and three integration test files for login, event access and navigation. No production code was changed.

## Executed cases

Each row corresponds to one recorded Pytest or Vitest result. The scenario describes the action. Pass means the listed assertions held. Select the test file to inspect the setup and exact checks. Individual times exclude parts of suite startup.


### [backend/tests/integration/test_bookings.py](../backend/tests/integration/test_bookings.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B01 | Buy two seats at 10.25 and change the price to 17.50 | The owner still sees 20.50. Other buyers see no booking. Deletion is blocked. | Pass | 397.0 |
| B02 | Try invalid quantities, excess seats and a started event | Reject each request. Two seats remain and history is empty. | Pass | 291.0 |
| B03 | Cancel as a stranger and then twice as the owner | 404 for the stranger. Owner gets 200 then 409. Restore two seats once. | Pass | 288.0 |
| B04 | Cancel after the start | 409. The remaining seat count stays at one. | Pass | 146.0 |
| B05 | Add seats with different roles and quantities | Reject invalid, unauthorized and overflowing changes. Adding 50 to two gives 52. | Pass | 350.0 |
| B06 | List events for admission five minutes after start | 401 without a token, 403 for a buyer, 200 for staff with ID, code and name. | Pass | 109.0 |
| B07 | Preview a ticket without admitting the holder | Owner response forbids caching. Only staff can preview. The pass stays confirmed. | Pass | 195.0 |
| B08 | Buy two seats and attempt admission | Unique numbers. Reject unauthorized access, wrong event and unknown ticket. Accept one use and block reuse and cancellation. | Pass | 386.0 |
| B09 | Cancel two tickets and attempt entry | Both admissions return 409. Cancelled ticket numbers are hidden. | Pass | 223.0 |
| B10 | Race for the last seat | 201 and 409. One booking and zero seats left. | Pass | 160.0 |
| B11 | Cancel the same booking concurrently | 200 and 409. Restore one seat exactly once. | Pass | 201.0 |
| B12 | Add seats during a purchase | 200 and 201. Five seats remain and one booking is confirmed. | Pass | 157.0 |
| B13 | Verify one ticket concurrently | 200 and 409. Only one admission succeeds. | Pass | 240.0 |

### [backend/tests/integration/test_concurrent_registration.py](../backend/tests/integration/test_concurrent_registration.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B14 | Register the same email concurrently | 201 and 409. Exactly one account is committed. | Pass | 225.0 |

### [backend/tests/integration/test_database_session.py](../backend/tests/integration/test_database_session.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B15 | Open two request sessions | Use separate PostgreSQL connections. | Pass | 23.0 |
| B16 | Close a session with unfinished work | Roll back the uncommitted changes. | Pass | 22.0 |

### [backend/tests/integration/test_deployment.py](../backend/tests/integration/test_deployment.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B17 | Probe /health with the test schema | 200 OK. | Pass | 49.0 |
| B18 | Try configured and untrusted browser origins | Allow the configured preflight and expose the role header. Reject the other origin. | Pass | 74.0 |
| B19 | Load simulated production settings | Require TLS and reject a missing database host. | Pass | 6.0 |

### [backend/tests/integration/test_duplicate_registration.py](../backend/tests/integration/test_duplicate_registration.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B20 | Register an existing email again | 409. Preserve the original account, role and password. | Pass | 389.0 |

### [backend/tests/integration/test_event_access.py](../backend/tests/integration/test_event_access.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B21 | Omit the bearer token | 401 with a Bearer challenge. | Pass | 281.0 |
| B22 | Send malformed credentials | 401 with a Bearer challenge. | Pass | 268.0 |
| B23 | Send an expired token | 401 with a Bearer challenge. | Pass | 278.0 |
| B24 | Tamper with a token | 401 with a Bearer challenge. | Pass | 283.0 |
| B25 | Use a deleted account's token | 401 with a Bearer challenge. | Pass | 320.0 |
| B26 | List events with a valid account | 200 with a list. | Pass | 313.0 |
| B27 | Create an event without admin rights | 401 signed out and 403 as a buyer. | Pass | 337.0 |
| B28 | Edit an event without admin rights | 401 signed out and 403 as a buyer. | Pass | 372.0 |
| B29 | Delete an event without admin rights | 401 signed out and 403 as a buyer. | Pass | 316.0 |
| B30 | Create, edit and delete an event as admin | 201 on create, 409 on duplicate, 422 on invalid edit, 200 on valid edit, 204 then 404 on deletion. | Pass | 583.0 |
| B31 | Combine event filters with a past fixture | Return only the matching upcoming event. Reject an invalid range. | Pass | 745.0 |
| B32 | Provision an admin through the offline service | The new administrator can log in and has the admin role. | Pass | 523.0 |

### [backend/tests/integration/test_login.py](../backend/tests/integration/test_login.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B33 | Log in after registration | 200 with a bearer token and no password fields. | Pass | 412.0 |
| B34 | Use a wrong password | 401 with generic denial. | Pass | 332.0 |
| B35 | Use an unknown email | Same generic 401 denial. | Pass | 187.0 |
| B36 | Verify JWT signature and claims | Valid signature, account subject and 15-minute lifetime. | Pass | 330.0 |

### [backend/tests/integration/test_navigation.py](../backend/tests/integration/test_navigation.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B37 | Log in before and after a role change | The response header reflects the current role. | Pass | 487.0 |

### [backend/tests/integration/test_password_persistence.py](../backend/tests/integration/test_password_persistence.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B38 | Read the committed password hash | Argon2id verifies the original password. | Pass | 306.0 |

### [backend/tests/integration/test_registration.py](../backend/tests/integration/test_registration.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B39 | Register a visitor | 201 with a normal user role. | Pass | 187.0 |
| B40 | Request admin privileges at registration | 422 with no account created. | Pass | 58.0 |

### [backend/tests/integration/test_registration_validation.py](../backend/tests/integration/test_registration_validation.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B41 | Submit an email with spaces and uppercase letters | Store and return trimmed lowercase email. | Pass | 272.0 |
| B42 | Submit malformed email | 422. No new account or password disclosure. | Pass | 74.0 |
| B43 | Omit email | 422. No new account or password disclosure. | Pass | 54.0 |
| B44 | Omit password | 422. No new account. | Pass | 69.0 |
| B45 | Omit uppercase letters | 422. No account or password disclosure. | Pass | 63.0 |
| B46 | Omit lowercase letters | 422. No account or password disclosure. | Pass | 55.0 |
| B47 | Omit digits | 422. No account or password disclosure. | Pass | 64.0 |
| B48 | Omit special characters | 422. No account or password disclosure. | Pass | 61.0 |
| B49 | Use seven characters | 422. No account. | Pass | 51.0 |
| B50 | Use eight compliant characters | 201. Account stored. | Pass | 198.0 |
| B51 | Use 128 compliant characters | 201. Account stored. | Pass | 182.0 |
| B52 | Use 129 characters | 422. No account. | Pass | 46.0 |

### [backend/tests/integration/test_ticket_migration.py](../backend/tests/integration/test_ticket_migration.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B53 | Migrate legacy bookings and repeat backfill | One cancelled and two confirmed passes without duplication. | Pass | 72.0 |

### [backend/tests/unit/test_database_settings.py](../backend/tests/unit/test_database_settings.py)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| B54 | Select development settings in Pytest | Reject the target. | Pass | 2.0 |
| B55 | Give the test target a development database name | Reject the configuration. | Pass | 5.0 |
| B56 | Use password punctuation in a database URL | Preserve the password for the driver and mask display strings. | Pass | 5.0 |

### [frontend/App.test.jsx](../frontend/App.test.jsx)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| F01 | Try rejected login credentials | Display Invalid credentials. | Pass | 423.4 |
| F02 | Submit the registration form | Request /api/auth/register. This assertion checks submission only. | Pass | 155.6 |
| F03 | Search Jazz at Hall and buy seats | Send both filters, disable unavailable quantities and show confirmation. | Pass | 620.7 |
| F04 | Return 409 during checkout | Display the inventory conflict. | Pass | 298.9 |
| F05 | Confirm a cancellation in My bookings | Display the cancellation message. | Pass | 316.6 |
| F06 | Use Manage events to add four seats | Send the addition to the event API. | Pass | 360.1 |
| F07 | Refresh a session and sign out | Restore on refresh and clear storage on sign-out. | Pass | 178.0 |
| F08 | Choose account links on the landing page | Show the corresponding forms. | Pass | 154.5 |

### [frontend/deployment.test.js](../frontend/deployment.test.js)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| F09 | Build a URL with an HTTPS origin | Use the configured origin followed by /api/events. | Pass | 41.6 |

### [frontend/dialog.test.jsx](../frontend/dialog.test.jsx)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| F10 | Inspect dialog styles after the CSS reset | Fixed position, zero inset, auto margins and vertical scrolling. | Pass | 316.5 |

### [frontend/tickets.test.jsx](../frontend/tickets.test.jsx)

| ID | Scenario | Expected result | Actual | ms |
| --- | --- | --- | --- | ---: |
| F11 | Open a two-seat ticket link | Show both numbers and both numbered labels. Hide staff navigation. | Pass | 491.7 |
| F12 | Preview and admit as staff | Show Entry recorded and remove the admission action. | Pass | 210.3 |

## Earlier browser evidence

Earlier scripted Chrome checks used widths of 390, 768 and 1440 pixels. The landing page loaded and the proxy returned 200 for the JavaScript module and 401 for unauthenticated booking history. Simulated booking and staff data were used to open two passes and complete admission. Desktop PDF output was also checked. These earlier checks are outside the 68 results above.

[My bookings](my-bookings.png) · [Digital tickets](digital-tickets.png)

## Manual acceptance cases still to run

Use disposable accounts and events in an isolated environment. These checks have **not** been counted as passes.

| ID | Steps | Expected result | Status |
| --- | --- | --- | --- |
| M01 | Start from an empty local database, migrate it and provision a new admin interactively. Sign in. | Hidden password prompts and access to Manage events. | Not run |
| M02 | Create a two-seat event as admin. In a separate browser session register a buyer and reserve both seats. Refresh. | Booking persists, two passes appear and the event is sold out. | Not run |
| M03 | Print both tickets to PDF and inspect the saved file. | Both passes are legible and have distinct numbers. | Not run |
| M04 | Use one pass in the staff browser and attempt cancellation in the buyer browser. | Cancellation is denied and inventory stays unchanged. | Not run |
| M05 | Make a separate unused booking, cancel it and restart the local database. | The booking stays cancelled, its passes are invalid and the restored seats persist. | Not run |

## Repeat the automated run

Follow the [setup guide](../README.md) through database migration and frontend installation. Use PowerShell at the project root.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic -x target=test check
.\.venv\Scripts\python.exe -m pytest -q --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
$env:VITE_API_ORIGIN = "https://api.example"
npm.cmd run build
Remove-Item Env:VITE_API_ORIGIN
```
