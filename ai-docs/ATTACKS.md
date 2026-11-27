# EduTrack local attack demonstrations

Use these demonstrations only against the EduTrack instance running on your
own machine. The vulnerable app is intentionally unsafe; keep it bound to
loopback and do not deploy it to a public or university network.

## Before you begin

Start both apps using the instructions in the repository [README](../README.md).
With Docker, the vulnerable app is at `http://localhost:3456` and the secure
app is at `http://localhost:3457`. Without Docker, use the local ports 5000 and
5001 respectively.

Sample sign-ins:

| Student | Username | Password |
| --- | --- | --- |
| Maya Chen | `maya.chen` | `CampusDemo!2026` |
| Jordan Lee | `jordan.lee` | `LearningLab!2026` |

Both databases store password hashes, not plaintext passwords. The two apps
have separate SQLite files; posts made in one app do not appear in the other.

## SQL injection in login

**Vulnerable implementation:** [vulnerable/app.py](../vulnerable/app.py), the
`login` route. The submitted username is concatenated into a SQL statement.
**Secure implementation:** [secure/app.py](../secure/app.py), the `login`
route binds the username as a SQL parameter.

1. Open the vulnerable app's login form.
2. Enter this as the username:

   ```text
   ' OR student_id = 1002 -- 
   ```

3. Enter Jordan's correct password, `LearningLab!2026`, and submit.
4. The vulnerable app selects Jordan's row and signs in as Jordan.
5. Try the same input on the secure app. It is handled as a literal username
   and sign-in fails.

The vulnerable query selects candidate rows differently, but still verifies
the selected student's password hash. A wrong password does not sign in.
This keeps the demonstration focused on unsafe SQL construction rather than
plaintext storage or bypassing password verification.

## IDOR / broken object-level authorization

**Vulnerable implementation:** `profile` route in
[vulnerable/app.py](../vulnerable/app.py). It reads the requested student ID
without verifying ownership. **Secure implementation:** `profile` route in
[secure/app.py](../secure/app.py), which checks the requested ID against the
signed-in student's ID before returning profile data.

1. Sign in to the vulnerable app as Maya.
2. Visit `http://localhost:3456/profile/1002` (or port 5000 without Docker).
3. The page shows Jordan's profile, including the sample university email.
4. While signed in as Maya in the secure app, visit
   `http://localhost:3457/profile/1002`.
5. The secure app returns a not-found response. Maya can still open her own
   `/profile/1001` page.

The numeric IDs are fictional sample records, not real student data.

## Controlled HTTP POST test

**Vulnerable implementation:** the login route in
[vulnerable/app.py](../vulnerable/app.py) has no rate limit.
**Secure implementation:** the login route in
[secure/app.py](../secure/app.py) allows five POST attempts per minute per
client IP and returns HTTP 429 after the limit is exceeded.
**Tester:** [load_tester/load_test.py](../load_tester/load_test.py).

For a small local comparison using Docker:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-vulnerable:5000/login `
  --requests 12 --workers 2 --duration 10

docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-secure:5000/login `
  --requests 12 --workers 2 --duration 10
```

Use the same options for both runs. The tester repeatedly submits one fixed
fictional login payload; it is not a password list, brute-force tool, or
general-purpose load generator. The vulnerable app should process the login
posts without a rate-limit response. The secure app should return HTTP 429 for
requests beyond its per-minute limit. Exact response counts and timings depend
on the local machine and current limiter state; the tester prints the actual
results.

The tester only accepts HTTP `/login` URLs on loopback or the two EduTrack
Compose service names and approved ports. It caps requests (500), concurrency
(10 workers), and the request-start window (120 seconds), and requires bounded
connect/read timeouts. Do not edit those restrictions to target external
systems. For manual runs, see the README for local loopback port numbers.

The secure limiter uses in-memory storage and one Gunicorn worker per
container. Its counter is local to the app process and resets when the app
restarts; it is an educational mitigation, not a complete production DoS
defense.

## Stored cross-site scripting

**Vulnerable implementation:** the announcement template
[vulnerable/templates/announcements.html](../vulnerable/templates/announcements.html)
marks post content safe for HTML. **Secure implementation:**
[secure/templates/announcements.html](../secure/templates/announcements.html)
uses Jinja's default autoescaping; the secure app also sends a Content Security
Policy.

1. Sign in to the vulnerable app as Maya.
2. Open Announcements and create a post in course `COSC2627` / Security in
   Computing with this content:

   ```html
   <script>alert('EduTrack XSS demonstration')</script>
   ```

3. Sign in to the vulnerable app as Jordan (in a second browser session) and
   open Announcements. The harmless proof-of-concept alert executes when the
   stored post is rendered for another student enrolled in that course.
4. Repeat the same steps on the secure app. Jordan sees the script markup as
   text instead of it being interpreted as HTML.

The proof of concept only displays an alert; it does not read or transmit
account data. The vulnerable app intentionally lacks the secure app's content
security policy so the difference is observable in a local browser.
