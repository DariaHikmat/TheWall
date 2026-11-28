#!/usr/bin/env python3
"""Bounded GET load for The Wall; stdlib only."""
import argparse
import concurrent.futures
import statistics
import time
import urllib.error
import urllib.request
from collections import Counter

def worker(url, deadline, timeout, results):
    while time.monotonic() < deadline:
        started = time.monotonic()
        remaining = deadline - started
        if remaining <= 0:
            break
        status = 0
        outcome = "transport-error"
        try:
            with urllib.request.urlopen(url, timeout=min(timeout, remaining)) as response:
                status = response.status
                outcome = f"HTTP_{status}"
                response.read(4096)
        except urllib.error.HTTPError as exc:
            status = exc.code
            outcome = f"HTTP_{exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            outcome = type(exc).__name__
        results.append((status, time.monotonic() - started, outcome))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="wall-web Service URL, e.g. http://wall-web/")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    if not 1 <= args.duration <= 300 or not 1 <= args.concurrency <= 8 or not 0 < args.timeout <= 5:
        parser.error("duration must be 1..300s, concurrency 1..8, timeout >0..5s")
    results = []
    deadline = time.monotonic() + args.duration
    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(worker, args.url, deadline, args.timeout, results) for _ in range(args.concurrency)]
        for future in futures:
            future.result()
    elapsed = time.monotonic() - started
    latencies = [latency for _, latency, _ in results]
    failures = sum(status != 200 for status, _, _ in results)
    outcomes = Counter(outcome for _, _, outcome in results)
    print(f"duration_s={elapsed:.1f} concurrency={args.concurrency} requests={len(results)} failures={failures}")
    print("outcomes=" + ",".join(f"{name}:{count}" for name, count in sorted(outcomes.items())))
    if latencies:
        print(f"latency_ms_p50={statistics.median(latencies)*1000:.1f} latency_ms_max={max(latencies)*1000:.1f}")
    if failures:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
