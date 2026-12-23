# NEXUS Local Dev Launcher (Windows, localhost-only by default)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path "$PSScriptRoot\.."

Write-Host "Starting NEXUS Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$PythonExe = "$RepoRoot\apps\backend\.venv\Scripts\python.exe"
if (!(Test-Path -LiteralPath $PythonExe)) {
    throw "Backend virtual environment not found: $PythonExe"
}
Write-Host "Applying additive database migrations and refreshing idempotent local content..." -ForegroundColor DarkCyan
& $PythonExe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "Alembic upgrade failed with exit code $LASTEXITCODE" }
& $PythonExe -m app.seed
if ($LASTEXITCODE -ne 0) { throw "NEXUS seed failed with exit code $LASTEXITCODE" }

$backendProc = Start-Process -FilePath "$RepoRoot\apps\backend\.venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory "$RepoRoot\apps\backend" `
    -PassThru

Write-Host "Starting NEXUS Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop both services." -ForegroundColor Yellow

try {
    $env:OPENSSL_CONF = ""
    Set-Location "$RepoRoot\apps\frontend"
    cmd /c "$RepoRoot\scripts\npm-nexus.cmd run dev"
}
finally {
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
        Write-Host "Backend stopped." -ForegroundColor DarkGray
    }
}
