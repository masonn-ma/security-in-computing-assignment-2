# EduTrack

A small, local Flask LMS lab: try a few common web security mistakes in the
vulnerable app, then compare them with the secure app. **Use this project only
on your own machine. Do not expose it to the internet or target other systems.**

## Table of contents

- [Start the lab](#start-the-lab)
- [Demo accounts](#demo-accounts)
- [Try the security demos](#try-the-security-demos)
- [Run the bounded login tester](#run-the-bounded-login-tester)
- [Open the live dashboard](#open-the-live-dashboard)
- [Run without Docker](#run-without-docker)
- [Run tests](#run-tests)
- [Logs and cleanup](#logs-and-cleanup)
- [Project map](#project-map)

## Start the lab

You need Docker Desktop (or Docker Engine with Compose v2) and Linux containers.
Run these commands from the project folder:

```powershell
docker compose --profile testing build
docker compose up -d
docker compose ps
```

Open either app:

- **Vulnerable:** <http://localhost:3456>
- **Secure + WAF:** <http://localhost:3457>

Both ports are limited to your computer. The secure app is available through
the OWASP ModSecurity/Core Rule Set WAF; its Flask container has no published
host port.

## Demo accounts

| Username | Password | Student |
| --- | --- | --- |
| `maya.chen` | `CampusDemo!2026` | Maya Chen |
| `jordan.lee` | `LearningLab!2026` | Jordan Lee |

These accounts and passwords are fictional and for this lab only.

## Try the security demos

Use the vulnerable app first, then repeat the same action on the secure app.

### SQL injection

On the vulnerable login page, enter `maya.chen` as the username and this as
the password. The vulnerable app should sign you in; the secure app should
reject it.

```text
' OR '1'='1' -- x
```

### Profile access

Sign in as Maya and visit `/profile/1002`.

- Vulnerable app: Jordan's profile is shown.
- Secure app: access is denied. Visit `/profile/1001` to see Maya's own profile.

### Stored cross-site scripting (XSS)

Sign in as Maya, open **Announcements**, and post this in course `COSC2627`:

```html
<script>alert('EduTrack XSS demonstration')</script>
```

Open Announcements as Jordan in another browser session. The vulnerable app
runs the alert; the secure app displays escaped text instead.

### Web application firewall

Send a harmless XSS-shaped query to the secure app:

```powershell
curl.exe -i "http://localhost:3457/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E"
```

The WAF should return HTTP 403. Normal sign-in and page requests should pass
through. WAF rules can produce false positives; this setup is for local learning,
not a production configuration.

### Login rate limit

The vulnerable app accepts repeated login submissions. The secure app limits
login POSTs to five per minute per client IP. Use the bounded tester below to
compare them; HTTP 429 means the limit is working.

The secure database also archives previous announcement versions when they
are updated or deleted. The focused secure-app tests verify this behavior.

## Run the bounded login tester

Build the optional tester image as part of the [startup steps](#start-the-lab),
then run it from the project folder:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-vulnerable:5000/login `
  --requests 12 --workers 2 --duration 10
```

For the secure app, send the same test through the WAF:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-secure-waf:8080/login `
  --requests 12 --workers 2 --duration 10
```

The tester uses one fixed fictional login. It accepts only local EduTrack login
URLs and is capped at 500 requests, 10 workers, 120 seconds, and 5 requests per
second. Use the same settings for both runs to compare results.

## Open the live dashboard

The dashboard runs on Windows and needs Python 3.10+ and Docker Desktop. From
the project folder:

```powershell
py -m pip install -r load_tester/host-requirements.txt
py load_tester/dashboard.py
```

Choose the vulnerable or secure app when prompted. The dashboard starts the
services, runs a bounded test, and shows response results, health, CPU, and
memory. It is limited to 500 requests, 4 workers, 120 seconds, and 5 requests
per second. Press `Q` or `Ctrl+C` to stop.

## Run without Docker

Use separate Python environments for the apps if you want to keep their
dependencies apart. Run commands from the project folder.

Start the vulnerable app:

```powershell
python -m pip install -r .\vulnerable\requirements.txt
python .\vulnerable\app.py
```

It listens on <http://127.0.0.1:5000>. In another terminal, start the secure app:

```powershell
python -m pip install -r .\secure\requirements.txt
python -m secure.app
```

It listens on <http://127.0.0.1:5001>. Running without Docker bypasses the WAF.

## Run tests

From the project folder in PowerShell:

```powershell
$env:PYTHONPATH = "vulnerable;load_tester"
python -m unittest discover -s tests -v
```

Check the Compose configuration with:

```powershell
docker compose config --quiet
```

One existing vulnerable-app test still expects the old username-injection
behavior and fails; the current app signs in with the tested input. The test
needs updating.

## Logs and cleanup

View app and WAF logs:

```powershell
docker compose logs -f edutrack-vulnerable
docker compose logs -f edutrack-secure-waf
Get-Content .\secure\logs\security.log -Tail 10
```

Stop the containers:

```powershell
docker compose down
```

Your SQLite demo databases remain in `vulnerable/database/` and `secure/database/`.
The app recreates a missing database with sample data on its next start.

## Project map

| Path | What's inside |
| --- | --- |
| `vulnerable/` | Intentionally vulnerable Flask app and database |
| `secure/` | Secured Flask app, database, logs, and WAF configuration |
| `load_tester/` | Bounded login tester and live dashboard |
| `tests/` | App and tester tests |
| `docker-compose.yml` | Local apps, WAF, networks, and tester service |
| `ai-docs/BUILD.md` | Original project brief |
