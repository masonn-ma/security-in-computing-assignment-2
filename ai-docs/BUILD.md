# EduTrack — University LMS Security Demonstration Project

## 1. Project Overview

Build a small, web-based Learning Management System (LMS) called **EduTrack**, designed as a university-owned student portal.

The project is intended for an individual university cybersecurity assignment. Its primary purpose is to demonstrate four common web application vulnerabilities, analyse their behaviour, and compare vulnerable implementations against secured implementations.

The application should resemble a modern university LMS, with visual inspiration from RMIT University's branding and design language.

**Important:** This is a fictional educational project. Do not use actual RMIT logos, credentials, student records, or university infrastructure. Use fictional branding and sample data.

### Main objectives

1. Build a visually polished university LMS.
2. Implement four deliberately vulnerable features in one application.
3. Build a second, independent application implementing the same features with appropriate security controls.
4. Keep the backend simple, readable, and suitable for a beginner Python developer to understand.
5. Make it straightforward to compare vulnerable and secure implementations.
6. Provide a reproducible Docker environment for controlled security demonstrations and performance testing.

The project should prioritise readability, educational value, and functional correctness over architectural sophistication.

---

# 2. Technology Stack

Use the following technologies:

| Component | Technology |
| --- | --- |
| Backend | Python Flask |
| Database | SQLite |
| Database access | Python `sqlite3` |
| Frontend | HTML, CSS, vanilla JavaScript |
| Templating | Jinja2 |
| Application server | Gunicorn |
| Containerisation | Docker and Docker Compose |
| HTTP testing | Python `requests` |
| Rate limiting | Flask-Limiter or an equivalent Flask-compatible library |

### Technology restrictions

- Do not use React, Vue, Angular, or other frontend frameworks.
- Do not use SQLAlchemy or other ORM frameworks.
- Do not use Node.js for the backend.
- Avoid unnecessary third-party dependencies.
- Avoid complicated application architectures, microservices, and unnecessary abstractions.
- Prefer straightforward Flask routes and ordinary Python functions.
- Use SQLite rather than requiring an external database server.
- Do not introduce technologies that are unnecessary for the four security demonstrations.

The backend should be simple enough that a university IT student with basic Python knowledge can understand and modify it.

The frontend, however, should receive considerable attention to ensure the application looks polished.

---

# 3. Application Architecture

Create TWO completely independent applications.

## Application A: Vulnerable EduTrack

This application intentionally contains the four security vulnerabilities described in this specification.

Requirements:

- Implement the vulnerable behaviour directly.
- Keep the vulnerable code easy to locate and understand.
- Add comments identifying the vulnerability and explaining what makes the implementation insecure.
- Do not automatically apply the security measures used in the secure application.
- Do not obscure vulnerable behaviour behind complicated helper functions.
- Avoid introducing unrelated vulnerabilities.

This application is intended exclusively for controlled, local educational demonstrations.

## Application B: Secure EduTrack

This application must provide the same functionality and visual appearance as the vulnerable application.

However, each vulnerability must be addressed using an appropriate security measure.

Requirements:

- Implement security controls independently.
- Add comments explaining the security measures.
- Preserve equivalent functionality.
- Ensure the mitigation actually addresses the corresponding vulnerability.
- Avoid simply hiding vulnerable functionality in the frontend.

## Separation requirements

The two applications MUST:

1. Have separate Flask entry points.
2. Have separate backend source files.
3. Have separate dependencies files if necessary.
4. Run independently.
5. Not share backend code.
6. Not use a vulnerable/secure toggle.
7. Have equivalent database schemas and equivalent fictional test data.
8. Have nearly identical frontend layouts and functionality.
9. Use separate SQLite database files.
10. Be independently buildable and runnable.

The applications should be runnable simultaneously using different local ports.

For example:

| Application | Local address |
| --- | --- |
| Vulnerable | <http://localhost:3456> |
| Secure | <http://localhost:3457> |

Use Docker Compose to manage the two applications.

