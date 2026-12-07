#!/usr/bin/env python3
"""
compare.py -- diffs a candidate composition run against the known-good
baseline run, the way a real upgrade-regression check would.

Usage:
    python3 tools/compare.py --baseline out/baseline --candidate out/candidate --report out/comparison.json

For each id present in the baseline, checks:
  - PASS         candidate output exists and is canonically identical
  - DIFF         candidate output exists but differs
  - ERROR        candidate never produced output (compile/runtime error upstream)
  - MISSING      candidate has no entry at all for this id

Prints a one-line summary and writes a full JSON report. Exit code is
0 only if everything PASSes -- same convention the compose engines use,
so these can chain in a Makefile.
"""
import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET


def canonical_or_none(path: str):
    if not os.path.exists(path):
        return None
    try:
        return ET.canonicalize(from_file=path)
    except ET.ParseError:
        return None  # malformed output counts as not-comparable, same as missing


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    baseline_files = sorted(f for f in os.listdir(args.baseline) if f.endswith(".xml"))
    rows = []
    for fname in baseline_files:
        stem = os.path.splitext(fname)[0]
        base_path = os.path.join(args.baseline, fname)
        cand_path = os.path.join(args.candidate, fname)

        base_canon = canonical_or_none(base_path)
        cand_canon = canonical_or_none(cand_path)

        if not os.path.exists(cand_path):
            status = "MISSING"
        elif cand_canon is None:
            status = "ERROR"
        elif base_canon == cand_canon:
            status = "PASS"
        else:
            status = "DIFF"

        rows.append({"id": stem, "status": status})

    os.makedirs(os.path.dirname(args.report) or ".", exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)

    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
    print(f"{counts.get('PASS', 0)}/{len(rows)} passed  ({summary})")
    print(f"Report: {args.report}")

    sys.exit(0 if counts.get("PASS", 0) == len(rows) else 1)


if __name__ == "__main__":
    main()
