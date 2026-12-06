# SIS 4 — Simple performance test

Load test of a small local HTTP server with Locust. The report is in [REPORT.md](REPORT.md).

> Everything runs on `127.0.0.1`. Do not point this test at any system you do not own.

## Files

| File | What it is |
|---|---|
| `target.py` | The system under test: 5 workers, fast `/items` endpoints (50 ms) and a slow `/search` (200 ms) sharing one pool |
| `locustfile.py` | Workload model: 60% list, 30% detail, 10% search, think time 0.5–1.5 s |
| `run_tests.py` | Runs the test headless at 20, 50, 60, 80, 120, 200 users, 90 s each, saves CSVs |
| `summarize.py` | Builds the results table from the CSVs (percentiles taken per run, never averaged) |
| `results/` | Raw Locust CSVs and `environment.txt` from my run |

## Requirements

- Python 3.10+
- `pip install locust`

## How to reproduce

Terminal 1 — start the target:

```bash
python target.py
```

Terminal 2 — run all load levels (about 10 minutes) and build the table:

```bash
python run_tests.py
python summarize.py
```

Optional, interactive UI instead of headless:

```bash
locust -f locustfile.py --host http://127.0.0.1:8000
# open http://localhost:8089
```

The target can be reconfigured without editing code, e.g.
`WORKERS=10 python target.py` (Linux/macOS) or `set WORKERS=10 && python target.py` (Windows cmd).

## Conditions of my run

See `results/environment.txt` (generated automatically) and the "Test conditions" section of
`REPORT.md`. Load generator and target run on the same machine.