The vulnerable application must only be accessible through localhost. Do not expose it to the public internet or bind it to an externally accessible network interface.

## Suggested project structure

Use a relatively simple directory structure similar to the following:

```text
edutrack-security-project/
│
├── vulnerable/
│   ├── app.py
│   ├── database.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── database/
│   │   └── edutrack.db
│   ├── templates/
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
│
├── secure/
│   ├── app.py
│   ├── database.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── database/
│   │   └── edutrack.db
│   ├── templates/
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
│
├── load_tester/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── load_test.py
│
├── docker-compose.yml
├── README.md
└── documentation/
    └── attack-demonstrations.md
```

This structure is a guideline, not a requirement to create every listed file if it is unnecessary.

Keep the project reasonably compact.

---

# 4. Visual Design and Branding

## Design direction

The application should resemble a modern university LMS or student portal.

Use RMIT-inspired visual styling, but create fictional EduTrack branding.

The visual appearance should be closer to a modern university student portal than a generic cybersecurity dashboard.

## Colour palette

The overall appearance should be predominantly dark mode.

Suggested colours:

| Element | Colour |
| --- | --- |
| Main background | #121212 |
| Sidebar background | #191919 |
| Card background | #222222 |
| Secondary surfaces | #292929 |
| Primary accent | #E60028 |
| Primary text | #F5F5F5 |
| Secondary text | #A0A0A0 |
| Borders | #383838 |
| Success | #2EAD70 |
| Warning | #E5A63B |
| Error | #E05252 |

These colours are suggestions, not strict requirements. Maintain good contrast and visual consistency.

## General appearance

- Modern dark university dashboard.
- Red accent colour inspired by RMIT's visual identity.
- Clean sans-serif typography.
- Consistent spacing and alignment.
- Rounded cards and subtle borders.
- Subtle shadows rather than excessive glow effects.
- Responsive layout.
- Smooth hover and transition effects.
- Clear navigation hierarchy.
- Consistent iconography.
- Well-designed buttons, forms, tables, and notifications.

Avoid making the application look like a generic cybersecurity hacking dashboard. It should look like an actual university student portal.

## Dashboard layout

The main dashboard should include:

### Sidebar

- EduTrack branding.
- Dashboard.
- My Courses.
- Announcements.
- My Profile.
- Settings.
- Logout.

### Top navigation bar

- Page title or breadcrumb.
- Search field (visual or functional, if straightforward).
- Notification icon.
- Student profile/avatar.

### Dashboard content

Include:

- Welcome message.
- Student information.
- Course cards.
- Recent announcements.
- Upcoming activities or deadlines (fictional).
- Small statistics such as enrolled courses.

The dashboard should look sufficiently complete without implementing unnecessary LMS functionality.

---

# 5. Core Functional Requirements

Keep the application small. Only implement features necessary to support the security demonstrations.

## 5.1 Authentication

Implement a basic student login and logout system.

Requirements:

- Username and password fields.
- Login form.
- Basic session-based authentication.
- Redirect to the dashboard after successful login.
- Logout functionality.
- Fictional student accounts.
- Appropriate feedback for invalid login attempts.

Do not implement university SSO, OAuth, MFA, or other complicated authentication systems.

The vulnerable and secure applications should use the same sample accounts.

Both applications must use the same password-hashing algorithm and configuration for their stored passwords. The vulnerable application must not use plaintext passwords simply to make SQL injection easier to demonstrate.

## 5.2 Student Dashboard

After authentication, students should see a dashboard containing:

- Welcome message.
- Student name and ID.
- Enrolled courses.
- Recent announcements.
- Basic student information.

## 5.3 Courses

Create a simple course listing page.

Each course should contain:

- Course code.
- Course name.
- Short description.
- Lecturer name.
- Semester information.

Students should be able to view their enrolled courses.

No assignment submission, grading, video streaming, or complex course management functionality is necessary.

## 5.4 Student Profile

Create a profile page containing:

- Student ID.
- Full name.
- University email.
- Degree/program.
- Enrolled courses.

