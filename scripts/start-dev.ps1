# NEXUS Local Dev Launcher (Windows, localhost-only by default)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path "$PSScriptRoot\.."

Write-Host "Starting NEXUS Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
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
