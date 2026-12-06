"""
run_tests.py - runs the load test headless at several load levels and saves CSVs.

Start the target first in another terminal:   python target.py
Then:                                         python run_tests.py

Each level is a separate Locust run, so each level gets its own percentiles.
Results go to results/users_<N>_stats.csv (+ _stats_history.csv, _failures.csv).
Machine conditions are written to results/environment.txt.
"""
import os
import platform
import subprocess
import sys
from datetime import datetime

HOST = "http://127.0.0.1:8000"
LEVELS = [20, 50, 60, 80, 120, 200]   # users
SPAWN_RATE = 20                   # users per second
RUN_TIME = "90s"                  # per level
OUT = "results"


def write_environment():
    try:
        import locust
        locust_version = locust.__version__
    except Exception:
        locust_version = "unknown"
    cpu = platform.processor() or platform.machine()
    lines = [
        f"date: {datetime.now().isoformat(timespec='seconds')}",
        f"os: {platform.platform()}",
        f"cpu: {cpu}, logical cores: {os.cpu_count()}",
        f"python: {platform.python_version()}",
        f"locust: {locust_version}",
        f"target: {HOST} (same machine as load generator)",
        f"target config: WORKERS={os.getenv('WORKERS', '5')} "
        f"FAST_SECONDS={os.getenv('FAST_SECONDS', '0.05')} "
        f"SLOW_SECONDS={os.getenv('SLOW_SECONDS', '0.20')}",
        f"levels: {LEVELS} users, spawn rate {SPAWN_RATE}/s, {RUN_TIME} each",
        "data: no database; responses are ~40-byte JSON",
        "RAM: (fill in by hand)",
    ]
    with open(os.path.join(OUT, "environment.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    write_environment()
    for users in LEVELS:
        print(f"\n=== {users} users, {RUN_TIME} ===", flush=True)
        cmd = [
            sys.executable, "-m", "locust",
            "-f", "locustfile.py", "--host", HOST,
            "--headless", "--users", str(users), "--spawn-rate", str(SPAWN_RATE),
            "--run-time", RUN_TIME, "--only-summary",
            "--csv", os.path.join(OUT, f"users_{users}"),
        ]
        subprocess.run(cmd, check=False)
    print("\nDone. Now run:  python summarize.py")


if __name__ == "__main__":
    main()
