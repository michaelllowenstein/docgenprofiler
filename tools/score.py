#!/usr/bin/env python3
"""
score.py -- the self-scoring step. Run this AFTER you've triaged a
candidate run (via comparison.json) and written down what you think each
broken template's root-cause category is.

Your diagnosis file is a simple CSV you create by hand, one row per
template id you flagged as defective:

    id,category
    T014,rounding
    T022,conditional
    ...

Valid category values: field_mapping, namespace, rounding, encoding,
conditional, xpath_compile

Usage:
    python3 tools/score.py --mutation-log answers/mutation_log.json \\
        --diagnosis answers/my_diagnosis.csv \\
        --started "2026-12-05T09:00:00" --finished "2026-12-05T09:34:00"

This is the only script that reads mutation_log.json -- keep that file
closed until you've written your diagnosis, or you're just grading an
open-book test.
"""
import argparse
import csv
import json
from datetime import datetime


def load_diagnosis(path: str):
    diag = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            diag[row["id"].strip()] = row["category"].strip()
    return diag


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mutation-log", required=True)
    ap.add_argument("--diagnosis", required=True)
    ap.add_argument("--started", help="ISO timestamp, e.g. 2026-12-05T09:00:00")
    ap.add_argument("--finished", help="ISO timestamp")
    args = ap.parse_args()

    with open(args.mutation_log, encoding="utf-8") as f:
        truth = {m["id"]: m["category"] for m in json.load(f)["mutated"]}
    diag = load_diagnosis(args.diagnosis)

    truth_ids = set(truth)
    diag_ids = set(diag)

    correct = [i for i in truth_ids & diag_ids if truth[i] == diag[i]]
    wrong_category = [i for i in truth_ids & diag_ids if truth[i] != diag[i]]
    missed = sorted(truth_ids - diag_ids)              # false negatives: real defects you didn't flag
    false_positives = sorted(diag_ids - truth_ids)      # flagged something that wasn't actually mutated

    print(f"Defects in this run:        {len(truth_ids)}")
    print(f"You flagged:                {len(diag_ids)}")
    print(f"Correct category:           {len(correct)}")
    print(f"Flagged but wrong category: {len(wrong_category)} -> {wrong_category}")
    print(f"Missed entirely:            {len(missed)} -> {missed}")
    print(f"False positives:            {len(false_positives)} -> {false_positives}")

    if args.started and args.finished:
        t0 = datetime.fromisoformat(args.started)
        t1 = datetime.fromisoformat(args.finished)
        minutes = (t1 - t0).total_seconds() / 60
        print(f"\nTime taken: {minutes:.1f} minutes for {len(truth_ids)} defects "
              f"({minutes / max(len(truth_ids), 1):.1f} min/defect)")

    accuracy = len(correct) / len(truth_ids) * 100 if truth_ids else 0.0
    print(f"\nAccuracy: {accuracy:.0f}% ({len(correct)}/{len(truth_ids)} correctly categorized)")


if __name__ == "__main__":
    main()
