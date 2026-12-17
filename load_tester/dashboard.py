"""Windows-host Rich dashboard for bounded, local EduTrack POST tests.

Run from the repository root:
    py -m pip install -r load_tester/host-requirements.txt
    py load_tester/dashboard.py
"""

import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import requests
from rich import box
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


console = Console()
ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = ROOT / "docker-compose.yml"

TARGETS = {
    "1": {
        "label": "Vulnerable EduTrack",
        "service": "edutrack-vulnerable",
        "internal_url": "http://edutrack-vulnerable:5000/login",
        "host_url": "http://127.0.0.1:3456/login",
    },
    "2": {
        "label": "Secure EduTrack via WAF",
        "service": "edutrack-secure-waf",
        "internal_url": "http://edutrack-secure-waf:8080/login",
        "host_url": "http://127.0.0.1:3457/login",
    },
    "3": {
        "label": "Patched EduTrack via WAF",
        "service": "edutrack-patched-waf",
        "internal_url": "http://edutrack-patched-waf:8080/login",
        "host_url": "http://127.0.0.1:3458/login",
        "requires_patch": True,
    },
}

MAX_REQUESTS = 500
MAX_DURATION = 120
MAX_RATE = 5.0
MAX_WORKERS = 4


def compose(*args, capture=True, check=False):
    command = ["docker", "compose", "-f", str(COMPOSE_FILE), *args]
    return subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=capture,
        check=check,
    )


def ask_bounded_int(prompt, default, minimum, maximum):
    while True:
        raw = console.input(f"{prompt} [{default}]: ").strip()
        if not raw:
            return default
        try:
            value = int(raw)
            if minimum <= value <= maximum:
                return value
        except ValueError:
            pass
        console.print(f"[yellow]Enter a whole number from {minimum} to {maximum}.[/yellow]")


def ask_bounded_float(prompt, default, minimum, maximum):
    while True:
        raw = console.input(f"{prompt} [{default}]: ").strip()
        if not raw:
            return default
        try:
            value = float(raw)
            if minimum <= value <= maximum:
                return value
        except ValueError:
            pass
        console.print(f"[yellow]Enter a number from {minimum} to {maximum}.[/yellow]")


def choose_target():
    console.print(Panel(
        "[bold]1[/bold]  Vulnerable EduTrack  [dim](localhost:3456)[/dim]\n"
        "[bold]2[/bold]  Secure EduTrack + WAF [dim](localhost:3457)[/dim]\n"
        "[bold]3[/bold]  Patched EduTrack + WAF [dim](localhost:3458)[/dim]",
        title="Select one local target",
        border_style="cyan",
    ))
    while True:
        choice = console.input("Target [1/2/3]: ").strip()
        if choice in TARGETS:
            return TARGETS[choice]
        console.print("[yellow]Choose 1, 2, or 3.[/yellow]")


def ensure_docker():
    if not COMPOSE_FILE.exists():
        raise RuntimeError(f"Could not find docker-compose.yml at {COMPOSE_FILE}")
    result = subprocess.run(
        ["docker", "compose", "version"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError("Docker Compose is unavailable. Start Docker Desktop and retry.")


def start_services(target):
    if target.get("requires_patch") and not (
        ROOT / "patched-demo" / "secure" / "app.py"
    ).is_file():
        raise RuntimeError(
            "Generate the patched app first with "
            "'python scripts/apply-security-patches.py'."
        )

    console.print("\n[cyan]Starting EduTrack services and waiting for health checks...[/cyan]")
    result = compose(
        "up", "-d", "edutrack-vulnerable", "edutrack-secure-waf"
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not start EduTrack services.")

    if target.get("requires_patch"):
        console.print("[cyan]Building and starting the patched app behind its WAF...[/cyan]")
        result = compose(
            "--profile", "patched", "up", "-d", "--build", target["service"]
        )
        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip() or "Could not start the patched EduTrack services."
            )

    console.print("[green]Compose services started.[/green]")

    console.print("[cyan]Building the bounded load-tester image...[/cyan]")
    result = compose("--profile", "testing", "build", "edutrack-load-tester")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not build load tester image.")


def container_id(service):
    result = compose("ps", "-q", service)
    value = result.stdout.strip()
    return value.splitlines()[0] if value else None


def docker_health(container):
    if not container:
        return "not found"
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}", container],
        text=True,
        capture_output=True,
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def docker_stats(container):
    if not container:
        return ("—", "—")
    result = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}|{{.MemUsage}}", container],
        text=True,
        capture_output=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return ("—", "—")
    parts = result.stdout.strip().split("|", 1)
    return (parts[0], parts[1] if len(parts) > 1 else "—")


