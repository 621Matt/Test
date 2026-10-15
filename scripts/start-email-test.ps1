[CmdletBinding()]
param(
    [switch]$Reset
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendRoot = Join-Path $repoRoot "backend"
$composeFile = Join-Path $repoRoot "docker-compose.email-test.yml"
$runtimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
$databasePath = Join-Path $runtimeRoot "niner-atlas-email-test.db"
$frontendPidPath = Join-Path $runtimeRoot "frontend.pid"

function Test-LocalPort {
    param([int]$Port)

    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $connection = $client.ConnectAsync("127.0.0.1", $Port)
        return $connection.Wait(250) -and $client.Connected
    }
    catch {
        return $false
    }
    finally {
        $client.Dispose()
    }
}

function Wait-ForHttp {
    param(
        [string]$Uri,
        [string]$ServiceName
    )

    foreach ($attempt in 1..40) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Uri -TimeoutSec 1
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return
            }
        }
        catch {
            Start-Sleep -Milliseconds 250
        }
    }
    throw "$ServiceName did not become ready at $Uri."
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker is required. Install or start Docker Desktop, then run this command again."
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    throw "Python is required and must be available as 'python'."
}
$pythonPath = $pythonCommand.Source

if (Test-LocalPort -Port 8000) {
    throw "Port 8000 is already in use. Stop the existing backend before starting email test mode."
}

New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
$resolvedRuntimeRoot = (Resolve-Path $runtimeRoot).Path
$expectedRuntimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
if ($resolvedRuntimeRoot -ne $expectedRuntimeRoot) {
    throw "Refusing to use an unexpected runtime directory: $resolvedRuntimeRoot"
}

if ($Reset -and (Test-Path -LiteralPath $databasePath)) {
    Remove-Item -LiteralPath $databasePath -Force
}

if ($Reset) {
    & docker compose --file $composeFile down --volumes
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Compose could not reset the Mailpit inbox."
    }
}

Write-Host "Starting the local Mailpit inbox..."
& docker compose --file $composeFile up --detach
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose could not start Mailpit."
}
Wait-ForHttp -Uri "http://127.0.0.1:8025" -ServiceName "Mailpit"

if (-not (Test-LocalPort -Port 5500)) {
    Write-Host "Starting the frontend on http://127.0.0.1:5500..."
    $frontend = Start-Process `
        -FilePath $pythonPath `
        -ArgumentList "-m http.server 5500 --bind 127.0.0.1 --directory `"$repoRoot`"" `
        -WorkingDirectory $repoRoot `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath $frontendPidPath -Value $frontend.Id
    Wait-ForHttp -Uri "http://127.0.0.1:5500/profile.html" -ServiceName "Frontend"
}
else {
    Write-Host "Using the frontend already running on port 5500."
}

$databaseUrlPath = $databasePath.Replace("\", "/")
$env:DATABASE_URL = "sqlite:///$databaseUrlPath"
$env:KEY = "local-email-test-authentication-key-32-characters"
$env:NOTIFICATION_ENCRYPTION_KEY = "local-email-test-encryption-key-32-characters"
$env:APP_PUBLIC_URL = "http://127.0.0.1:5500"
$env:SMTP_HOST = "127.0.0.1"
$env:SMTP_PORT = "1025"
$env:SMTP_USERNAME = ""
$env:SMTP_PASSWORD = ""
$env:SMTP_FROM_EMAIL = "Niner Atlas <notifications@niner-atlas.local>"
$env:SMTP_STARTTLS = "false"
$env:NOTIFICATIONS_ENABLED = "true"

Push-Location $backendRoot
try {
    Write-Host "Applying migrations to the isolated email-test database..."
    & $pythonPath -m alembic -c alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "The isolated database migration failed."
    }

    Write-Host ""
    Write-Host "Local email test mode is ready:" -ForegroundColor Green
    Write-Host "  Niner Atlas: http://127.0.0.1:5500/signup.html"
    Write-Host "  Mailpit inbox: http://127.0.0.1:8025"
    Write-Host "  API documentation: http://127.0.0.1:8000/docs"
    Write-Host ""
    Write-Host "Create an account, verify its email in Mailpit, then use Send test on the Profile page."
    Write-Host "Press Ctrl+C to stop the API. Run .\scripts\stop-email-test.ps1 from the repository root afterward."
    Write-Host ""

    & $pythonPath -m uvicorn main:app --host 127.0.0.1 --port 8000
}
finally {
    Pop-Location
}
