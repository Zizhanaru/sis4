# SIS 4 — Performance test report

Author: Zhanaru Manap · Software Testing and Debugging · KBTU 2026

> Sections 1–4 (including the prediction) were written and pushed **before** the first
> run - see the first commit. Sections 5–8 were added after the run.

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
| Machine | MacBook Air 15-inch, Apple M5 (arm64), 10 logical cores, 16 GB RAM |
| OS | macOS 26.6.2 |
| Python / Locust | Python 3.14.6 (conda base) / Locust 2.48.0 |
| Target location | same machine as load generator, 127.0.0.1:8000 |
| Target config | WORKERS=5, FAST_SECONDS=0.05, SLOW_SECONDS=0.20 |
| Data | no database, ~40-byte JSON responses |
| Load profile | 20, 50, 80, 120, 200 users (main run, 21:48–21:56), plus 60 users (extra run, 21:58–22:00); spawn rate 20/s; 90 s per level; one separate Locust run per level |
| Other load on machine | VS Code and a browser window open; no other heavy programs |
| Date | 2026-12-06 |

The 60-user level was added after the main run because the requirement is stated for 60
users and the main run did not include that level. Same machine, same target process
configuration, same command line apart from `--users 60`.

## 6. Results

From `python summarize.py`: the Locust `Aggregated` row of each run. Percentiles are not
averaged across runs. Offered load = users / 1.065 s (what users try to send);
throughput = what the server actually completed.

| Users | Offered load (req/s) | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Error rate | Requests |
|---|---|---|---|---|---|---|---|---|
| 20 | 19 | 18.8 | 57 | 210 | 210 | 74 | 0.00% | 1691 |
| 50 | 47 | 45.9 | 57 | 210 | 240 | 79 | 0.00% | 4125 |
| 60 | 56 | 54.9 | 59 | 210 | 260 | 87 | 0.00% | 4935 |
| 80 | 75 | 68.4 | 140 | 320 | 390 | 151 | 0.00% | 6154 |
| 120 | 113 | 70.7 | 660 | 870 | 960 | 651 | 0.00% | 6355 |
| 200 | 188 | 72.1 | 1700 | 2000 | 2200 | 1630 | 0.00% | 6481 |

p95 per endpoint (ms):

| Endpoint | 20 users | 50 users | 60 users | 80 users | 120 users | 200 users |
|---|---|---|---|---|---|---|
| GET /items | 58 | 97 | 130 | 260 | 840 | 2000 |
| GET /items/[id] | 58 | 100 | 130 | 270 | 840 | 1900 |
| GET /search | 210 | 250 | 270 | 420 | 990 | 2100 |

How to read these numbers:

- **At low load the aggregated p95 is just the latency of `/search`.** `/search` is 10% of
  requests, so the 95th percentile of the mix falls inside the `/search` requests
  (210 ms), while the fast endpoints have p95 = 58 ms. The aggregated p95 hides how the
  fast endpoints behave; the per-endpoint table shows it.
- **p95 = p99 = 210 ms at 20 users** is partly an artefact: Locust rounds response times
  between 100 and 1000 ms to 10 ms buckets (and above 1000 ms to 100 ms).
- Stats include the ramp-up (at most 10 s at 20 users/s for the 200-user level), so the
  overloaded levels contain a few seconds of lighter load at the start.
- No errors at any level: this server queues requests instead of rejecting them, so
  overload shows up only as latency.

**Requirement check (60 users):** p95 210 ms < 300 ✅, p99 260 ms < 500 ✅,
error rate 0% < 1% ✅, 90 s ✅ → **passes**. At 80 users it would fail (p95 320 ms).

## 7. Prediction vs. measurement

| | Predicted | Measured | Difference |
|---|---|---|---|
| Capacity (plateau throughput) | 77 req/s | ~72 req/s (70.7 at 120, 72.1 at 200) | ~6–7% lower |
| Knee | ~82 users | between 60 and 80 users; ≈ 72 × 1.065 ≈ **77 users** | ~5 users earlier |
| Mean response, 20 users | ~65 ms | 74 ms | +9 ms |
| Mean response, 120 users | ~0.56 s | 0.65 s | +16% |
| Mean response, 200 users | ~1.6 s | 1.63 s | +2% |
| Requirement at 60 users | passes | passes | — |
| Errors | none | none | — |

**Where the knee is.** Throughput follows offered load up to 60 users (54.9 of 56 req/s,
98%). At 80 users it falls behind (68.4 of 75 req/s, 91%) and the median jumps from
59 to 140 ms. From 120 users on, throughput stays at ~71–72 req/s while offered load keeps
growing, and response time grows instead. So the knee is between 60 and 80 users.