def probe_http(url):
    started = time.perf_counter()
    try:
        response = requests.get(url, timeout=1.5, allow_redirects=False)
        elapsed = (time.perf_counter() - started) * 1000
        status = response.status_code
        response.close()
        return f"HTTP {status}", f"{elapsed:.0f} ms", status < 500
    except requests.exceptions.Timeout:
        return "TIMEOUT", "—", False
    except requests.exceptions.RequestException:
        return "UNREACHABLE", "—", False


def reader_thread(process, output_queue):
    for line in process.stdout:
        output_queue.put(line.rstrip("\r\n"))
    output_queue.put(None)


def dashboard_render(target, state, health, cpu, memory, probe, probe_ms, probe_ok, elapsed):
    table = Table.grid(expand=True)
    table.add_column(ratio=1)
    table.add_column(justify="right")

    status = "[green]AVAILABLE[/green]" if probe_ok else "[red]UNAVAILABLE / DEGRADED[/red]"
    table.add_row("Target", target["label"])
    table.add_row("Endpoint", "POST /login")
    table.add_row("Test elapsed", f"{elapsed:.1f}s")
    table.add_row("Availability probe", f"{status}  ({probe}, {probe_ms})")
    table.add_row("Docker health", health)
    table.add_row("Container CPU", cpu)
    table.add_row("Container memory", memory)

    metrics = Table(box=box.SIMPLE, expand=True)
    metrics.add_column("Metric")
    metrics.add_column("Value", justify="right")
    metrics.add_row("POST requests completed", str(state["completed"]))
    metrics.add_row("HTTP 2xx", str(state["statuses"].get("2xx", 0)))
    metrics.add_row("HTTP 3xx", str(state["statuses"].get("3xx", 0)))
    metrics.add_row("HTTP 4xx", str(state["statuses"].get("4xx", 0)))
    metrics.add_row("HTTP 429", str(state["statuses"].get("429", 0)))
    metrics.add_row("HTTP 5xx", str(state["statuses"].get("5xx", 0)))
    metrics.add_row("Timeouts", str(state["failures"].get("timeout", 0)))
    metrics.add_row("Connection failures", str(state["failures"].get("connection", 0)))
    metrics.add_row("Average POST latency", f"{sum(state['latencies']) / len(state['latencies']):.1f} ms" if state["latencies"] else "—")
    metrics.add_row("Observed POST rate", f"{state['completed'] / max(elapsed, 0.1):.2f} req/s")

    outer = Table.grid(expand=True)
    outer.add_row(Panel(table, title="Service and Docker monitoring", border_style="cyan"))
    outer.add_row(Panel(metrics, title="HTTP workload", border_style="magenta"))
    outer.add_row(Text("Press Q to stop the test · Ctrl+C also stops it", style="bold yellow"))
    return Panel(outer, title="[bold cyan]EDUTRACK LIVE TEST DASHBOARD[/bold cyan]", border_style="blue")


def key_pressed():
    """Non-blocking Q detection on Windows and POSIX terminals."""
    try:
        if os.name == "nt":
            import msvcrt
            if msvcrt.kbhit():
                return msvcrt.getwch().lower() == "q"
            return False
        import select
        ready, _, _ = select.select([sys.stdin], [], [], 0)
        return bool(ready and sys.stdin.read(1).lower() == "q")
    except (OSError, ValueError):
        return False