The profile page will be used for the IDOR demonstration.

## 5.5 Announcements

Create a basic announcements or discussion page.

Students should be able to:

- View course announcements or discussion posts.
- See the post title, author, content, and publication date.
- Submit a new discussion post using a simple form.

The feature does not need a complicated lecturer/student permission system. Keep it simple and focus on the stored XSS demonstration.

This feature will be used for the stored XSS demonstration.

---

# 6. Required Security Demonstrations

Implement exactly four primary attack scenarios.

Each scenario must have:

1. A vulnerable implementation.
2. A secure implementation.
3. A clear demonstration scenario.
4. An explanation of the vulnerability.
5. A corresponding mitigation.

The implementations should be realistic educational examples rather than exaggerated or artificial vulnerabilities.

## Attack 1: SQL Injection

**Target:** Student login functionality.

**Classification:** CWE-89 — Improper Neutralization of Special Elements used in an SQL Command.

### Vulnerable implementation

Implement a deliberately vulnerable login query using Python's SQLite interface.

The vulnerable implementation should demonstrate unsafe construction of SQL queries using user-controlled input.

Requirements:

- Use straightforward SQL query construction.
- Keep the vulnerable query easy to identify.
- Allow a controlled SQL injection demonstration to manipulate the intended query logic or retrieve unintended query results.
- Document exactly what the demonstration payload does.
- Use a local fictional database only.

The purpose is to demonstrate how unsafe SQL construction allows user-controlled input to alter SQL query behaviour.

Do not claim that an authentication bypass occurs unless the actual implementation and test demonstrate it.

### Secure implementation

Implement parameterised SQL queries using SQLite's supported parameter substitution.

Additional requirements:

- Do not concatenate user input into SQL statements.
- Keep authentication logic straightforward.
- Use the same password-hashing algorithm and configuration as the vulnerable application.
- Verify passwords against their stored hashes.
- Ensure SQL injection payloads are treated as ordinary input.

The secure implementation should demonstrate why parameterised queries prevent SQL injection.

Do not confuse password hashing with SQL injection prevention: they address different security concerns.

### Comparison requirement

The primary security difference between the two implementations should be their SQL query construction and handling of untrusted input.

Do not weaken password storage in the vulnerable implementation to manufacture a successful SQL injection demonstration.

If the selected SQL injection proof of concept is incompatible with password hashing, choose a demonstration that shows query manipulation or unintended record retrieval while retaining the normal password-verification process.

---

## Attack 2: IDOR / Broken Access Control

**Target:** Student profile page.

**Classification:** CWE-639 — Authorization Bypass Through User-Controlled Key.

### Vulnerable implementation

Create a profile route similar to:

`/profile/<student_id>`

The vulnerable implementation should retrieve a student profile based on the ID supplied in the URL without verifying that the authenticated student is authorised to access that record.

Demonstration scenario:

1. Student A logs into the application.
2. Student A visits their own profile.
3. Student A modifies the student ID in the URL.
4. The application displays Student B's profile without checking ownership.

Use fictional student accounts and records.

### Secure implementation

The secure application must implement object-level authorisation.

Requirements:

- Authenticate the current student.
- Verify that the requested profile belongs to the authenticated student.
- Reject unauthorised access.
- Do not rely on hiding or randomising student IDs as the primary security measure.

An appropriate HTTP 403 or 404 response is acceptable.

The security check must occur on the server side.

---

## Attack 3: HTTP POST Flood / Application-Layer Denial of Service

**Target:** Student login endpoint (`POST /login`).

**Classification:** Application-layer Denial of Service (DoS).

### Vulnerable implementation

Demonstrate how a high volume of HTTP POST requests directed at the login endpoint can degrade application availability.

The attack must specifically use HTTP POST requests containing fictional login credentials.

Requirements:

- Implement a normal login POST endpoint.
- The endpoint should process submitted credentials and perform the ordinary authentication workflow.
- Provide a separate, controlled Python load-testing script.
- Measure request count, HTTP response codes, failed requests, and response times.
- Make it possible to observe application performance under a controlled POST workload.

