"""Send a bounded, fixed-payload POST workload to a local EduTrack login."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
from statistics import mean
from threading import Lock
from time import monotonic, perf_counter
from urllib.parse import urlparse

import requests


ALLOWED_HOSTS = {
    "127.0.0.1",
    "localhost",
    "edutrack-vulnerable",
    "edutrack-secure",
}
ALLOWED_PORTS = {3456, 3457, 5000, 5001}
MAX_REQUESTS = 500
MAX_WORKERS = 10
MAX_DURATION_SECONDS = 120


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Run a bounded POST test against a local EduTrack login endpoint."
    )
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:5000/login",
        help="Local EduTrack /login URL (default: http://127.0.0.1:5000/login).",
    )
    parser.add_argument(
        "--requests",
        type=int,
        default=20,
        help=f"Maximum POST requests, from 1 to {MAX_REQUESTS} (default: 20).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        help=f"Concurrent workers, from 1 to {MAX_WORKERS} (default: 2).",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=15,
        help=f"Maximum run time in seconds, from 1 to {MAX_DURATION_SECONDS}.",
    )
    parser.add_argument(
        "--connect-timeout",
        type=float,
        default=2,
        help="Connection timeout in seconds (maximum 10).",
    )
    parser.add_argument(
        "--read-timeout",
        type=float,
        default=5,
        help="Response timeout in seconds (maximum 20).",
    )
    parser.add_argument("--username", default="maya.chen")
    parser.add_argument(
        "--password",
        default="NotTheDemoPassword!2026",
        help="One fixed fictional password reused for every request; not a password list.",
    )
    return parser.parse_args()


def validate_arguments(arguments):
    parsed_url = urlparse(arguments.url)
    if (
        parsed_url.scheme != "http"
        or parsed_url.hostname not in ALLOWED_HOSTS
        or parsed_url.port not in ALLOWED_PORTS
        or parsed_url.path != "/login"
        or parsed_url.query
        or parsed_url.fragment
        or parsed_url.username
        or parsed_url.password
    ):
        raise ValueError(
            "Target must be an HTTP /login URL on localhost or an EduTrack "
            "Compose service and an allowed local port."
        )
    if not 1 <= arguments.requests <= MAX_REQUESTS:
        raise ValueError(f"--requests must be between 1 and {MAX_REQUESTS}.")
    if not 1 <= arguments.workers <= MAX_WORKERS:
        raise ValueError(f"--workers must be between 1 and {MAX_WORKERS}.")
    if not 1 <= arguments.duration <= MAX_DURATION_SECONDS:
        raise ValueError(
            f"--duration must be between 1 and {MAX_DURATION_SECONDS} seconds."
        )
    if not 0 < arguments.connect_timeout <= 10:
        raise ValueError("--connect-timeout must be greater than 0 and at most 10.")
    if not 0 < arguments.read_timeout <= 20:
        raise ValueError("--read-timeout must be greater than 0 and at most 20.")


def record_request(url, payload, deadline, connect_timeout, read_timeout):
    if monotonic() >= deadline:
        return None

    started_at = perf_counter()
    try:
        response = requests.post(
            url,
            data=payload,
            timeout=(connect_timeout, read_timeout),
            allow_redirects=False,
        )
        elapsed_ms = (perf_counter() - started_at) * 1000
        return {
            "status": response.status_code,
            "elapsed_ms": elapsed_ms,
            "failure": None,
        }
    except requests.exceptions.Timeout:
        return {
            "status": None,
            "elapsed_ms": (perf_counter() - started_at) * 1000,
            "failure": "timeout",
        }
    except requests.exceptions.ConnectionError:
        return {
            "status": None,
            "elapsed_ms": (perf_counter() - started_at) * 1000,
            "failure": "connection",
        }
    except requests.exceptions.RequestException:
        return {
            "status": None,
            "elapsed_ms": (perf_counter() - started_at) * 1000,
            "failure": "other",
        }


def run_test(arguments):
    validate_arguments(arguments)
    payload = {"username": arguments.username, "password": arguments.password}
    deadline = monotonic() + arguments.duration
    results = []
    reserved_requests = 0
    lock = Lock()

    def run_worker():
        nonlocal reserved_requests
        while monotonic() < deadline:
            with lock:
                if reserved_requests >= arguments.requests:
                    return
                reserved_requests += 1

            result = record_request(
                arguments.url,
                payload,
                deadline,
                arguments.connect_timeout,
                arguments.read_timeout,
            )
            if result is not None:
                with lock:
                    results.append(result)

    with ThreadPoolExecutor(max_workers=arguments.workers) as executor:
        futures = [
            executor.submit(run_worker) for _ in range(arguments.workers)
        ]
        for future in as_completed(futures):
            future.result()

    completed_results = [result for result in results if result is not None]
    return completed_results


def print_summary(arguments, results):
    statuses = Counter(
        result["status"] for result in results if result["status"] is not None
    )
    failures = Counter(
        result["failure"] for result in results if result["failure"] is not None
    )
    response_times = [result["elapsed_ms"] for result in results]
    successful = sum(
        count for status, count in statuses.items() if 200 <= status < 300
    )
    redirects = sum(
        count for status, count in statuses.items() if 300 <= status < 400
    )
    bad_requests = statuses[400]
    unauthorized = statuses[401]
    rate_limited = statuses[429]
    server_errors = sum(
        count for status, count in statuses.items() if status >= 500
    )
    other_http_errors = sum(
        count
        for status, count in statuses.items()
        if status >= 400 and status not in {400, 401, 429} and status < 500
    )

    print("\nEduTrack controlled POST test")
    print(f"Target:                    {arguments.url}")
    print(f"Configured request cap:    {arguments.requests}")
    print(f"Configured worker count:   {arguments.workers}")
    print(f"Configured duration cap:   {arguments.duration:g} seconds")
    print(f"Requests attempted:        {len(results)}")
    print(f"2xx responses:             {successful}")
    print(f"Redirect responses:        {redirects}")
    print(f"HTTP 400 responses:        {bad_requests}")
    print(f"HTTP 401 responses:        {unauthorized}")
    print(f"HTTP 429 responses:        {rate_limited}")
    print(f"Other HTTP 4xx responses:  {other_http_errors}")
    print(f"HTTP 5xx responses:        {server_errors}")
    print(f"Timed-out requests:        {failures['timeout']}")
    print(f"Connection failures:       {failures['connection']}")
    print(f"Other request failures:    {failures['other']}")
    if response_times:
        print(f"Average response time:     {mean(response_times):.2f} ms")
        print(f"Minimum response time:     {min(response_times):.2f} ms")
        print(f"Maximum response time:     {max(response_times):.2f} ms")
    else:
        print("Response time statistics: no requests completed")
    print("\nAuthentication uses one repeated fictional payload; this is not a")
    print("password-guessing test. Results describe this local run only.")


def main():
    arguments = parse_arguments()
    try:
        results = run_test(arguments)
    except ValueError as error:
        raise SystemExit(str(error))
    print_summary(arguments, results)


if __name__ == "__main__":
    main()