def stop_process(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            process.send_signal(signal.SIGINT)
        process.wait(timeout=6)
    except (subprocess.TimeoutExpired, OSError):
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def run_dashboard(target, requests_cap, workers, duration, rate):
    app_id = container_id(target["service"])
    if not app_id:
        raise RuntimeError(f"Could not find running container for {target['service']}.")

    command = [
        "docker", "compose", "-f", str(COMPOSE_FILE),
        "--profile", "testing", "run", "--rm", "-T",
        "edutrack-load-tester",
        "--url", target["internal_url"],
        "--requests", str(requests_cap),
        "--workers", str(workers),
        "--duration", str(duration),
        "--rate", str(rate),
        "--json-progress",
    ]

    console.print("\n[bold]Starting bounded test.[/bold]")
    console.print(f"Maximum {requests_cap} requests · {workers} workers · "
                  f"{rate:g} requests/sec · {duration}s maximum")
    console.print("[dim]The tool will not run indefinitely. Q or Ctrl+C stops it.[/dim]\n")

    popen_options = {}
    if os.name == "nt":
        popen_options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        **popen_options,
    )
    output_queue = queue.Queue()
    threading.Thread(target=reader_thread, args=(process, output_queue), daemon=True).start()

    state = {"completed": 0, "statuses": Counter(), "failures": Counter(),
             "latencies": [], "summary": None, "last_message": ""}
    started = time.monotonic()
    ended = False
    probe = probe_ms = "—"
    probe_ok = True
    health, cpu, memory = "starting", "—", "—"
    next_monitor = 0.0

    try:
        with Live(console=console, refresh_per_second=4, screen=True) as live:
            while process.poll() is None or not output_queue.empty():
                while True:
                    try:
                        line = output_queue.get_nowait()
                    except queue.Empty:
                        break
                    if line is None:
                        ended = True
                        continue
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        state["last_message"] = line[-120:]
                        continue
                    if event.get("type") == "progress":
                        state["completed"] = event.get("completed", state["completed"])
                        status = event.get("status")
                        failure = event.get("failure")
                        if status is not None:
                            bucket = f"{status // 100}xx"
                            state["statuses"][bucket] += 1
                            if status == 429:
                                state["statuses"]["429"] += 1
                        if failure:
                            state["failures"][failure] += 1
                        if event.get("elapsed_ms") is not None:
                            state["latencies"].append(event["elapsed_ms"])
                    elif event.get("type") == "summary":
                        state["summary"] = event

                now = time.monotonic()
                if now >= next_monitor:
                    health = docker_health(app_id)
                    cpu, memory = docker_stats(app_id)
                    probe, probe_ms, probe_ok = probe_http(target["host_url"])
                    next_monitor = now + 1.5

                elapsed = now - started
                live.update(dashboard_render(
                    target, state, health, cpu, memory,
                    probe, probe_ms, probe_ok, elapsed
                ))
                if key_pressed():
                    console.print("\n[yellow]Stop requested.[/yellow]")
                    stop_process(process)
                    break
                time.sleep(0.15)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupt received; stopping test...[/yellow]")
        stop_process(process)

    if process.poll() is None:
        stop_process(process)
    return_code = process.wait()
    console.print("\n[bold]Test finished.[/bold]")
    if state["summary"]:
        summary = state["summary"]
        console.print(f"Completed: {summary.get('completed', 0)}")
        console.print(f"Observed rate: {summary.get('requests_per_second', 0)} req/s")
        console.print(f"Average POST latency: {summary.get('average_ms') or '—'} ms")
        console.print(f"HTTP status counts: {summary.get('statuses', {})}")
        console.print(f"Request failures: {summary.get('failures', {})}")
    elif return_code != 0:
        console.print("[red]The load-test process exited before producing a summary.[/red]")
        console.print("Check Docker output and service health.")
    console.print("\n[dim]An HTTP 429 is rate limiting, not an outage. "
                  "Use the independent HTTP probe and Docker health status to assess availability.[/dim]")


def main():
    try:
        ensure_docker()
        target = choose_target()
        console.print("\n[bold]Bounded test settings[/bold]")
        requests_cap = ask_bounded_int("Maximum POST requests", 120, 1, MAX_REQUESTS)
        workers = ask_bounded_int("Concurrent workers", 2, 1, MAX_WORKERS)
        duration = ask_bounded_int("Maximum duration (seconds)", 60, 1, MAX_DURATION)
        rate = ask_bounded_float("Maximum average request rate (req/s)", 2.0, 0.1, MAX_RATE)

        console.print("\n[cyan]This tool is restricted to the three local EduTrack Compose targets.[/cyan]")
        if console.input("Continue? [y/N]: ").strip().lower() != "y":
            console.print("Cancelled.")
            return

        start_services(target)
        run_dashboard(target, requests_cap, workers, duration, rate)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/yellow]")
    except (RuntimeError, OSError) as exc:
        console.print(f"[red]Error: {exc}[/red]")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
