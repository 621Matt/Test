[CmdletBinding()]
param(
    [switch]$RemoveData
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$composeFile = Join-Path $repoRoot "docker-compose.email-test.yml"
$runtimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
$frontendPidPath = Join-Path $runtimeRoot "frontend.pid"

if (Test-Path -LiteralPath $frontendPidPath) {
    $frontendPid = [int](Get-Content -LiteralPath $frontendPidPath -Raw)
    $frontendProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$frontendPid" -ErrorAction SilentlyContinue
    if ($frontendProcess -and $frontendProcess.Name -match "python" -and $frontendProcess.CommandLine -match "http\.server\s+5500") {
        Stop-Process -Id $frontendPid
        Write-Host "Stopped the email-test frontend process."
    }
    Remove-Item -LiteralPath $frontendPidPath -Force
}

if (Get-Command docker -ErrorAction SilentlyContinue) {
    if ($RemoveData) {
        & docker compose --file $composeFile down --volumes
    }
    else {
        & docker compose --file $composeFile down
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Compose could not stop Mailpit."
    }
}

if ($RemoveData -and (Test-Path -LiteralPath $runtimeRoot)) {
    $resolvedRuntimeRoot = (Resolve-Path $runtimeRoot).Path
    $expectedRuntimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
    if ($resolvedRuntimeRoot -ne $expectedRuntimeRoot) {
        throw "Refusing to remove an unexpected runtime directory: $resolvedRuntimeRoot"
    }
    Remove-Item -LiteralPath $resolvedRuntimeRoot -Recurse -Force
    Write-Host "Removed the isolated email-test database and runtime files."
}

Write-Host "Local email test mode is stopped."
