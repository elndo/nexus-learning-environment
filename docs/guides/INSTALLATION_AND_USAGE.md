# NEXUS — Installation and Local Usage

This guide covers the supported local development setup on Windows 11. NEXUS binds to loopback by default and keeps its database, uploaded lab evidence, and backups on the local machine.

## Requirements

- Windows 11
- Git
- Node.js and npm
- Python 3.12 recommended for the current project environment
- PowerShell

Optional lab tools such as VMware, Packet Tracer, Wireshark, or Nmap are only needed for the corresponding external exercises. NEXUS does not install or launch them.

## Install dependencies

From the repository root, check the environment:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check-env.ps1
```

Create the backend virtual environment and install its dependencies:

```powershell
py -3.12 -m venv apps\backend\.venv
apps\backend\.venv\Scripts\python.exe -m pip install -r apps\backend\requirements.txt
```

If the Python launcher does not have a `-3.12` entry, use `python -m venv` with the installed Python version supported by the backend dependencies.

Install locked frontend dependencies through the project wrapper. It clears `OPENSSL_CONF` only for the npm process:

```powershell
.\scripts\npm-nexus.cmd ci --prefix apps\frontend
```

## Start NEXUS

From the repository root, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-dev.ps1
```

The launcher applies database migrations, runs the idempotent content seed, and starts both services:

- Frontend: `http://127.0.0.1:5173`
- Backend API: `http://127.0.0.1:8000`
- API documentation: `http://127.0.0.1:8000/api/docs`

Keep the launcher terminal open while using the application. Press `Ctrl+C` there to stop the frontend and backend.

## First run and everyday use

Open the frontend URL and register the first local account. The first account receives the learner, editor, and admin roles for initial setup. Accounts registered afterwards receive the learner role by default.

Use the navigation to open learning paths, courses, lessons, exams, labs, cybersecurity workflows, career simulations, Skill Matrix, resources, and settings. Notes, bookmarks, progress, assessments, and saved lab evidence are scoped to the signed-in account.

The application is designed for local learning. Security labs use scoped local or synthetic materials; they do not authorize scanning or testing public systems. NEXUS does not execute arbitrary shell commands from the browser.

## Local files and backups

By default, runtime data is stored in the repository's `data/` directory. This includes the SQLite database and uploaded evidence. Backup archives are stored in the repository's `backups/` directory. These directories are ignored by Git.

Use **Settings → Backup & Restore** while signed in as an admin to create and verify a backup. Before restoring, review the preview and explicitly confirm that the active database will be overwritten. The restore flow also creates a pre-restore database snapshot.

Create a backup before updating the project. Then update the repository and dependencies as needed; the normal launcher applies additive migrations and refreshes seeded content on the next start.

## Run checks

From `apps/backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\ -q
.\.venv\Scripts\python.exe -m compileall -q app tests
```

From the repository root:

```powershell
.\scripts\npm-nexus.cmd run typecheck --prefix apps\frontend
.\scripts\npm-nexus.cmd run lint --prefix apps\frontend
.\scripts\npm-nexus.cmd run test --prefix apps\frontend
.\scripts\npm-nexus.cmd run build --prefix apps\frontend
```

## Optional LAN and mobile access

The default launcher is localhost-only. For mobile access on a trusted local network, follow [LAN HTTPS and Windows Firewall](LAN_HTTPS_AND_FIREWALL.md) and use the explicit opt-in launcher. Do not expose NEXUS to the public internet or configure router port forwarding.

## Troubleshooting

- **`npm.ps1` is blocked or Node reports an OpenSSL configuration error:** run npm through `scripts\npm-nexus.cmd`, which invokes `npm.cmd` and clears `OPENSSL_CONF` for that process.
- **The launcher says the backend virtual environment is missing:** create `apps\backend\.venv` and install `apps\backend\requirements.txt` as shown above.
- **A port is already in use:** stop the other local process using port `8000` or `5173`, then restart NEXUS.
- **The database is older than the code:** run `scripts\start-dev.ps1`; it applies `alembic upgrade head` before starting the services.
