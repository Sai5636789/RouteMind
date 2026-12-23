#!/usr/bin/env python3
"""Small stdlib load-test script for the RouteMind API.

Fires N requests at one endpoint with bounded concurrency and reports
status counts plus latency percentiles. No third-party deps.

Examples:
  python3 scripts/load_test.py --base-url http://localhost:8080 --path /api/v1/health
  python3 scripts/load_test.py --path /api/v1/vehicles --requests 500 --concurrency 20 \
      --header "Authorization: Bearer <jwt>"

Point it only at systems you own/are allowed to load-test. A local smoke
run against a throwaway HTTP server is in scripts/test_load_test.py.
"""
import argparse, concurrent.futures, statistics, sys, time, urllib.request, urllib.error
from collections import Counter

def one_request(url, headers, timeout):
    req = urllib.request.Request(url, headers=headers, method="GET")
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read()
            return resp.status, time.perf_counter() - start
    except urllib.error.HTTPError as e:
        return e.code, time.perf_counter() - start
    except Exception:
        return 0, time.perf_counter() - start  # connection error etc.

def run(base_url, path, requests, concurrency, headers, timeout=10.0):
    url = base_url.rstrip("/") + path
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        results = list(pool.map(lambda _: one_request(url, headers, timeout),
                                range(requests)))
    statuses = Counter(s for s, _ in results)
    latencies = sorted(lat for _, lat in results)
    def pct(p):
        return latencies[min(len(latencies) - 1, int(p / 100 * len(latencies)))] * 1000
    return {
        "url": url, "requests": requests, "concurrency": concurrency,
        "statuses": dict(statuses),
        "p50_ms": round(pct(50), 2), "p95_ms": round(pct(95), 2),
        "p99_ms": round(pct(99), 2),
        "mean_ms": round(statistics.mean(latencies) * 1000, 2),
        "max_ms": round(latencies[-1] * 1000, 2),
    }

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://localhost:8080")
    ap.add_argument("--path", default="/api/v1/health")
    ap.add_argument("--requests", type=int, default=100)
    ap.add_argument("--concurrency", type=int, default=10)
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--header", action="append", default=[],
                    help='extra header, e.g. "Authorization: Bearer <jwt>"')
    args = ap.parse_args(argv)
    headers = {}
    for h in args.header:
        name, _, value = h.partition(":")
        headers[name.strip()] = value.strip()
    summary = run(args.base_url, args.path, args.requests, args.concurrency,
                  headers, args.timeout)
    for key, value in summary.items():
        print(f"{key}: {value}")
    errors = sum(n for s, n in summary["statuses"].items() if s == 0 or s >= 500)
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