Do not implement brute force or credential stuffing as the primary attack. The objective is to demonstrate request-volume-based application-layer denial of service, not password guessing.

### Testing environment

Use Docker with resource-constrained application containers.

The architecture should contain:

- Target container: Flask application running behind Gunicorn.
- Testing container: Python script generating bounded HTTP POST requests.
- Docker Compose network: Allows the testing container to reach the target using its service name.

Example target:

`http://edutrack-vulnerable:5000/login`

The testing script must also support selecting the secure application as its target.

### Testing safety requirements

- Only test the local Docker environment.
- Use fictional credentials and test accounts.
- Set strict request-count and duration limits.
- Use bounded concurrency.
- Set connection and read timeouts.
- Do not implement an unrestricted infinite request loop.
- Do not target external websites or public infrastructure.
- Do not attempt to overwhelm the host machine outside the configured container limits.

### Authentication workload consistency

For a fair comparison:

- Use identical password-hashing algorithms and parameters in both applications.
- Use equivalent login request payloads.
- Ensure ordinary failed login attempts follow the expected password-verification workflow.
- Keep the database contents equivalent.
- Do not artificially make one application perform more computational work than the other.
- Document any unavoidable differences in processing.

Password hashing is computationally expensive by design, so it may influence the results. Keep it consistent between the applications.

### Secure implementation

Implement appropriate request controls, including:

- Rate limiting on the login POST endpoint.
- HTTP 429 responses when limits are exceeded.
- Appropriate request handling and timeouts.

Use a simple Flask-compatible rate-limiting library if appropriate.

The secure implementation should demonstrate how rate limiting affects the controlled POST workload.

Do not claim that application-level rate limiting completely prevents distributed denial-of-service attacks.

### Experimental comparison

Support these conditions:

1. Vulnerable application under normal login traffic.
2. Vulnerable application under a controlled POST workload.
3. Secure application under the identical POST workload.

Keep Docker resource limits and testing parameters consistent.

Collect:

- Total requests attempted.
- Successful HTTP responses.
- HTTP 400 responses, where applicable.
- HTTP 401 responses, where applicable.
- HTTP 429 responses.
- HTTP 500-series responses.
- Timed-out requests.
- Other connection failures.
- Average response time.
- Minimum response time.
- Maximum response time.

Distinguish between failed authentication responses and infrastructure or server failures.

Document the testing configuration so results are reproducible.

Do not assume that the secure application must always have lower response times. Rate limiting primarily controls request acceptance, rather than making individual requests inherently faster.

---

## Attack 4: Stored Cross-Site Scripting (XSS)

**Target:** Course announcements or discussion posts.

**Classification:** CWE-79 — Improper Neutralization of Input During Web Page Generation.

### Vulnerable implementation

Create an announcement or discussion feature that stores user-submitted content in SQLite.

The vulnerable implementation should demonstrate stored XSS.

Demonstration scenario:

1. Student A submits a discussion post containing a harmless JavaScript test payload.
2. The content is stored in the database.
3. Student B opens the discussion page.
4. The browser executes the injected JavaScript when rendering the post.

Use a harmless proof-of-concept payload, such as a JavaScript alert displaying a message.

Do not include cookie theft, credential theft, data exfiltration, or external network communication.

The vulnerable rendering behaviour should be easy to locate in the source code.

### Secure implementation

Implement appropriate output encoding using Jinja2's normal autoescaping behaviour.

Requirements:

- Never mark untrusted announcement content as safe.
- Do not disable Jinja2 autoescaping.
- Do not rely solely on input validation.
- Preserve legitimate announcement text.
- Consider Content Security Policy (CSP) as an additional defence-in-depth measure, not a replacement for output encoding.

The secure implementation should display the harmless test payload as text rather than executing it.

---

# 7. Database Design

Use SQLite.

Keep the schema simple and consistent across both applications.

Suggested tables:

## students

