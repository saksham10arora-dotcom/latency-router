# latency-router

**Route to the fastest LLM *right now* — decided by live measurements, not a price table.**

Every AI gateway picks providers the same way: a static config someone wrote
weeks ago. But provider latency isn't static. It swings hour to hour with
load, throttling, region, and cold starts. The "fast" provider in your config
is routinely the slow one at 2pm.

`latency-router` reads a **live hourly benchmark feed** — real requests, sent
to every provider, every hour, since 2026-07-02 — and routes to whatever is
actually fastest at this moment.

- **One file. Zero dependencies.** Python stdlib only. Vendor it, don't install it.
- **Real data.** Backed by [LMEX](https://lmex.saksham.digital), a public
  hourly benchmark of TTFT / total latency / throughput per model.
- **Your metric.** Route by p50 TTFT for chat UX, tok/s for batch jobs,
  p95/p99 for tail-sensitive workloads.

## 60-second demo

```console
$ curl -O https://raw.githubusercontent.com/saksham10arora-dotcom/latency-router/main/router.py
$ python3 router.py
live ranking by ttft_p50 (asc)  ·  feed: LMEX hourly bench

 # ticker model                             ttft_p50  total_p50   tok/s   err
 1 L8B    llama-3.1-8b-instant                 138ms      214ms   192.4    0%
 2 CBRS   gpt-oss-120b                         139ms      178ms   529.7   25%
 3 QWEN   qwen/qwen3-32b                       161ms      281ms   208.5    0%
 4 GROQ   llama-3.3-70b-versatile              200ms      421ms   110.7    0%
 5 OSS    openai/gpt-oss-120b                  243ms      310ms   181.9    0%
 6 OPRT   google/gemma-4-31b-it:free          1138ms     1925ms    15.9   17%
 7 GMNI   gemini-2.5-flash                    1713ms     1713ms     5.8    0%

-> route to llama-3.1-8b-instant (ttft 138ms, 192 tok/s, measured 2026-07-17T18:15Z)
```

That table is real output, measured within the hour it was printed.

## Use it in code

```python
from router import pick, rank

best = pick()                     # lowest TTFT right now
best = pick(by="tok_per_sec")     # highest throughput right now
best = pick(by="total_p95")       # best tail latency right now

client = OpenAI(base_url=BASE_URLS[best["ticker"]])
resp = client.chat.completions.create(model=best["model"], ...)
```

`pick()` returns the full live record, so you can make richer decisions:

```python
{'ticker': 'L8B', 'model': 'llama-3.1-8b-instant',
 'ttft_p50': 138.0, 'ttft_p95': 259.7, 'total_p50': 214.0,
 'tok_per_sec': 192.4, 'error_rate': 0.0,
 'ts': '2026-07-17T18:15:04+00:00'}
```

## CLI

```console
python3 router.py                    # rank everything by TTFT p50
python3 router.py --by tok_per_sec   # rank by throughput
python3 router.py --by total_p95     # rank by tail latency
python3 router.py --pick             # print only the winner's model id
```

`--pick` makes it scriptable:

```bash
MODEL=$(python3 router.py --pick)
```

## Why routing on live data matters

Same feed, same hour, ranked two different ways:

| Goal | Winner | Why |
|---|---|---|
| Chat UX (TTFT p50) | `llama-3.1-8b-instant` · 138ms | first token on screen fastest |
| Batch throughput (tok/s) | `gpt-oss-120b` · 530 tok/s | 2.7x the tokens per second |

A static config forces you to hardcode one answer to a question whose correct
answer changes by workload *and* by hour. Endpoints with elevated error rates
(configurable, default >25%) are dropped from routing automatically — a fast
endpoint that's failing isn't fast.

## How the data gets made

[LMEX](https://github.com/saksham10arora-dotcom/lmex) sends `n=8` real
completions to every tracked endpoint every hour from a GitHub Actions cron,
records TTFT/total-latency percentiles and throughput, and commits the result
to a public repo. This router reads that repo's `latest.json`. Every number
is reproducible from the raw `.ndjson` history — nothing is self-reported by
providers.

The full history (743+ hourly records and growing) is also published as a
[dataset on Kaggle](https://www.kaggle.com/datasets/c0sbyy/llm-inference-latency-benchmark) for anyone studying provider performance over time.

## Design choices

- **No SDK, no server, no YAML.** Routing is one HTTP GET and a sort. It
  should be a function call, not an infrastructure component.
- **Stale-proof by construction.** Every record carries its measurement
  timestamp; you always know how fresh your routing decision is.
- **Bring your own keys.** This picks the endpoint; your existing client
  makes the call. Nothing proxies your traffic or sees your prompts.

## Roadmap

- OpenAI-compatible proxy mode (point `base_url` at it, zero code changes)
- Cost-aware mode (latency x $/Mtok blended score)
- More tickers (Anthropic, OpenAI frontier models) as the feed expands

MIT · built by [Saksham Arora](https://saksham.digital) ·
data: [LMEX](https://lmex.saksham.digital)
