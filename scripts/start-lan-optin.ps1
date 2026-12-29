# NEXUS Opt-In LAN Launcher (Requires explicit LAN IP; see docs/guides/LAN_HTTPS_AND_FIREWALL.md)
param(
    [Parameter(Mandatory = $true)]
    [string]$LanIp,
    [string]$CertFile = "",
    [string]$KeyFile = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path "$PSScriptRoot\.."

$env:NEXUS_HOST = $LanIp
$env:NEXUS_PORT = "8000"
$scheme = if ($CertFile -and $KeyFile) { "https" } else { "http" }
$env:NEXUS_SECURE_COOKIES = if ($scheme -eq "https") { "true" } else { "false" }
$env:NEXUS_ALLOWED_ORIGINS = "${scheme}://${LanIp}:4173,${scheme}://${LanIp}:8000,http://127.0.0.1:4173"

Write-Host "Starting NEXUS Backend (LAN Opt-In) on ${scheme}://${LanIp}:8000 ..." -ForegroundColor Yellow
$uvicornArgs = @("-m", "uvicorn", "app.main:app", "--host", $LanIp, "--port", "8000")
if ($CertFile -and $KeyFile) {
    $uvicornArgs += @("--ssl-certfile", $CertFile, "--ssl-keyfile", $KeyFile)
}

$backendProc = Start-Process -FilePath "$RepoRoot\apps\backend\.venv\Scripts\python.exe" `
    -ArgumentList $uvicornArgs `
    -WorkingDirectory "$RepoRoot\apps\backend" `
    -PassThru

Write-Host "Build frontend and serve preview on ${scheme}://${LanIp}:4173 (Ctrl+C to stop)..." -ForegroundColor Cyan
try {
    $env:OPENSSL_CONF = ""
    Set-Location "$RepoRoot\apps\frontend"
    cmd /c "$RepoRoot\scripts\npm-nexus.cmd exec vite preview -- --host $LanIp --port 4173"
}
finally {
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
    }
}