| Column | Type | Description |
| --- | --- | --- |
| student_id | INTEGER | Primary key |
| username | TEXT | Login username |
| password_hash | TEXT | Stored password hash |
| full_name | TEXT | Student name |
| email | TEXT | University email |
| program | TEXT | Degree/program |

## courses

| Column | Type | Description |
| --- | --- | --- |
| course_id | INTEGER | Primary key |
| course_code | TEXT | Course identifier |
| course_name | TEXT | Course title |
| description | TEXT | Course description |
| lecturer | TEXT | Lecturer name |
| semester | TEXT | Semester |

## enrollments

| Column | Type | Description |
| --- | --- | --- |
| enrollment_id | INTEGER | Primary key |
| student_id | INTEGER | Student reference |
| course_id | INTEGER | Course reference |

## announcements

| Column | Type | Description |
| --- | --- | --- |
| announcement_id | INTEGER | Primary key |
| course_id | INTEGER | Course reference |
| author_id | INTEGER | Student reference |
| title | TEXT | Post title |
| content | TEXT | Post content |
| created_at | DATETIME | Publication timestamp |

Use SQLite foreign keys where appropriate.

Provide an initialisation script that creates the database and inserts fictional sample data.

### Database consistency requirements

Both applications must have:

- The same database schema.
- Equivalent fictional student records.
- Equivalent courses and enrollments.
- Equivalent announcement records.
- Equivalent login credentials.
- The same password-hashing algorithm and configuration.

However, each application must use its own independent database file.

Suggested locations:

```text
vulnerable/database/edutrack.db
secure/database/edutrack.db
```

Do not mount the same SQLite database file into both application containers.

This ensures that testing the vulnerable application cannot accidentally modify the secure application's database.

Do not include real personal information.

---

# 8. Code Quality and Readability

This is a particularly important requirement.

The application is being built for a student who intends to personally inspect, understand, and modify the security implementations.

Therefore:

- Use descriptive variable and function names.
- Keep functions relatively short.
- Avoid unnecessary abstraction.
- Use straightforward Python.
- Use simple SQL statements.
- Add comments explaining important operations.
- Avoid excessive defensive programming in the vulnerable version.
- Keep the secure version readable rather than excessively sophisticated.
- Avoid unnecessary design patterns.
- Do not introduce features that are unrelated to the four attack scenarios.

The vulnerable and secure code should be easy to compare.

For example, keep corresponding routes and functions similarly named where practical.

Do not make the entire application a single enormous Python file. Equally, do not split it into dozens of unnecessary files.

Aim for a small, understandable project.

### Important distinction

The vulnerable application should contain the specific intended vulnerabilities, not arbitrary poor coding practices everywhere.

The secure application should address those vulnerabilities without unnecessarily changing unrelated application behaviour.

---

# 9. Docker Implementation

Docker is required for running both applications and conducting the controlled HTTP POST flood experiment.

Provide Dockerfiles and Docker Compose configuration.

## 9.1 Container architecture

Create the following containers:

| Container | Purpose |
| --- | --- |
| `edutrack-vulnerable` | Runs the vulnerable Flask application |
| `edutrack-secure` | Runs the secure Flask application |
| `edutrack-load-tester` | Runs the controlled HTTP POST testing script |

Use Docker Compose to manage the containers and their internal network.

Both application containers should run Gunicorn rather than Flask's development server.

## 9.2 Port configuration

Expose the applications through localhost:

- Vulnerable application: `127.0.0.1:3456`
- Secure application: `127.0.0.1:3457`

Inside their respective containers, the applications should listen on port `5000`.

The load-testing container must communicate with the applications using their Docker Compose service names and internal ports, not `localhost`.

Example targets:

```text
http://edutrack-vulnerable:5000/login
http://edutrack-secure:5000/login
```

The load tester should be configurable to test either application.

The vulnerable application must not be exposed through an externally accessible network interface.

## 9.3 Docker networking

Create an internal Docker Compose network that allows the load tester to communicate with both application containers.

Requirements:

