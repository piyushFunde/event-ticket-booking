# Seatline — Event Ticket Booking System

**[Open the live demo](https://seatline-sooty.vercel.app/)** · [Sign in](https://seatline-sooty.vercel.app/login) · [API health check](https://seatline-api-manm.onrender.com/health)

Select **Create account** to try Seatline as a buyer. The demo uses a separate database, so local accounts and bookings do not appear there. The first request may take a minute while the free backend wakes up.

## 1. What Seatline does

Seatline is a full-stack project for the Incubyte Software Craftsperson Intern assessment. A buyer can find an event, reserve seats and keep a record of the price paid. The main engineering problem is keeping the seat count correct when people book or cancel at the same time.

Initial HLD/LLD design reference: [event-ticket-booking-design-revised.pdf](https://github.com/user-attachments/files/36286366/event-ticket-booking-design-revised.pdf).

## 2. Main features

- **Buyers** can register, sign in, search upcoming events, book seats, view their bookings, print tickets and cancel eligible bookings.
- **Administrators** can also create, edit and delete events, add seats and check tickets at entry.

To test both roles locally, register a buyer and follow [Admin Account Setup and Login](#admin-account-setup-and-login) with a different email.

## 3. Technology stack

| Part | Tools |
| --- | --- |
| Browser app | React, React Router, Vite, Tailwind CSS and custom CSS |
| API | Python 3.14, FastAPI, Uvicorn and Pydantic |
| Database | PostgreSQL 17.12 in Docker, Psycopg, SQLAlchemy and Alembic |
| Security | Argon2id password hashes and signed JWT access tokens |
| Checks | Pytest, pytest-cov, Ruff, Vitest, Testing Library and ESLint |

## 4. Project folders

```text
event-ticket-booking/
  backend/
    app/                   API, models and admin command
    migrations/versions/   Database changes in order
    tests/                 Unit and PostgreSQL integration tests
    alembic.ini
    pyproject.toml
    constraints-win-py314.txt
  frontend/                React pages, styles, tests and package-lock.json
  docs/                    Screenshots and test report
  prompts/                 AI conversation records and attachments
  compose.yaml             PostgreSQL container and storage
  .env.example             Development settings template
  .env.test.example        Test settings template
  AGENTS.md                Engineering and attribution rules
```

## 5. Install the prerequisites

Use Windows PowerShell with Git, 64-bit Python 3.14.10 and the Python launcher, Node.js 22.17 with npm 10.9, and Docker Desktop running Linux containers. Start Docker Desktop before checking Docker.

```powershell
git --version
py -3.14 --version
node --version
npm.cmd --version
docker version
docker compose version
```

Check that Docker shows a **Server** section. Leave ports 5433, 5434, 8000 and 5173 free.

## 6. Get the project

The repository is private. Sign in to GitHub with an account that has access. Use the default branch, `main`. If you received a Git bundle, use the bundle instructions at the end instead.

```powershell
git clone --branch main https://github.com/piyushFunde/event-ticket-booking.git
Set-Location .\event-ticket-booking
git status -sb
```

The **project root** is the folder containing `compose.yaml`. Open each new PowerShell window in that folder. Keep the original folder name so Docker uses the same project and volume.

## 7. Set up local settings

Run this once at the project root. It creates two private files from the templates. Each gets a different random database password and signing key. Nothing secret is printed. Existing files are left alone.

```powershell
@'
from pathlib import Path
from secrets import token_hex

for name in (".env", ".env.test"):
    path = Path(name)
    if path.exists():
        print("Keeping", name)
        continue
    text = Path(name + ".example").read_text(encoding="utf-8")
    text = text.replace("POSTGRES_PASSWORD=", "POSTGRES_PASSWORD=" + token_hex(24))
    text = text.replace("JWT_SIGNING_SECRET=", "JWT_SIGNING_SECRET=" + token_hex(32))
    with path.open("x", encoding="utf-8") as file:
        file.write(text)
    print("Created", name)
'@ | py -3.14 -
git check-ignore .env .env.test
```

| Setting | Development `.env` | Tests `.env.test` |
| --- | --- | --- |
| `POSTGRES_HOST` | Defaults to `127.0.0.1` | Defaults to `127.0.0.1` |
| `POSTGRES_PORT` | 5433 | 5434 |
| `POSTGRES_DB` | `event_ticket_booking` | `event_ticket_booking_test` |
| `POSTGRES_USER` | `booking_dev` | `booking_test` |
| `POSTGRES_PASSWORD` | Private generated value | Separate private value |
| Signing key | `JWT_SIGNING_SECRET` | `TEST_JWT_SIGNING_SECRET` |

Both keys must be 64 hexadecimal characters. If files already existed, check for blank values privately. Keep these files out of Git. Shell variables override file settings, so use a fresh shell without database or production overrides. PostgreSQL uses the initial password when it creates its volume. Editing the file later will not change that password.

## 8. Start PostgreSQL

From the root, start the development database and the separate test database.

```powershell
docker compose up -d --wait db
docker compose ps db
docker compose exec -T db psql -U booking_dev -d event_ticket_booking -Atc "SELECT 1"
docker compose --env-file .env.test -p event-ticket-booking-test up -d --wait db
docker compose --env-file .env.test -p event-ticket-booking-test ps db
```

Look for `healthy` and a query result of `1`. Each project has its own named volume. To stop them later, use `docker compose stop db` and `docker compose --env-file .env.test -p event-ticket-booking-test stop db` at the root. Avoid `down -v` because it deletes database storage.

## 9. Install the backend

In **window 1**, start at the root. Stay in `backend` through step 11. Using the full Python path avoids PowerShell activation issues.

```powershell
Set-Location .\backend
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -c constraints-win-py314.txt --group runtime --group dev
.\.venv\Scripts\python.exe -m pip check
```

Use pip 25.1 or later for dependency groups. The runtime group runs the API. The dev group adds tests and tools. The constraints file pins versions for Windows x64.

## 10. Create the database tables

Alembic applies each missing database change in order. Run these commands in `backend`.

```powershell
.\.venv\Scripts\python.exe -m alembic -x target=development upgrade head
.\.venv\Scripts\python.exe -m alembic -x target=test upgrade head
.\.venv\Scripts\python.exe -m alembic -x target=development current
.\.venv\Scripts\python.exe -m alembic -x target=test check
```

The current revision is `d17a20261213`. It also issues missing tickets for earlier bookings. The backfill preserves existing ticket numbers. Apply migrations before starting the API.

## 11. Start FastAPI

In window 1, run this from `backend` and leave it running.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open [health](http://127.0.0.1:8000/health). Expect `{"status":"ok"}`. The check needs all four application tables. Open [API documentation](http://127.0.0.1:8000/docs) to explore requests. If a route is missing, make sure an old server is not still using port 8000.

## 12. Install the frontend

Open **window 2** at the root.

```powershell
Set-Location .\frontend
npm.cmd ci
```

## 13. Start React

Stay in `frontend` and leave this command running.

```powershell
npm.cmd run dev -- --port 5173 --strictPort
```

Vite forwards `/api/` requests to `http://127.0.0.1:8000`. Leave `VITE_API_ORIGIN` unset for local use. `API_TARGET` can override the development proxy if you use a different trusted API.

## 14. Open Seatline

Go to [http://localhost:5173](http://localhost:5173). Keep both windows running. To stop either server, press **Ctrl+C** in its window.

## 15. Register and sign in

1. Select **Create account**. Use a buyer email such as `buyer@example.com`.
2. Choose a unique password of 8–128 characters with an uppercase letter, a lowercase letter, a digit and a special character.
3. Select **Register**. When the success message appears, enter the same email and password and select **Sign in**.
4. Open **Events**. A new database starts empty. Use the next steps to add an event.

**Public registration always creates a normal user**, even for `admin@example.com`. An email address does not grant permissions.

## Admin Account Setup and Login

**Seatline has no default administrator or password.** `admin@example.com` is an example. Public registration always assigns the normal user role, even for this address. This prevents visitors from giving themselves permission to change events. The backend checks the account's role in PostgreSQL.

The steps below apply to your local installation. The live demo has a separately provisioned administrator. Admin credentials are private.

### 16. Start Seatline and create an administrator

1. **Start the app.** On your first run, follow steps 7–13 to configure the databases, install dependencies and run migrations. If already set up, start Docker Desktop, then repeat steps 8, 11 and 13. Keep FastAPI and Vite running in their own windows.
2. **Open a third PowerShell window.** In File Explorer, open the project folder containing `compose.yaml`. Right-click an empty area and select **Open in Terminal**. Choose PowerShell and run this command to enter the backend folder.

   ```powershell
   Set-Location .\backend
   ```

3. **Choose an unused email.** Keep your buyer account separate. Run the following command in window 3, replacing the example address if needed. If the address is already registered, see the options below.

   ```powershell
   .\.venv\Scripts\python.exe -m app.provision_admin admin@example.com
   ```

4. **Set your password.** At `Administrator password:`, type a unique password and press Enter. At `Confirm password:`, type it again and press Enter. Nothing appears while you type. Use 15–128 characters with uppercase and lowercase letters, a digit and a special character to satisfy both the command's guidance and the shared validator. Never put the password in the command itself.
5. Wait for `Administrator account created.` You can now sign in. You do not need to register this account on the website.

#### If the email is already registered

The command creates new accounts only. If you see `Email already registered. Use a new administrator email.`, it has left the account unchanged. If the account is already an administrator, go to step 17. For an existing normal user, choose **one** of these options in window 3.

- **Keep the normal account** and repeat the command with another unused email, such as `staff@example.com`.
- **Promote your existing local account** only if you control it and are using the default local Docker setup from steps 7–10. The [promotion helper](backend/promote_local_admin.py) uses [the local database check](backend/seed_demo.py) and changes only the role. It keeps your password and bookings. If the check fails, verify your local setup before trying again.

  ```powershell
  .\.venv\Scripts\python.exe .\promote_local_admin.py admin@example.com
  ```

### 17. Sign in and open the Admin Panel

1. Open [http://localhost:5173](http://localhost:5173). If already signed in, select **Sign out**. This is important after promotion because the browser still has the old session.
2. Select **Sign in**. Enter the administrator **Email** and **Password**, then select **Sign in** again. Use the email you chose in step 16 and the password you set, or your original password after promotion.
3. Look for the **Admin** badge in the top navigation. Select **Manage events** to open the Admin Panel at [http://localhost:5173/admin](http://localhost:5173/admin). **Verify tickets** is a separate staff screen.
4. If you only see **Events** and **My bookings**, check which account you used. Signing up with an administrator-looking email does not grant access.

### 18. Manage events and check normal user access

1. **Create an event.** Scroll below the table to **Add event**. Fill in **Event code** (for example, `DEMO-01`), **Name**, **Venue**, **Category**, **Date and time**, **Ticket price (₹)** and **Seats available**. Choose a future date, a unique code and at least one seat for a booking test. Select **Save event**.
2. **Edit details.** Select **Edit** beside the event. Change the details and select **Save event**. Use **Add seats** to increase availability.
3. **Add seats.** For an upcoming event, select **Add seats**. Enter a positive whole number in **Number of seats to add** and select **Add seats** again. Enter the number of extra seats, not the new total.
4. **Delete an event.** Create a second event for this test. Select **Delete**, then **Confirm delete**. Events with any booking history, including cancelled bookings, cannot be deleted.
5. **Check entry.** In **Verify tickets**, select an event, enter a ticket number and choose **Check ticket**. Choose **Mark as used** only when admitting the holder. Wait for **Entry recorded**. A ticket cannot be used twice.
6. **Test a normal user.** Select **Sign out**, then **Sign in** with the buyer account from step 15. If needed, use **Create account** with a different email first. Confirm that **Manage events** and **Verify tickets** are absent. Open **Events** and try booking the first event.

## 19. Search, book and cancel

1. While signed in as the buyer, open **Events**, enter a name or select a category. Open **Filters** for venue, dates and price. Select **Search**.
2. Choose **Book tickets** on an available event. Set the quantity, review the total and select **Confirm booking**.
3. Open **My bookings** and choose **View Ticket**. Each seat has a separate ticket. **Print tickets** opens the browser print dialog. Choose Save as PDF if available. Keep ticket numbers private.
4. To test cancellation, use a confirmed booking before the event starts and before any ticket is used. Choose **Cancel booking**, then **Yes, cancel booking**. The seats return to inventory and the tickets become invalid.

Dates display in your browser's time zone. The interface uses Indian rupees. The API does not store a currency field.

## 20. Optional local demo events

A fresh database has no demo events. The included [demo script](backend/seed_demo.py) checks that it is connected to the local development cluster. **Never run it against production.** It requires the development defaults in step 7, local Docker, the migrated schema and the dev dependencies. In window 3, from `backend`, run the following.

```powershell
if (Test-Path .\seed_demo.py) {
    .\.venv\Scripts\python.exe .\seed_demo.py
} else {
    Write-Host "Demo script unavailable. Add events in Manage events instead."
}
```

The helper checks the database, user, port and Docker cluster identity. It uses a temporary administrator and the event API. Reruns skip matching codes and names without resetting seats or bookings. A conflicting name or a missing event whose date has passed stops the import.

| Code | Fictional event | Category | Venue | 2027 date and time (IST) | Price | Initial seats |
| --- | --- | --- | --- | --- | ---: | ---: |
| SL27-NEON | Neon Nights Live | Concert | Prism Fields | 9 Jan 19:00 | ₹799 | 100 |
| SL27-DEV | DevSummit Pune 2027 | Conference | Orchid Forum | 16 Jan 09:30 | ₹1,499 | 60 |
| SL27-MATCH | Pune Strikers vs Mumbai Meteors | Sports | Comet Stadium | 23 Jan 18:00 | ₹499 | 2 |
| SL27-RAIN | The Last Monsoon | Theatre | Cloudburst Playhouse | 30 Jan 19:30 | ₹650 | 35 |
| SL27-ACOUSTIC | Acoustic Evening | Concert | Copper Strings Cafe | 6 Feb 18:30 | ₹399 | 0 |
| SL27-AI | AI Builders Meetup | Conference | Lattice Hall | 13 Feb 10:00 | ₹999 | 150 |
| SL27-RUN | Pune City Marathon | Sports | Sunrise Loop Park | 21 Feb 06:00 | ₹299 | 200 |
| SL27-LAUGH | Laugh Out Loud | Theatre | Marigold Stage | 27 Feb 20:00 | ₹549 | 50 |

## 21. The 11 core REST API endpoints

Use [Swagger UI](http://127.0.0.1:8000/docs) to try these routes. Log in first and paste only the returned `access_token` into **Authorize**. The browser sends `Authorization: Bearer <token>`. Replace ID placeholders with UUIDs from earlier responses.

| Method and path | Access | Request and successful result |
| --- | --- | --- |
| `POST /api/auth/register` | Public | Send `email` and `password`. 201 returns the user ID, normalized email and role. |
| `POST /api/auth/login` | Public | Send `email` and `password`. 200 returns `access_token` and `token_type`. |
| `POST /api/events` | Admin | Send all event fields. 201 returns the new event. |
| `GET /api/events` | Signed in | 200 returns upcoming events. |
| `GET /api/events/search` | Signed in | Supply query filters. 200 returns matching upcoming events. |
| `PUT /api/events/{event_id}` | Admin | Send all event fields. 200 returns the updated event. |
| `DELETE /api/events/{event_id}` | Admin | 204 with no response body. |
| `POST /api/events/{event_id}/book` | Signed in | Send `{"tickets":2}`. 201 returns a confirmed booking. |
| `GET /api/bookings/me` | Signed in | 200 returns your booking history. |
| `POST /api/bookings/{booking_id}/cancel` | Owner | No body. 200 returns the cancelled booking. |
| `POST /api/events/{event_id}/add-seats` | Admin | Send `{"seats":50}`. 200 returns the updated event. |

**Event fields.** Send `code`, `name`, `venue`, `category`, `scheduled_at`, `ticket_price` and `available_seats`. Codes are trimmed, unique and case-sensitive. Include a time zone offset in the timestamp. Use a nonnegative price with up to two decimal places. Prices come back as decimal strings. Seat additions and bookings require positive whole numbers.

**Search.** Combine `name`, `venue` and `category` for case-insensitive partial matches. The bounds `date_from`, `date_to`, `min_price` and `max_price` are inclusive. Results are sorted by scheduled time and then ID.

**Common errors.** 401 means sign in again or check your credentials. 403 means the role lacks permission. 404 can mean the booking belongs to another user. 409 covers duplicate emails or codes, insufficient seats and other conflicts. 422 means invalid input, including a role supplied during registration.

**Additional routes.** Owners use `GET /api/bookings/{booking_id}/tickets`. Staff use `GET /api/tickets/events`, `POST /api/tickets/lookup` and `POST /api/tickets/verify`. Both staff POST requests take `event_id` and `number`. The readiness endpoint is `GET /health`.

## 22. How Seatline protects bookings

- **One transaction.** The API saves the booking, issues one ticket per seat and reduces availability together. If a step fails, PostgreSQL rolls back the changes.
- **One writer at a time.** PostgreSQL locks the event row with `SELECT FOR UPDATE`. If two buyers request the last seat, the second waits and sees the new count. One succeeds and the other gets a conflict.
- **Original price.** Two seats at ₹500 cost ₹1,000. If an admin changes the price to ₹700, the earlier booking still shows ₹1,000. The booking stores the original unit price, total and event details. Decimal values avoid floating-point rounding errors.
- **Cancellation and entry.** Cancellation locks the event and booking, checks the current event start time and restores seats only once. Verification also locks the booking. Checking in and cancelling cannot both succeed for the same ticket. Seat additions leave room for outstanding cancellations.

Each request gets a SQLAlchemy session. The operation decides when to commit. Closing the session rolls back unfinished work. Psycopg connects to PostgreSQL and Alembic tracks schema versions.

## 23. Run the tests

[Seatline CI](.github/workflows/ci.yml) runs on pushes and pull requests. Open **Actions → Seatline CI** on GitHub to see both jobs or start a manual run. The backend job creates a temporary PostgreSQL database, applies migrations, checks the schema and reports test coverage. The frontend job installs from the lockfile, runs ESLint and Vitest and builds the app. No deployment credentials are needed.

Use a new PowerShell window at the root. Finish steps 7–10 first. Pytest selects the separate test database. Its name and role must both end in `_test`.

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m alembic -x target=test check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

To run a smaller group, add `tests/unit` or `tests/integration` to the Pytest command. Ruff checks imports, common Python errors, mutable defaults and loop variables captured by functions. The format check leaves files unchanged. Use `.\.venv\Scripts\python.exe -m ruff format .` only if you intend to edit files.

For optional backend coverage, run these commands in `backend`. There is no minimum coverage threshold.

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-report=html
Start-Process .\htmlcov\index.html
```

Run the frontend checks from the same window. The HTTPS address below is a placeholder for a build check. The generated files cannot reach a real service at that address.

```powershell
Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
$env:VITE_API_ORIGIN = "https://api.example"
npm.cmd run build
Remove-Item Env:VITE_API_ORIGIN
```

## 24. Test results and screenshots

On 13 December 2026, **56 backend tests and 12 frontend tests passed**. Backend statement coverage was 93%. Ruff lint, ESLint and the production build passed. Ruff formatting now passes for all 36 Python files. The [test report](docs/test-report.md) lists all 68 automated cases and five pending manual checks.

These are real Chrome screenshots of the React app using simulated booking and ticket data. The illustrated ticket numbers are fictional.

![My bookings with a confirmed booking and View Ticket action](docs/my-bookings.png)

![Two printable tickets for one booking](docs/digital-tickets.png)

## My AI Usage

Codex configured GitHub Actions for the backend and frontend, ran the local checks and applied Ruff formatting to four Python files.

Codex added regression tests for password complexity and staff ticket access, checked per-seat ticket labels and prepared the case-by-case report from Pytest and Vitest results.

ChatGPT helped with architecture review, early development planning and review of the backend setup. Codex helped set up Git, Docker, Python, PostgreSQL and migrations. It wrote and ran tests, implemented the API and React screens, and helped debug registration, booking races, dialogs and ticket lookup. It also assisted with local demo data, administrator setup, archive review and this guide. Codex helped deploy Seatline on Vercel and Render, troubleshoot browser access to the API and verify the hosted administrator role.

**What the history shows.** The first registration and login tests failed with 404 before their endpoints existed. Duplicate registration already returned 409 on the first run, so its test became regression coverage. These cases show why the observed failure matters when describing a TDD cycle. A second lesson came from the frontend. A production build passed while the development proxy sent a JavaScript module to FastAPI. Loading the page in Chrome exposed that difference.

Reviewed records in [prompts](prompts/) include the [frontend sprint](prompts/codex-react-frontend.jsonl), [demo and admin work](prompts/codex-2026-12-13-3339-demo-events-and-admin.jsonl), [dialog fixes](prompts/codex-2026-12-13-3480-modal-fixes.jsonl), [ticket implementation](prompts/codex-2026-12-13-3635-digital-tickets-and-view-ticket.jsonl) and [deployment audit](prompts/codex-2026-12-13-4015-deployment-audit.jsonl). The [next Codex record](prompts/codex-2026-12-13-4251-submission-and-test-report.jsonl) covers submission preparation through the 68-case test report. The [ChatGPT index](prompts/chatgpt/chatgpt-conversation.md) lists six topics across five distinct links. The project owner reported access in an Incognito window. The backend and authentication sections share a link. Full session coverage is unverified, and the conversation for commit `864a846` has not been located. No replacement messages were created.

Codex-assisted commits follow the [Git attribution rules](AGENTS.md#git-attribution) and use `Co-authored-by: Codex <noreply@openai.com>`. An earlier shared address linked to an unrelated GitHub account. Historical commits were preserved.

## 25. Known limitations and deployment

- The revised HLD/LLD was available locally. The original assessment was unavailable for an independent comparison. The 11 core routes above reflect the implementation. Treat the precise search rules and refusal to delete events with booking history as project decisions.
- The app uses signed HS256 tokens that expire after 15 minutes. Refreshing the tab keeps the session in `sessionStorage`. Sign in again after expiry. The `X-Account-Role` login header helps choose navigation. The API checks the current database role. Passwords are hashed with Argon2id.
- The [promotion helper](backend/promote_local_admin.py) and demo script require the default local Docker setup. The admin command's error text still mentions 15 characters. The shared registration validator enforces 8–128 characters and all four character types.
- The project has no organizer approval workflow. The sign-in photo is from [Unsplash](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3).

### Live demo

Vercel hosts the [React frontend](https://seatline-sooty.vercel.app/). Render hosts the [FastAPI service](https://seatline-api-manm.onrender.com/health) and PostgreSQL. The free database is scheduled to expire on 12 January 2027. Use fictional data for testing.

### Host your own instance

1. **Render backend.** Use `backend`, Python 3.14.10 and pip 25.1 or newer. Install with `python -m pip install --only-binary=:all: -c constraints-win-py314.txt --group runtime`. These pins were tested on Windows. Linux dependency resolution was checked separately.
2. Set `BOOKING_DB_TARGET=production` and `FRONTEND_ORIGIN` to one exact HTTPS frontend origin. Supply a fresh `JWT_SIGNING_SECRET` and separate `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` settings through the host. Use the internal PostgreSQL hostname in the same region. Production requires TLS and ignores local dotenv files.
3. Confirm backups and a recovery point. Run `python -m alembic -x target=production upgrade head` once before release. The Render start command is `python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"`. Check `/health`.
4. **Vercel frontend.** Use `frontend`, `npm ci`, `npm run build` and output folder `dist`. Set `VITE_API_ORIGIN` to the real HTTPS backend origin without a trailing slash or path. Vite embeds this value in public JavaScript. Never put secrets in `VITE_*`. The included rewrite supports browser refreshes. Verify sign-in, deep links and booking against the hosted API before sharing it.

## 26. Submission and Git bundle

A Git bundle carries committed history. It excludes pending edits, ignored environment files, local databases and untracked scripts. Earlier commits can still contain local paths. Keep the bundle private and review it before sending it.

1. From the project root, inspect the branch and confirm the expected report, screenshots and reviewed conversations are committed. Resolve any missing submission files before packaging.
2. Create and verify a new bundle. The timestamp helps keep earlier copies intact.

```powershell
git status -sb
git log -1 --oneline
git ls-files docs prompts
$bundle = "Seatline-$(Get-Date -Format yyyyMMdd-HHmmss).bundle"
git bundle create $bundle --all
git bundle verify $bundle
git bundle list-heads $bundle
```

3. To test the bundle, clone it into a new folder. If you received a bundle, first open PowerShell in its folder and set `$bundle` to its actual filename.

```powershell
git clone $bundle Seatline-review
Set-Location .\Seatline-review
git log -1 --oneline
git ls-files docs prompts
```

4. Compare the commit ID with the intended submission. Follow steps 7–15 in the new folder. Keep the original database containers stopped if they use the same ports. A different folder name gives Compose a different default development volume. The explicitly named test project is shared unless you choose a separate project name.
