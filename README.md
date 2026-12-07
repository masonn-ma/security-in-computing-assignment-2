# EduTrack — University LMS Security Demonstration

EduTrack is a local teaching project with two separate Flask applications that
share the same fictional LMS features and sample data:

- **Vulnerable EduTrack** demonstrates four common web-application weaknesses.
- **Secure EduTrack** shows corresponding server-side protections.

The applications have separate source trees, dependencies, SQLite databases, and
Docker containers. The secure application is exposed through an OWASP
ModSecurity/Core Rule Set WAF container; its Flask container is not published
directly. This project is for isolated, local learning only. Do not deploy either
application to a public or university network.

## Features

Both apps provide student sign-in/out, a dashboard, course listings, student
profiles, announcements, and fictional course activity. Local attack
demonstrations are in the [attack guide](./docs/ATTACK_GUIDE.md); steps for
showcasing the secure app's protections are in the
[security defense guide](./docs/SECURITY_DEFENSE_GUIDE.md).

| Demonstration | Vulnerable app | Secure app |
| --- | --- | --- |
| SQL injection in login | Username and password are concatenated into SQL for a local password-bypass demonstration | Parameterized SQL query |
| IDOR / broken access control | Profile route does not check profile ownership | Server checks the signed-in student's ID |
| Repeated login POSTs | No login rate limit | Five login POSTs per minute per client IP |
| Stored XSS | Announcement content is explicitly marked safe for HTML | Jinja autoescaping and a Content Security Policy |

The secure SQLite database also archives previous announcement versions in an
`announcement_archive` table when announcements are updated or deleted. This
trigger-based archive demonstrates data recovery/auditing as an additional
control; it does not prevent SQL injection or replace parameterized queries.

The vulnerable app intentionally stores its fictional demo passwords as
plaintext and concatenates login input into SQL for the local demonstration.
The secure app stores Werkzeug `pbkdf2:sha256` hashes with 600,000 iterations
and a 16-character salt, and uses parameterized queries. Hashing protects
stored credentials if a database is exposed; parameterized queries prevent
SQL injection. These are separate security controls. Do not deploy the
vulnerable app or reuse its sample passwords.

## Run with Docker Compose

Requirements: Docker Desktop (or Docker Engine with Compose v2) using Linux
containers. Run these commands from the repository root.

```powershell
docker compose --profile testing build
docker compose up -d
docker compose ps
```

Open the apps:

- Vulnerable: <http://localhost:3456>
- Secure, through the WAF: <http://localhost:3457>

Both published ports are bound only to the host's loopback interface. The
vulnerable app remains directly accessible on port 3456. Port 3457 belongs to
the OWASP ModSecurity/Core Rule Set WAF, which forwards allowed requests to the
secure Flask app. The secure app has no published host port, so normal host
traffic cannot bypass the WAF. The secure app and WAF share a dedicated internal
backend network. The vulnerable app and tester use a separate internal network;
the WAF joins that network and a bridge network for host-port publishing, while
the tester has no external network route. Each app mounts a different local
database directory. Secure-side rate-limit events are written to
`secure/logs/security.log`, with rotation after 1 MiB and up to five backup
files. WAF audit events are available through Docker logs.
The containers use one Gunicorn worker each; this keeps the secure app's
in-memory rate limit counter consistent for this demonstration.

The WAF uses the community OWASP Core Rule Set at its default paranoia level 1.
It supplements, and does not replace, the Flask application's security
controls. To demonstrate a blocked request, send a harmless XSS-shaped query
string:

```powershell
curl.exe -i "http://localhost:3457/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E"
```

The WAF should return HTTP 403. Normal requests, including the sign-in flow,
should pass through. WAF rules can produce false positives; review and tune them
for real applications. The Compose setup uses the image's rolling `nginx` tag
for this local exercise; pin and maintain a specific image version/digest for
any deployment.

### Run the bounded POST tester

The tester is an opt-in Compose service in the `testing` profile. It uses
Compose service DNS names, not `localhost` (inside a container, localhost
means that same container). For example:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-vulnerable:5000/login `
  --requests 12 --workers 2 --duration 10
```

Repeat with the secure target for a comparison:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-secure-waf:8080/login `
  --requests 12 --workers 2 --duration 10
```

The secure test goes through the WAF. The Flask app trusts the single
`X-Forwarded-For` hop supplied by this WAF so that its login rate limit can
continue to distinguish client addresses. Do not expose the Flask container
directly or enable trusted proxy headers unless requests can only reach it
through that trusted proxy.

Each run reuses one fixed fictional username/password pair and does not attempt
multiple passwords. The tester only accepts the local EduTrack hosts, HTTP
`/login` paths, and approved ports. Its hard caps are 500 requests, 10
concurrent workers, and a 120-second request-start window. Connect and response
timeouts are also bounded (defaults: 2 and 5 seconds; maxima: 10 and 20
seconds). A request already in progress when the duration window ends may
finish within its configured timeout.

