"""Bounded POST workload for an isolated EduTrack login demonstration."""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean
from threading import Lock
from time import monotonic, perf_counter, sleep
from urllib.parse import urlparse

import requests


ALLOWED_TARGETS = {
    "127.0.0.1": {3456, 3457, 3458, 5000, 5001},
    "localhost": {3456, 3457, 3458, 5000, 5001},
    "edutrack-vulnerable": {5000},
    "edutrack-secure-waf": {8080},
    "edutrack-patched-waf": {8080},
}
MAX_REQUESTS = 500
MAX_WORKERS = 10
MAX_DURATION_SECONDS = 120
MAX_REQUEST_RATE = 5


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Run a bounded POST test against a local EduTrack login endpoint."
    )
    parser.add_argument("--url", default="http://edutrack-vulnerable:5000/login")
    parser.add_argument("--requests", type=int, default=60)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--duration", type=float, default=30)
    parser.add_argument("--rate", type=float, default=2,
                        help=f"Maximum average request rate, 0.1 to {MAX_REQUEST_RATE} requests/second.")
    parser.add_argument("--connect-timeout", type=float, default=2)
    parser.add_argument("--read-timeout", type=float, default=5)
    parser.add_argument("--username", default="maya.chen")
    parser.add_argument("--password", default="NotTheDemoPassword!2026")
    parser.add_argument("--json-progress", action="store_true",
                        help="Emit one JSON progress record per completed request.")
    return parser.parse_args()


def validate_arguments(args):
    parsed = urlparse(args.url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in ALLOWED_TARGETS
        or parsed.port not in ALLOWED_TARGETS[parsed.hostname]
        or parsed.path != "/login"
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise ValueError(
            "Target must be an HTTP /login URL on localhost or an EduTrack Compose service."
        )
    if not 1 <= args.requests <= MAX_REQUESTS:
        raise ValueError(f"--requests must be between 1 and {MAX_REQUESTS}.")
    if not 1 <= args.workers <= MAX_WORKERS:
        raise ValueError(f"--workers must be between 1 and {MAX_WORKERS}.")
    if not 1 <= args.duration <= MAX_DURATION_SECONDS:
        raise ValueError(f"--duration must be between 1 and {MAX_DURATION_SECONDS} seconds.")
    if not 0.1 <= args.rate <= MAX_REQUEST_RATE:
        raise ValueError(f"--rate must be between 0.1 and {MAX_REQUEST_RATE} requests/second.")
    if not 0 < args.connect_timeout <= 10:
        raise ValueError("--connect-timeout must be greater than 0 and at most 10.")
    if not 0 < args.read_timeout <= 20:
        raise ValueError("--read-timeout must be greater than 0 and at most 20.")


def emit_progress(args, record):
    if args.json_progress:
        print(json.dumps(record, separators=(",", ":")), flush=True)


def record_request(url, payload, deadline, connect_timeout, read_timeout):
    if monotonic() >= deadline:
        return None

    started = perf_counter()
    try:
        response = requests.post(
            url,
            data=payload,
            timeout=(connect_timeout, read_timeout),
            allow_redirects=False,
        )
        elapsed = (perf_counter() - started) * 1000
        status = response.status_code
        response.close()
        return {"status": status, "elapsed_ms": elapsed, "failure": None}
    except requests.exceptions.Timeout:
        return {"status": None, "elapsed_ms": (perf_counter() - started) * 1000, "failure": "timeout"}
    except requests.exceptions.ConnectionError:
        return {"status": None, "elapsed_ms": (perf_counter() - started) * 1000, "failure": "connection"}
    except requests.exceptions.RequestException:
        return {"status": None, "elapsed_ms": (perf_counter() - started) * 1000, "failure": "other"}


def run_test(args):
    validate_arguments(args)
    payload = {"username": args.username, "password": args.password}
    started_at = monotonic()
    deadline = started_at + args.duration
    results = []
    reserved = 0
    lock = Lock()

    def worker():
        nonlocal reserved
        while True:
            with lock:
                if reserved >= args.requests:
                    return
                request_number = reserved
                reserved += 1
                scheduled_at = started_at + request_number / args.rate

            delay = scheduled_at - monotonic()
            if delay > 0:
                if scheduled_at >= deadline:
                    return
                sleep(delay)
            if monotonic() >= deadline:
                return

            result = record_request(
                args.url, payload, deadline, args.connect_timeout, args.read_timeout
            )
            if result is None:
                return

            with lock:
                results.append(result)
                completed = len(results)

            emit_progress(args, {
                "type": "progress",
                "completed": completed,
                "request_cap": args.requests,
                "elapsed_s": round(monotonic() - started_at, 2),
                **result,
            })

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(worker) for _ in range(args.workers)]
        for future in as_completed(futures):
            future.result()

    elapsed_s = max(monotonic() - started_at, 0.001)
    statuses = Counter(r["status"] for r in results if r["status"] is not None)
    failures = Counter(r["failure"] for r in results if r["failure"] is not None)
    timings = [r["elapsed_ms"] for r in results]
    summary = {
        "type": "summary",
        "completed": len(results),
        "elapsed_s": round(elapsed_s, 2),
        "requests_per_second": round(len(results) / elapsed_s, 2),
        "statuses": {str(k): v for k, v in statuses.items()},
        "failures": dict(failures),
        "average_ms": round(mean(timings), 2) if timings else None,
        "min_ms": round(min(timings), 2) if timings else None,
        "max_ms": round(max(timings), 2) if timings else None,
    }
    emit_progress(args, summary)
    return summary


def main():
    args = parse_arguments()
    try:
        summary = run_test(args)
    except ValueError as exc:
        raise SystemExit(str(exc))
    if not args.json_progress:
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
