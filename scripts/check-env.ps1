# NEXUS Environment Check (read-only, does not modify global Windows settings)
$ErrorActionPreference = "Continue"

Write-Host "=== NEXUS Environment Audit ===" -ForegroundColor Cyan
Write-Host "Workspace: $(Get-Location)"
Write-Host "OS: $([Environment]::OSVersion.VersionString)"
Write-Host "Logical Processors: $([Environment]::ProcessorCount)"

Write-Host "`n--- Core Toolchains ---" -ForegroundColor Cyan
git --version
node --version

$prevOpenSsl = $env:OPENSSL_CONF
$env:OPENSSL_CONF = ""
Write-Host "npm.cmd (OPENSSL_CONF cleared per-process): $(npm.cmd --version)"
$env:OPENSSL_CONF = $prevOpenSsl

python --version
python -c "import sqlite3, ssl; c=sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE t USING fts5(x)'); print('SQLite:', sqlite3.sqlite_version, '| FTS5: OK | OpenSSL:', ssl.OPENSSL_VERSION)"
python -c "import shutil; d=shutil.disk_usage('C:/'); print('Disk C: total={:.1f}GB free={:.1f}GB used={:.1f}GB'.format(d.total/1e9, d.free/1e9, d.used/1e9))"

Write-Host "`n--- Optional Lab Tools & Browsers ---" -ForegroundColor Cyan
$paths = @{
    "Chrome" = "C:\Program Files\Google\Chrome\Application\chrome.exe"
    "Edge" = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    "VMware Workstation" = "C:\Program Files (x86)\VMware\VMware Workstation\vmware.exe"
    "VirtualBox" = "C:\Program Files\Oracle\VirtualBox\VirtualBox.exe"
    "Wireshark" = "C:\Program Files\Wireshark\Wireshark.exe"
    "Packet Tracer 8.2.2" = "C:\Program Files\Cisco Packet Tracer 8.2.2\bin\PacketTracer.exe"
    "Packet Tracer 8.2.1" = "C:\Program Files\Cisco Packet Tracer 8.2.1\bin\PacketTracer.exe"
}
foreach ($k in $paths.Keys | Sort-Object) {
    $ok = Test-Path $paths[$k]
    Write-Host ("{0,-22}: {1}" -f $k, ($(if ($ok) { "FOUND" } else { "NOT FOUND" })))
}
foreach ($cmd in @("nmap", "mkcert", "gns3", "openssl", "winget")) {
    $src = (Get-Command $cmd -ErrorAction SilentlyContinue).Source
    Write-Host ("{0,-22}: {1}" -f $cmd, ($(if ($src) { $src } else { "NOT IN PATH" })))
}

Write-Host "`n--- Env Notes ---" -ForegroundColor Cyan
Write-Host "Global OPENSSL_CONF: $env:OPENSSL_CONF"
if ($env:OPENSSL_CONF) {
    Write-Host "Note: Use scripts/npm-nexus.cmd or clear OPENSSL_CONF per-process when running node/npm." -ForegroundColor Yellow
}
Write-Host "=== Audit Complete ===" -ForegroundColor Cyan