The summary reports attempted requests, HTTP status groups (including 403 and 429),
failures, and response-time statistics. For a fair comparison, run the same
request count, worker count, duration, and fixed payload against both apps.
The secure rate limit is per client IP and its in-memory counter resets when
the app restarts; allow a minute between comparison runs if the earlier run
used the limit.

### Configure resource limits

Both app containers default to 0.50 CPU and 256 MB memory. The tester defaults
to 0.25 CPU and 128 MB memory. Override them in PowerShell before starting or
recreating the services:

```powershell
$env:APP_CPU_LIMIT = "0.75"
$env:APP_MEMORY_LIMIT = "384m"
$env:WAF_CPU_LIMIT = "0.50"
$env:WAF_MEMORY_LIMIT = "256m"
$env:LOAD_TESTER_CPU_LIMIT = "0.25"
$env:LOAD_TESTER_MEMORY_LIMIT = "128m"
docker compose up -d --force-recreate
```

Inspect the configured Docker limits with:

```powershell
docker inspect --format '{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}' `
  (docker compose ps -q edutrack-vulnerable)
docker stats --no-stream
```

View logs or stop the environment:

```powershell
docker compose logs -f edutrack-vulnerable
docker compose logs -f edutrack-secure-waf
Get-Content .\secure\logs\security.log -Tail 10
docker compose down
```

The SQLite files are bind-mounted at `vulnerable/database/edutrack.db` and
`secure/database/edutrack.db`; they remain after `docker compose down`. Secure
application security logs are also kept in `secure/logs/`. The application
initializes a missing database and sample data when it starts.
To reset demo data, stop the apps and remove only the relevant database file:

```powershell
Remove-Item .\vulnerable\database\edutrack.db
Remove-Item .\secure\database\edutrack.db
docker compose up -d
```

Rebuild after source or dependency changes:

```powershell
docker compose --profile testing build --no-cache
docker compose up -d --force-recreate
```

### Run without Docker

Use separate Python environments if you want to keep each app's dependencies
independent. From the repository root, install the app requirements in the
environment for the app you intend to run:

```powershell
python -m pip install -r .\vulnerable\requirements.txt
python .\vulnerable\app.py
```

The vulnerable app listens on `127.0.0.1:5000`. In a second environment or
terminal, run the secure app:

```powershell
python -m pip install -r .\secure\requirements.txt
python -m secure.app
```

The secure app listens on `127.0.0.1:5001`. Install
`.\load_tester\requirements.txt` to run the bounded tester directly against
either local port:

```powershell
python -m pip install -r .\load_tester\requirements.txt
python .\load_tester\load_test.py `
  --url http://127.0.0.1:5000/login `
  --requests 12 --workers 2 --duration 10
```

Use port 5001 to target the secure app directly. The local tester accepts only
loopback or EduTrack Compose targets. Running the Flask app directly on port
5001 bypasses the Docker WAF; the Docker Compose secure URL on port 3457 passes
through it.

## Sample accounts

| Username | Password | Student |
| --- | --- | --- |
| `maya.chen` | `CampusDemo!2026` | Maya Chen |
| `jordan.lee` | `LearningLab!2026` | Jordan Lee |

These are fictional, intentionally public demonstration credentials. Do not
reuse them.

## Tests

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = "vulnerable;load_tester"
python -m unittest discover -s tests -v
```

Tests cover both apps' login and LMS behavior, security controls, and the
tester target and workload limits. They also verify that rate-limit events are
logged without recording credentials. The vulnerable-app SQL injection test still
asserts the previous password-verification behavior, so the full test suite
needs that test updated before it can pass. Docker configuration can be checked
with:

```powershell
docker compose config --quiet
```

## Project layout

```text
vulnerable/         Independent intentionally vulnerable Flask app and SQLite setup
secure/             Secured Flask app, SQLite setup, and security event logs
load_tester/        Bounded local-only login POST tester and separate image
tests/              Focused app and tester tests
ai-docs/BUILD.md    Original project specification
docs/ATTACK_GUIDE.md  Local vulnerable-app attack demonstrations
docs/SECURITY_DEFENSE_GUIDE.md  Secure-app defense demonstrations
docker-compose.yml  Loopback ports, private network, WAF, persistent mounts, limits
```

## Scope and limitations

This is a fictional learning environment, not a production LMS. Student/course
records are sample data; the settings page is a placeholder, and search,
notifications, and study activities are illustrative UI content. The secure
app's in-memory rate limiter is intended to make a local comparison easy to
inspect; it is not distributed protection or a complete defense against
denial-of-service attacks. The WAF and resource limits are demonstrations, not
protection against volumetric network-level DDoS attacks. No load-testing
command should target anything outside this local project.
