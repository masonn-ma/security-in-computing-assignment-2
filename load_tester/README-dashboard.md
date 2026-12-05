# EduTrack live load-test dashboard

This is a bounded local demonstration tool for the two EduTrack Docker Compose services.
It is not an unrestricted load generator and cannot guarantee that a service will become unavailable.

## Requirements

- Windows with Docker Desktop running
- Docker Compose v2
- Python 3.10+
- Run commands from the repository root (the folder containing `docker-compose.yml`)

## Install host dashboard dependencies

```powershell
py -m pip install -r load_tester/host-requirements.txt
```

## Start the dashboard

```powershell
py load_tester/dashboard.py
```

Choose either Vulnerable or Secure EduTrack. The dashboard:
- starts both Compose applications and waits for their health checks;
- builds the existing `edutrack-load-tester` image;
- runs a bounded POST test against the selected internal service;
- displays HTTP outcomes, response latency, host-side availability probes, Docker health, CPU and memory;
- stops the test when `Q` or `Ctrl+C` is pressed.

## Safety limits

The test runner retains strict local target allowlists and caps:
- 500 total POST requests;
- 4 workers when launched from the dashboard (the runner itself allows at most 10);
- 120 seconds maximum duration;
- 5 requests/second maximum average rate;
- bounded connection and response timeouts.

Use only against this local EduTrack lab. The tool deliberately does not provide an unlimited/indefinite mode. An HTTP 429 means rate limiting is working; it does not itself indicate an outage. The dashboard's independent HTTP probe and Docker health state help distinguish rate limiting from availability loss.

## Existing Compose command compatibility

The `edutrack-load-tester` service continues to use `load_test.py` as its entry point. Existing bounded `docker compose run` commands remain compatible; the optional `--rate` argument defaults to 2 requests/second.
