# SIS 4 — Performance test report

Author: _<Zhanaru Manap>_ · Software Testing and Debugging · KBTU 2026

> Fields marked **TODO** are filled in after the run, from `python summarize.py`.
> The prediction section was written and committed **before** the first run
> (see commit history).

---

## 1. Target

`target.py` — the week 12 practice server with these changes:

| Parameter | Practice server | My version |
|---|---|---|
| Workers (semaphore) | 5 | 5 |
| `/items`, `/items/<id>` | 50 ms | 50 ms |
| `/search` | — | **200 ms, new** |
| Shared pool | — | `/search` uses the same 5 workers as the fast endpoints |

Why: in real systems a slow query shares a connection pool with fast ones. I want to see
how a small share of slow requests changes the capacity of the whole system.

## 2. Workload model

| Operation | Share | Locust weight |
|---|---|---|
| `GET /items` (list) | 60% | 6 |
| `GET /items/[id]` (detail, random id 1–1000) | 30% | 3 |
| `GET /search?q=...` | 10% | 1 |

Think time: uniform 0.5–1.5 s, mean 1.0 s.

**Where the mix came from:** assumed — this system has no users and no analytics. I assumed
browsing dominates, detail views follow some list views, and search is a minority action.

## 3. Performance requirement

> With **60 concurrent users** on **the mixed workload above**: p95 under **300 ms**,
> p99 under **500 ms**, error rate under **1%**, sustained for **90 s**, on **one laptop,
> target and load generator on 127.0.0.1 (see Test conditions)** with **no database,
> ~40-byte JSON responses**.

## 4. Prediction (written before running)

Little's Law: **L = λ × W**. For a pool: capacity = workers / mean service time.

**Mean service time of one request** (weighted by the mix):

```
S = 0.6 × 0.050 + 0.3 × 0.050 + 0.1 × 0.200 = 0.065 s
```

**Server capacity:**

```
X_max = 5 / 0.065 ≈ 77 req/s
```

(For comparison: 100 req/s if all requests were fast, 25 req/s if all were `/search`.
10% of slow requests costs about 23% of capacity.)

**Per user:** one cycle = think time + response time = 1.0 + 0.065 = 1.065 s

```
per user ≈ 1 / 1.065 ≈ 0.94 req/s
```

**Users at the knee:**

```
N* = 77 / 0.94 ≈ 82 users
```

**Predicted results per level** (above the knee, closed system: W = N / X_max − think time):

| Users | Offered load (req/s) | Predicted throughput | Predicted mean response |
|---|---|---|---|
| 20 | 19 | ~19 | ~65 ms (fast ≈ 50, search ≈ 200) |
| 50 | 47 | ~47 | ~70 ms, small queueing |
| 80 | 75 | ~73–75 | rising — right at the knee |
| 120 | 113 | **~77, flat** | 120 / 77 − 1.0 ≈ **0.56 s** |
| 200 | 188 | **~77, flat** | 200 / 77 − 1.0 ≈ **1.6 s** |

Expected: requirement (60 users) **passes**, because 60 users ≈ 56 req/s ≈ 73% utilisation.
p95 will be dominated by `/search` (≥ 200 ms even with no queue), so p95 300 ms is the
tight part of the requirement. No errors expected: the server queues requests rather
than rejecting them.

## 5. Test conditions

| | |
|---|---|
| Machine | **TODO** (CPU, cores, RAM — from `results/environment.txt`) |
| OS | **TODO** |
| Python / Locust | **TODO** |
| Target location | same machine as load generator, 127.0.0.1:8000 |
| Data | no database, ~40-byte JSON responses |
| Load profile | 20, 50, 80, 120, 200 users; spawn rate 20/s; 90 s per level; separate run per level |
| Other load on machine | **TODO** (e.g. "browser and IDE closed") |

## 6. Results

Paste the output of `python summarize.py`. Numbers below come from the Locust
`Aggregated` row of each run; percentiles are not averaged across runs.
Offered load = users / 1.065 s (what users try to send); throughput = what the server completed.

| Users | Offered load (req/s) | Throughput (req/s) | p50 | p95 | p99 | Mean | Error rate |
|---|---|---|---|---|---|---|---|
| 20 | 19 | **TODO** | | | | | |
| 50 | 47 | | | | | | |
| 80 | 75 | | | | | | |
| 120 | 113 | | | | | | |
| 200 | 188 | | | | | | |

p95 per endpoint (ms): **TODO** (second table from `summarize.py`)

Note: the stats include the ramp-up seconds (spawn at 20 users/s), so the 200-user run
has ~10 s of lighter load at the start. With 90 s per level this effect is small.

## 7. Prediction vs. measurement

**TODO — write after the run. Points to cover:**

- Measured plateau throughput vs. predicted 77 req/s: _X req/s, Y% lower_.
- Knee: between _A_ and _B_ users (throughput stops following offered load) vs. predicted 82.
- Why measured capacity is below theory (check which apply to your numbers):
  - `time.sleep(0.05)` sleeps *at least* 50 ms; OS timer granularity adds to it
    (on Windows this can be several ms).
  - Each request also spends time outside the sleep but inside the semaphore:
    JSON encoding, writing headers, sending the body — so real service time > 50 ms.
  - Python GIL and thread scheduling: hundreds of server threads compete with each other.
  - Locust runs on the same machine and the same CPU cores; at 200 users it uses
    CPU that the target needs. (Check whether Locust printed a CPU usage warning.)
  - Locust measures time from the client side, so its response times include the
    client's own scheduling delays.
- Where the prediction was wrong and why (being honest here is the graded part).

## 8. Conclusion

**TODO — one paragraph, e.g.:**

The knee is at about _N_ users / _X_ req/s. The requirement (60 users, p95 < 300 ms)
_passes / fails_. The limit is the 5-worker pool, and `/search` uses about 31% of worker
time (0.1 × 200 / 65) while being only 10% of requests. If this were a real system, I would
investigate next: (1) why `/search` is 4× slower and whether it can be cached or indexed;
(2) giving `/search` its own pool so slow requests cannot starve fast ones; (3) adding a
queue limit / timeout so that above the knee the server rejects fast instead of making
every user wait seconds.

---

## Appendix — AI disclosure (Level 1)

**TODO:** prompts used, raw AI output, what I changed and why. Every number in sections 6–8
was checked by me against the CSV files.
