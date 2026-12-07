# EduTrack attack quick guide

Use these demonstrations only with your own local EduTrack instance. Start
the apps using the [README](../README.md); with Docker, Vulnerable EduTrack is
at `http://localhost:3456` and Secure EduTrack is at
`http://localhost:3457`. Do not run these against public or university systems.

Sample accounts: Maya (`maya.chen` / `CampusDemo!2026`) and Jordan
(`jordan.lee` / `LearningLab!2026`).

## SQL injection in login

1. Open the vulnerable app's login form.
2. Enter Maya's username (`maya.chen`) and the following payload as the password:

   ```text
   ' OR '1'='1' -- 
   ```

3. Submit the form. The vulnerable app should authenticate the user without requiring the correct password because the injected SQL condition evaluates to true.
4. Repeat on the secure app using the same credentials and payload. The secure app treats the payload as literal input through parameterized queries, and authentication fails.

**Technical explanation:**

The vulnerable application directly concatenates both the username and password into its SQL query:

```powershell
py load_tester/dashboard.py
```

```sql
SELECT * FROM students
WHERE username = '<username>'
AND password = '<password>';
```

The injected password modifies the SQL condition, introducing an always-true expression and commenting out the remaining query.

Parameterized queries prevent user input from being interpreted as SQL code. Password hashing is a separate security control and does not prevent SQL injection.

## IDOR / broken object-level authorization

1. Sign in to the vulnerable app as Maya.
2. Visit `http://localhost:3456/profile/1002`; Jordan's profile is displayed.
3. Sign in as Maya on the secure app and visit
   `http://localhost:3457/profile/1002`; access is denied.

## Repeated login POSTs / rate-limit comparison

Run the bounded tester against each Docker service from the repository root.
Use identical options to compare results:

```powershell
docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-vulnerable:5000/login `
  --requests 12 --workers 2 --duration 10

docker compose --profile testing run --rm edutrack-load-tester `
  --url http://edutrack-secure:5000/login `
  --requests 12 --workers 2 --duration 10
```

The secure app should return HTTP 429 after its login limit is reached. The
tester uses one fixed fictional login and is restricted to this local project;
it is not a password-list or general-purpose load-testing tool.

## Stored cross-site scripting (XSS)

1. Sign in to the vulnerable app as Maya and open Announcements.
2. Post this content in course `COSC2627`:

   ```html
   <script>alert('EduTrack XSS demonstration')</script>
   ```

3. Open Announcements as Jordan in a second browser session; the harmless
   alert runs when the post is rendered.
4. Repeat on the secure app; the markup is displayed as text instead.