- The load tester can reach the vulnerable application using its service name.
- The load tester can reach the secure application using its service name.
- The host browser can access both applications using their respective localhost ports.
- The load tester must not accidentally send requests to itself.
- Do not route the load-testing traffic through an unnecessary external network.

Explain the difference between `localhost` inside a container and the host machine in the README.

## 9.4 Resource constraints

Configure CPU and memory limits for the application containers.

The resource limits must be adjustable through Docker Compose so that different experimental conditions can be tested.

Use consistent resource limits when comparing vulnerable and secure applications.

Document the configured limits.

Do not assume that CPU or memory constraints automatically produce a particular performance outcome. Verify the actual behaviour through testing.

## 9.5 Load-testing configuration

The load tester must support configurable:

- Target application URL.
- Number of POST requests.
- Number of concurrent workers.
- Maximum test duration.
- Connection timeout.
- Read timeout.
- Login request payload.

The script should generate HTTP POST requests containing fictional login credentials.

Use bounded requests and concurrency. Never run an unrestricted infinite loop.

Collect:

- Total requests attempted.
- Successful HTTP responses.
- HTTP 400 responses.
- HTTP 401 responses.
- HTTP 429 responses.
- Other HTTP errors.
- Failed connections.
- Timed-out requests.
- Average response time.
- Minimum response time.
- Maximum response time.

The script should produce a readable summary after each test.

Do not implement password guessing or credential stuffing. Use a fixed test payload so the experiment measures request volume rather than password-guessing behaviour.

## 9.6 Experimental conditions

Support these testing conditions:

1. Normal baseline: Application receives a small number of ordinary login requests.
2. Vulnerable application: Controlled HTTP POST workload.
3. Secure application: Identical controlled HTTP POST workload.

Keep the testing parameters and Docker resource limits consistent.

Document any differences in server configuration that may affect the results.

If the secure application's rate limiter rejects requests before password verification, make this clear when interpreting the results.

## 9.7 Docker commands and documentation

The README must include the exact commands required to:

- Build the Docker images.
- Start both applications.
- Start the load-testing container.
- Run a controlled POST test.
- Select the vulnerable or secure target.
- Stop the containers.
- Remove containers.
- Rebuild after source-code changes.
- Inspect application logs.
- Inspect container resource usage.

Also explain how to access each application from a browser.

## 9.8 Verification

Before considering Docker setup complete, verify:

- Both applications run simultaneously.
- Both are accessible through their respective localhost ports.
- The load tester can reach both targets through the internal Docker network.
- The load tester does not mistakenly send requests to itself.
- Container resource limits are applied.
- The test terminates after its configured request limit or duration.
- Results can be reproduced using the same configuration.

---

# 10. Documentation and Demonstration Support

Create a README.md containing:

1. Project overview.
2. Technology stack.
3. Project directory structure.
4. Prerequisites.
5. Installation instructions.
6. Docker setup.
7. How to launch both applications.
8. Sample login credentials.
9. Database initialisation.
10. Instructions for demonstrating each vulnerability.
11. Instructions for testing the corresponding secure implementation.
12. Instructions for running the HTTP POST flood experiment.
13. Important safety limitations.

Also create `documentation/attack-demonstrations.md`.

For each attack, document:

- Attack name.
- Vulnerability classification and CWE identifier.
- Affected application feature.
- Vulnerable implementation location.
- Secure implementation location.
- Demonstration procedure.
- Expected vulnerable behaviour.
- Expected secure behaviour.
- Relevant security mitigation.

The documentation should help a student understand the code, not simply tell them which buttons to press.

## Experimental documentation

For the POST flood experiment, document:

- Docker CPU and memory limits.
- Gunicorn configuration.
- Number of requests.
- Concurrency.
- Test duration.
- Request payload.
- Timeout settings.
- Rate-limiting configuration.
- Measured response statistics.

Do not fabricate performance results. Results must come from actual test execution.

---

# 11. Expected Deliverables

The completed project should contain:

