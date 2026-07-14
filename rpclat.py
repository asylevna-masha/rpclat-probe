"""Command line front end for the JSON-RPC latency probe."""

import argparse
import json
import sys
from pathlib import Path

from probe import DEFAULT_TIMEOUT, probe_endpoint, read_endpoints
from store import connect, freshness_ranking, latest_runs, save_results


def build_parser():
    parser = argparse.ArgumentParser(
        prog="rpclat",
        description="Measure JSON-RPC latency and block freshness across endpoints.",
    )
    parser.add_argument("endpoints", type=Path, help="text file with one endpoint URL per line")
    parser.add_argument("--samples", type=int, default=5, help="requests per endpoint (default: 5)")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="per request timeout in seconds")
    parser.add_argument("--db", type=Path, default=Path("rpclat.sqlite3"), help="sqlite file for stored runs")
    parser.add_argument("--history", action="store_true", help="show the newest stored row per endpoint")
    parser.add_argument("--json", action="store_true", help="print json instead of a table")
    return parser


def format_table(results):
    header = f"{'endpoint':<44} {'ok':<5} {'ms':>8} {'block':>10} {'age_s':>8}"
    lines = [header, "-" * len(header)]
    for item in results:
        latency = "-" if item["latency_ms"] is None else f"{item['latency_ms']:.1f}"
        block = "-" if item["block"] is None else str(item["block"])
        age = "-" if item["age_s"] is None else f"{item['age_s']:.1f}"
        ok = "yes" if item["ok"] else "no"
        lines.append(f"{item['url']:<44} {ok:<5} {latency:>8} {block:>10} {age:>8}")
    return "\n".join(lines)


def run(args):
    if args.samples < 1:
        raise SystemExit("--samples must be at least 1")
    urls = read_endpoints(args.endpoints)
    if not urls:
        raise SystemExit(f"no endpoints found in {args.endpoints}")
    results = [probe_endpoint(url, samples=args.samples, timeout=args.timeout) for url in urls]
    connection = connect(args.db)
    try:
        save_results(connection, results)
        if args.history:
            results = latest_runs(connection)
        ranking = freshness_ranking(connection)
    finally:
        connection.close()
    if args.json:
        print(json.dumps({"results": results, "freshness": ranking}, indent=2))
    else:
        print(format_table(results))
        if ranking:
            best = ranking[0]
            print(f"\nfreshest endpoint: {best['url']} ({best['best_age_s']:.1f}s behind)")
    return 0 if all(item["ok"] for item in results) else 1


def main(argv=None):
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
