@echo off
REM Runs npm.cmd with OPENSSL_CONF cleared only for this process (see docs/ADR/ADR-002-node-npm-openssl-mitigation.md)
setlocal
set "OPENSSL_CONF="
npm.cmd %*
endlocal
