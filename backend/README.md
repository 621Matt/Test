# Niner Atlas Backend

The backend is a FastAPI application backed by SQLite. It provides account authentication, personal calendar CRUD, campus-event retrieval, CSV export, and opt-in daily email/Discord calendar digests.

## Setup (PowerShell)

Run these commands from `backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item ..\.env.example .env
```

Replace the placeholder values in `.env`. Generate the two secrets independently; do not reuse the JWT `KEY` as `NOTIFICATION_ENCRYPTION_KEY`.

Apply database migrations before starting the updated application:

```powershell
python -m alembic -c alembic.ini upgrade head
```

The first notification migration preserves existing users and calendar rows, interprets their previous naive timestamps as `America/New_York`, and stores them as naive UTC values. Its downgrade reverses that conversion.

Start the API:

```powershell
python -m uvicorn main:app --reload
```

Success signals are `Application startup complete.` and an HTTP response from `http://127.0.0.1:8000/docs`.

## Notification configuration

Daily delivery is off unless `NOTIFICATIONS_ENABLED=true`. Enable it on exactly one continuously running API process.

Required values:

- `NOTIFICATION_ENCRYPTION_KEY`: at least 32 random characters used to encrypt Discord webhook URLs.
- `APP_PUBLIC_URL`: frontend origin used in email-verification links, such as `http://127.0.0.1:5500`.
- `SMTP_HOST`, `SMTP_PORT`, and `SMTP_FROM_EMAIL`.
- `SMTP_USERNAME` and `SMTP_PASSWORD` when the SMTP server requires authentication.
- `SMTP_STARTTLS=true` for STARTTLS delivery.

Users configure channels, local delivery time, and IANA timezone on the Profile page. Email delivery remains unavailable until the account email is verified. Discord webhook values are encrypted at rest and are never returned by the API.

The scheduler polls once per minute, sends a late same-day digest after downtime, and records one delivery per user/channel/local date. Failed deliveries retry after 5, 30, and 120 minutes. An empty schedule sends an all-clear message.

## Calendar source contract

Calendar create/update payloads retain all existing fields and accept:

```json
{
  "source_kind": "custom | campus | canvas",
  "source_id": "stable external identifier",
  "source_url": "https://optional-source-link.example"
}
```

Imported `campus` and `canvas` records require `source_id`; duplicate `(owner, source_kind, source_id)` records are rejected. The future Canvas RSS importer should upsert records using `source_kind="canvas"`, `type="Assignment"`, the RSS UID as `source_id`, and the due date as both start and end when no duration exists.

All new timestamps must include an offset or `Z`. Browser-created dates are converted to UTC before submission. Legacy clients that send naive values are interpreted as `America/New_York` for backward compatibility.

## View email notifications locally

The repository includes a Python local inbox and PowerShell launchers for a complete local email test. The inbox captures messages as `.eml` files and renders them in a browser; no message is sent to a real email provider. The launcher keeps the normal local SQLite database and authentication key so existing accounts and browser sessions continue to work. It checks that migration `20261014_01` is already applied but does not migrate or replace the database.

Requirements:

- Python dependencies from `requirements.txt` are installed.
- Ports `8000`, `5500`, `8025`, and `1025` are available. The launcher can reuse an existing frontend on port `5500`, but port `8000` must be free.

From the repository root, run:

```powershell
.\scripts\start-email-test.ps1 -Reset
```

The launcher starts the project inbox, starts the frontend when port `5500` is free, checks the current database migration, enables the notification scheduler, and runs FastAPI in the current terminal. It prints these URLs:

- Niner Atlas: `http://127.0.0.1:5500/signup.html`
- Local inbox: `http://127.0.0.1:8025`
- API documentation: `http://127.0.0.1:8000/docs`

To see the complete flow:

1. Create a Niner Atlas account using any address, such as `student@local.test`.
2. Sign in, open Profile, and select **Verify email**.
3. Open the local inbox, select **Verify your Niner Atlas email**, and use its verification link.
4. Return to Profile and select **Send test**. The inbox displays the `[TEST] Niner Atlas` digest.
5. Enable email notifications, choose a delivery time one minute ahead, and save. The scheduled digest appears in the inbox after the scheduler runs.

Stop FastAPI with `Ctrl+C`, then cleanly stop the test services:

```powershell
.\scripts\stop-email-test.ps1
```

Captured messages remain available for the next run. To stop the services and remove the captured messages and runtime files:

```powershell
.\scripts\stop-email-test.ps1 -RemoveData
```

## Run automated notification tests

The automated suite exercises email verification, test digests, scheduled delivery, retry behavior, duplicate-delivery prevention, timezone boundaries, API authorization, and database migrations. It uses disposable SQLite databases and fake email/Discord transports, so it does not contact an SMTP provider, send an external message, or modify `sql/niner_atlasDB.db`.

From the repository root, run:

```powershell
Set-Location .\backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt

$env:NOTIFICATIONS_ENABLED = "false"
python -m pytest -q
```

A successful run exits with code `0` and reports that every test passed. The current suite reports:

```text
12 passed
```

If pytest cannot access its default Windows temporary or cache directories, use the repository's ignored test directory and disable the cache plugin:

```powershell
$testTemp = Join-Path (Get-Location) ".local-email-test-tmp"
if (Test-Path -LiteralPath $testTemp) {
    throw "$testTemp already exists; remove or rename it before running this test."
}
New-Item -ItemType Directory -Path $testTemp | Out-Null
python -m pytest -q -p no:cacheprovider --basetemp $testTemp
```

The temporary directory is test output only and must not be committed. Remove it after pytest finishes:

```powershell
$testTemp = (Resolve-Path -LiteralPath .\.local-email-test-tmp).Path
$backendRoot = (Resolve-Path .).Path
if (Split-Path $testTemp -Parent -ne $backendRoot) {
    throw "Refusing to remove a test directory outside the backend folder."
}
Remove-Item -LiteralPath $testTemp -Recurse -Force
```

The local suite proves the application's notification logic and API behavior. Testing delivery through Gmail, Microsoft 365, or another provider is a separate integration test that requires valid SMTP credentials and sends a real external email.
