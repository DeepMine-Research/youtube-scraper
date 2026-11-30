#!/usr/bin/env python3
"""Replay two historical inputs and measure current wall time and row count."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path
from time import perf_counter

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List inputs without starting Actor runs")
    args = parser.parse_args()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    if args.dry_run:
        print(json.dumps(cases, indent=2))
        return
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("Set APIFY_TOKEN to run the benchmark")

    run_actor = run_path(str(HERE.parent / "examples" / "python" / "run.py"))["run_actor"]
    runs = []
    for name, payload in cases.items():
        started = perf_counter()
        items = run_actor(payload, token)
        runs.append({"case": name, "seconds": round(perf_counter() - started, 3), "rows": len(items)})
    print(json.dumps(runs, indent=2))


if __name__ == "__main__":
    main()
