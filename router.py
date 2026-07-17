#!/usr/bin/env python3
"""
latency-router: pick the fastest LLM endpoint RIGHT NOW, from live data.

Most "AI gateways" route on static price tables and vibes. This routes on
real measured latency: it reads the live hourly benchmark feed from LMEX
(https://github.com/saksham10arora-dotcom/lmex), which has been pinging
every provider hourly since 2026-07-02, and picks the endpoint with the
best current TTFT / throughput for your constraint.

Zero dependencies. Stdlib only.

Usage (CLI):
  python3 router.py                    # rank all live endpoints
  python3 router.py --by tok_per_sec   # rank by throughput instead of TTFT
  python3 router.py --pick             # print just the winner's model id

Usage (library):
  from router import pick, rank
  best = pick()                # {'ticker': 'L8B', 'model': 'llama-3.1-8b-instant', ...}
  table = rank(by="ttft_p95")  # full ranked list
"""

import json
import urllib.request
from argparse import ArgumentParser

FEED = ("https://raw.githubusercontent.com/"
        "saksham10arora-dotcom/lmex/main/data/latest.json")

# metrics where lower is better
LOWER_IS_BETTER = {"ttft_p50", "ttft_p95", "ttft_p99",
                   "total_p50", "total_p95", "total_p99", "error_rate"}


def fetch(feed=FEED, timeout=10):
    with urllib.request.urlopen(feed, timeout=timeout) as r:
        return json.load(r)


def rank(by="ttft_p50", max_error_rate=0.25, feed=FEED, data=None):
    """Return endpoints ranked best-first by the given live metric."""
    data = data or fetch(feed)
    rows = []
    for ticker, t in data.get("tickers", {}).items():
        last = t.get("last") or {}
        if not last or last.get(by) is None:
            continue
        if last.get("error_rate", 0) > max_error_rate:
            continue
        rows.append({"ticker": ticker, **last})
    reverse = by not in LOWER_IS_BETTER
    rows.sort(key=lambda r: r[by], reverse=reverse)
    return rows


def pick(by="ttft_p50", **kw):
    """Best endpoint right now, or None if the feed is empty."""
    rows = rank(by=by, **kw)
    return rows[0] if rows else None


def main():
    ap = ArgumentParser(description="route to the fastest LLM, measured live")
    ap.add_argument("--by", default="ttft_p50",
                    help="ttft_p50|ttft_p95|total_p50|tok_per_sec|error_rate")
    ap.add_argument("--pick", action="store_true",
                    help="print only the winner's model id")
    args = ap.parse_args()

    rows = rank(by=args.by)
    if not rows:
        print("feed empty or unreachable")
        return
    if args.pick:
        print(rows[0]["model"])
        return

    arrow = "asc" if args.by in LOWER_IS_BETTER else "desc"
    print(f"live ranking by {args.by} ({arrow})  ·  feed: LMEX hourly bench\n")
    print(f"{'#':>2} {'ticker':<6} {'model':<32} {'ttft_p50':>9} "
          f"{'total_p50':>10} {'tok/s':>7} {'err':>5}")
    for i, r in enumerate(rows, 1):
        print(f"{i:>2} {r['ticker']:<6} {r['model'][:32]:<32} "
              f"{r['ttft_p50']:>7.0f}ms {r['total_p50']:>8.0f}ms "
              f"{r['tok_per_sec']:>7.1f} {r['error_rate']:>5.0%}")
    w = rows[0]
    print(f"\n-> route to {w['model']} "
          f"(ttft {w['ttft_p50']:.0f}ms, {w['tok_per_sec']:.0f} tok/s, "
          f"measured {w['ts'][:16]}Z)")


if __name__ == "__main__":
    main()
