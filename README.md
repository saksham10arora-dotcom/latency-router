# latency-router

Pick the fastest LLM endpoint **right now**, from live measured data — not vibes.

Most AI gateways route on static price tables. This routes on a real hourly
latency benchmark feed ([LMEX](https://github.com/saksham10arora-dotcom/lmex))
that has been pinging every provider hourly since 2026-07-02.

Zero dependencies. One file. Stdlib only.

```
$ python3 router.py
live ranking by ttft_p50 (asc)  ·  feed: LMEX hourly bench

 # ticker model                             ttft_p50  total_p50   tok/s   err
 1 L8B    llama-3.1-8b-instant                 138ms      214ms   192.4    0%
 2 CBRS   gpt-oss-120b                         139ms      178ms   529.7   25%
 3 QWEN   qwen/qwen3-32b                       161ms      281ms   208.5    0%
 ...
-> route to llama-3.1-8b-instant (ttft 138ms, 192 tok/s)
```

## Use as a library

```python
from router import pick, rank
best = pick()                  # fastest TTFT right now
fast = pick(by="tok_per_sec")  # highest throughput right now
```

## Why live data matters

Provider latency swings hour to hour (load, throttling, cold starts). A static
"provider X is fast" table is stale the moment you write it. This reads the
latest measurement, taken within the last hour, every time you route.

Data: [LMEX](https://lmex.saksham.digital) · Dataset export on Kaggle ·
MIT · by [Saksham Arora](https://saksham.digital)
