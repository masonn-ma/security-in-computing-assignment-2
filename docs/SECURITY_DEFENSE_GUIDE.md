# EduTrack secure defense demonstration guide

Use these checks only with your own local EduTrack instance. Start the
applications using the [README](../README.md). With Docker, Secure EduTrack is
available at `http://localhost:3457` through the WAF. Do not run these checks
against public services or university systems.

Sample accounts: Maya (`maya.chen` / `CampusDemo!2026`) and Jordan
(`jordan.lee` / `LearningLab!2026`).

## SQL injection protection

1. Open Secure EduTrack at `http://localhost:3457/login`.
2. Enter Maya's username (`maya.chen`) and this string as the password:

   ```text
   ' OR '1'='1' --
   ```

3. Submit the form. Sign-in should fail because the submitted text is treated
   as a username/password value, not executable SQL.

The secure app uses a parameterized username lookup and verifies the submitted
password against its stored hash. Password hashing protects stored credentials;
parameterized queries address SQL injection.

## IDOR / profile authorization

1. Sign in to Secure EduTrack as Maya.
2. Visit `http://localhost:3457/profile/1002`.
3. The app should deny access (404) because the requested profile belongs to
   Jordan, not the signed-in student.
4. Visit `http://localhost:3457/profile/1001` to confirm Maya can view her own
   profile.

The profile route checks ownership on the server using the student ID in the
session.

## Login rate limit and security log

Run the bounded tester against the secure WAF service from the repository root:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-secure-waf:8080/login `
  --requests 12 --workers 2 --duration 10
```

Login POSTs are limited to five per minute per client IP. Excess requests
should receive HTTP 429. The tester uses one fixed fictional login and is
restricted to this local project.

Inspect the resulting secure-app event:

```powershell
Get-Content .\secure\logs\security.log -Tail 10
```

The log records the rate-limit event, client IP, method, and endpoint. It does
not record the submitted username or password. The file rotates after 1 MiB,
keeping up to five backups.

## Web application firewall

Secure EduTrack is published through the OWASP ModSecurity/Core Rule Set WAF.
To demonstrate a blocked, harmless XSS-shaped request:

```powershell
curl.exe -i "http://localhost:3457/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E"
```

The WAF should return HTTP 403. Normal sign-in and page requests should pass
through. Review WAF output with:

```powershell
docker compose logs edutrack-secure-waf
```

The WAF supplements the Flask application's controls; it does not replace
server-side authorization, safe SQL handling, output escaping, or login
rate-limiting. It is a local request-filtering demonstration, not protection
against volumetric network-level DDoS attacks.

## Announcement archival triggers

The secure SQLite database has an `announcement_archive` table and triggers
that preserve the previous announcement row when an announcement is updated or
deleted. Each archived row records the operation and original announcement
fields.

The current UI does not provide announcement editing or deletion, so use the
focused test to demonstrate the triggers safely against a temporary database:

```powershell
$env:PYTHONPATH = "vulnerable;load_tester"
python -m unittest discover -s tests -p "test_secure_app.py" -v
```

Look for `test_announcement_updates_and_deletes_are_archived`. It updates one
sample announcement, deletes another, and verifies that both previous versions
were captured.

## Stored cross-site scripting protection

1. Sign in to Secure EduTrack as Maya and open Announcements.
2. Post the following harmless text in course `COSC2627`:

   ```html
   <script>alert('EduTrack XSS demonstration')</script>
   ```

3. Open Announcements as Jordan in a second browser session. The script markup
   should appear as escaped text and should not run.

The secure app relies on Jinja autoescaping when it renders announcement
content. It also sends a Content Security Policy as an additional browser-side
protection.
