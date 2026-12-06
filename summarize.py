"""
summarize.py - builds the results table from Locust CSVs (no averaging of percentiles).

Reads results/users_<N>_stats.csv and prints a Markdown table using the
"Aggregated" row of each run, plus a per-endpoint p95 table.
Offered load is computed from the workload model: users / (mean think time + W),
using W = 0.065 s (the low-load response time). It is what users TRY to send;
throughput is what the server actually completed.
"""
import csv
import glob
import os
import re

MEAN_THINK = 1.0
LOW_LOAD_W = 0.065


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    files = glob.glob(os.path.join("results", "users_*_stats.csv"))
    runs = sorted(
        (int(re.search(r"users_(\d+)_stats", p).group(1)), p) for p in files
    )
    if not runs:
        print("No results found. Run run_tests.py first.")
        return

    print("| Users | Offered load (req/s) | Throughput (req/s) | p50 (ms) | p95 (ms) "
          "| p99 (ms) | Mean (ms) | Error rate | Requests |")
    print("|---|---|---|---|---|---|---|---|---|")
    per_endpoint = {}
    for users, path in runs:
        rows = load(path)
        agg = next(r for r in rows if r["Name"] == "Aggregated")
        reqs = int(agg["Request Count"])
        fails = int(agg["Failure Count"])
        err = 100.0 * fails / reqs if reqs else 0.0
        offered = users / (MEAN_THINK + LOW_LOAD_W)
        print(f"| {users} | {offered:.0f} | {float(agg['Requests/s']):.1f} | {agg['50%']} "
              f"| {agg['95%']} | {agg['99%']} | {float(agg['Average Response Time']):.0f} "
              f"| {err:.2f}% | {reqs} |")
        for r in rows:
            if r["Name"] != "Aggregated":
                per_endpoint.setdefault(r["Name"], {})[users] = r["95%"]

    levels = [u for u, _ in runs]
    print("\np95 per endpoint (ms):\n")
    print("| Endpoint | " + " | ".join(f"{u} users" for u in levels) + " |")
    print("|---|" + "---|" * len(levels))
    for name, vals in sorted(per_endpoint.items()):
        print(f"| {name} | " + " | ".join(vals.get(u, "-") for u in levels) + " |")


if __name__ == "__main__":
    main()