- [ ] Vulnerable Flask application.
- [ ] Secure Flask application.
- [ ] Equivalent frontend designs.
- [ ] Dark RMIT-inspired visual theme.
- [ ] Student login and logout.
- [ ] Student dashboard.
- [ ] Course listing.
- [ ] Student profile.
- [ ] Course announcements or discussion posts.
- [ ] SQL injection demonstration.
- [ ] IDOR demonstration.
- [ ] Controlled HTTP POST flood demonstration.
- [ ] Stored XSS demonstration.
- [ ] Corresponding secure implementations.
- [ ] Equivalent SQLite database schemas.
- [ ] Separate SQLite database files.
- [ ] Database initialisation scripts.
- [ ] Dockerfiles.
- [ ] Docker Compose configuration.
- [ ] Separate load-testing container.
- [ ] README.md.
- [ ] Attack demonstration documentation.

---

# 12. Development Order

Please follow this development order.

## Phase 1 — Project structure and database

Establish:

- Directory structure.
- Dependencies.
- Database schema.
- Sample student accounts.
- Database initialisation scripts.
- Docker configuration.

Ensure that the two applications use equivalent but independent databases.

## Phase 2 — Vulnerable application

Build the complete vulnerable application first.

Implement:

- Login and logout.
- Student dashboard.
- Course listing.
- Student profiles.
- Discussion posts or announcements.
- SQL injection demonstration.
- IDOR demonstration.
- HTTP POST flood testing endpoint.
- Stored XSS demonstration.

Make sure all four attack demonstrations work in the controlled local environment.

Do not proceed by silently adding security controls to the vulnerable application.

## Phase 3 — Secure application

Build the independent secure application.

Preserve:

- Same features.
- Same database schema.
- Equivalent sample data.
- Same login credentials.
- Same visual appearance.

Implement the appropriate security controls for all four vulnerabilities.

## Phase 4 — Docker testing environment

Complete:

- Dockerfiles.
- Docker Compose configuration.
- Container networking.
- Port mappings.
- Resource constraints.
- Load-testing container.
- Controlled POST testing script.

Verify that both applications can be tested independently.

## Phase 5 — Frontend refinement

Polish the interface.

Ensure:

- Both applications look nearly identical.
- Responsive behaviour works.
- Forms and navigation work.
- Visual styling remains consistent.
- The dark theme is applied throughout the application.

## Phase 6 — Verification

Test both applications and confirm that:

- All ordinary LMS functionality works.
- SQL injection behaves as documented in the vulnerable application.
- Parameterised queries prevent the corresponding SQL injection in the secure application.
- IDOR is reproducible in the vulnerable application.
- The secure application rejects unauthorised profile access.
- The controlled HTTP POST workload can be executed against both applications.
- Rate limiting behaves as expected in the secure application.
- Stored XSS executes in the vulnerable application using the harmless test payload.
- The secure application renders the payload as text.
- Both applications can run simultaneously.
- The Docker experiment is repeatable.
- The documentation matches the actual source code.

Do not claim a vulnerability has been fixed unless it has been tested.

---

# 13. Important Development Instructions

The primary goal is to produce a small, visually polished educational LMS with a simple and understandable backend.

Do not overengineer the project.

Do not add unnecessary features.

Do not automatically implement advanced security controls in the vulnerable application.

Do not make the vulnerable implementation artificially unrealistic merely to simplify attack demonstrations.

Do not sacrifice password-storage practices to demonstrate SQL injection.

Do not use different database schemas, password-hashing configurations, or test conditions that would make comparisons misleading.

Do not fabricate experimental results.

The vulnerable implementation should be intentionally simple and educational, while the secure implementation should clearly demonstrate the relevant security improvements.

Prioritise:

1. Source-code readability.
2. Functional correctness.
3. Accurate vulnerability demonstrations.
4. Independent vulnerable and secure implementations.
5. Reproducible Docker testing.
6. A polished and consistent user interface.

**Final objective:** Deliver two independent, visually equivalent university LMS applications that allow a student to study four web application vulnerabilities, inspect their underlying Python implementations, and evaluate the effectiveness of corresponding security controls.