**Why measured capacity is below 77 req/s.** If 5 workers complete 72 req/s, each request
actually holds a worker for 5 / 72 ≈ 69 ms, not the 65 ms I assumed. The extra ~4–5 ms per
request is work done *inside* the semaphore that my model ignored:

- `time.sleep(0.05)` sleeps *at least* 50 ms; the OS wakes the thread a little late.
- After the sleep, still holding the worker: building the JSON, sending the status line
  and headers, writing the body.
- Python threads share the GIL, and at 120–200 users there are hundreds of server
  threads competing for it.

**Why response times are higher than predicted even at low load** (74 ms vs 65 ms; fast
endpoint median 57 ms vs 50 ms): Locust measures from the client side, so the time also
includes work *outside* the semaphore - accepting the connection, parsing the HTTP request,
thread scheduling, and Locust's own processing. Load generator and target run on the same
10-core machine and compete for CPU.

**Above the knee my model works well.** For a closed system, W = N / X − think time.
With the *measured* X ≈ 72 req/s: 120 users → 120 / 70.7 − 1.0 ≈ 0.70 s (measured 0.65 s);
200 users → 200 / 72.1 − 1.0 ≈ 1.77 s (measured 1.63 s). Most of my error came from the
capacity estimate, not from the queueing model.

**What I did not predict: the knee is not a sharp corner.** Queueing starts before
saturation. At 60 users the server is only ~76% busy (54.9 / 72), but the p95 of the fast
endpoints has already grown from 58 to 130 ms. Response time grows non-linearly as
utilisation approaches 100%, so "the knee" in latency comes earlier than "the knee" in
throughput.

**`/search` at high load.** At 200 users all three endpoints have p95 ≈ 2 s: waiting in
the queue (~1.5 s) completely hides the difference between 50 ms and 200 ms of work.
A slow endpoint in a shared pool makes *everyone* wait.

## 8. Conclusion

The knee is at about **77 users / 72 req/s**, about 6% below my prediction of 82 users /
77 req/s, because each request holds a worker ~4–5 ms longer than the sleep alone. The
requirement (60 users, p95 < 300 ms, p99 < 500 ms, < 1% errors) **passes** with p95 210 ms,
but the margin is small: the server is already ~76% busy at 60 users and the requirement
fails at 80 users (p95 320 ms).

The limit is the 5-worker pool, and `/search` takes about 31% of worker time
(0.1 × 200 / 65) while being only 10% of requests. If this were a real system, I would
investigate next:

1. **Why `/search` is 4× slower** - profile it and check whether it can be cached or
   indexed. Making it as fast as the others would raise capacity from ~72 to roughly 90 req/s (5 workers / ~55 ms).
2. **Separate pools** - give `/search` its own workers so slow requests cannot make fast
   ones wait (bulkhead).
3. **Overload behaviour** - add a queue limit or timeout. Right now, above the knee the
   server never fails, it just makes every user wait 1–2 s; fast rejection would be better
   for users and easier to detect in monitoring.
4. **Run the load generator on a separate machine** to remove its CPU use from the
   measurement.

---

## Appendix — AI disclosure (Level 1)

Tool: Claude (Anthropic), used in a chat on 2026-12-06.

**Prompts used** (in this chat; the original wording is in the raw output):

1. Uploaded the week 12 handout and asked: "explain what should i do step by step".
2. "Write what I should do step by step" — the AI produced a checklist file.
3. Uploaded this repository as a zip (`sis4.zip`) and asked it to "check" the work.
4. Sent a screenshot of "About This Mac" and asked for help filling in the RAM,
   `environment.txt` and this appendix.

**What the AI produced:**

- A step-by-step explanation and checklist of the lab and SIS 4, including the Little's Law
  calculation for the *original* practice server (100 req/s, ~105 users). My own prediction
  for my modified server (77 req/s, ~82 users) is in section 4.
- A review of the zip. The AI re-ran `summarize.py` on my CSVs and got the same table as
  section 6. It checked that section 4 is unchanged since the first commit, and pointed out:
  results and report not committed; empty AI appendix; RAM missing; `environment.txt` not
  listing the 60-user run; template brackets around my name.
- Edited text for the RAM line, `results/environment.txt` and this appendix.

**What I did and changed:**

- Committed and pushed the results and the finished report.
- Added the RAM value (16 GB) from About This Mac.
- Corrected `environment.txt` by hand so it records the separate 60-user run.
- Checked the numbers in sections 6–7 against the CSVs myself, without relying on the AI.


**Raw output:** link to the shared chat: (https://claude.ai/share/04400fd5-380d-4fd4-b481-47dd50fc8ff9)
