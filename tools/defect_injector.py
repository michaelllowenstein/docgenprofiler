#!/usr/bin/env python3
"""
defect_injector.py -- the core "refresher" mechanic.

Takes the known-good baseline (templates/good + data/good) and produces a
candidate set (templates/candidate + data/candidate) where a configurable
number of templates have been deliberately mutated into one of six defect
categories -- the same categories used throughout the project docs:

    field_mapping   -- blanks out or renames a source field the template expects
    namespace       -- (data-side) wraps the record in an unexpected namespace
    rounding        -- changes format-number precision, breaking expected output
    encoding        -- swaps declared encoding / injects a non-ASCII byte issue
    conditional     -- flips a business-rule comparison (e.g. 'active' -> 'inactive')
    xpath_compile   -- corrupts an XPath expression so the template fails to compile

Ground truth is written to answers/mutation_log.json -- deliberately kept
out of templates/candidate and data/candidate so you can triage cold. Don't
open that file until after you've run score.py; that's the whole point of
the exercise.

Usage:
    python3 tools/defect_injector.py --good-templates templates/good --good-data data/good \\
        --out-templates templates/candidate --out-data data/candidate \\
        --answers answers/mutation_log.json --count 22 --seed 7

Re-run with a different --seed any time you want a fresh practice set.
"""
import argparse
import json
import os
import random
import shutil

CATEGORIES = [
    "field_mapping",
    "namespace",
    "rounding",
    "encoding",
    "conditional",
    "xpath_compile",
]

# Default distribution mirrors the project's documented uneven taxonomy:
# field_mapping(7) namespace(4) rounding(2) encoding(2) conditional(3) xpath_compile(4) = 22 of 48
DEFAULT_DISTRIBUTION = {
    "field_mapping": 7,
    "namespace": 4,
    "rounding": 2,
    "encoding": 2,
    "conditional": 3,
    "xpath_compile": 4,
}


def mutate_field_mapping(record_text: str) -> str:
    # Rename <policy> to <policyNumber> so the template's select="policy" misses it.
    return record_text.replace("<policy>", "<policyNumber>").replace("</policy>", "</policyNumber>")


def mutate_namespace(record_text: str) -> str:
    # Wrap the root element in a namespace the template doesn't declare/match.
    return record_text.replace(
        "<customer>", '<customer xmlns="urn:docgen-profiler:unexpected-ns">'
    )


def mutate_rounding(template_text: str) -> str:
    # Drop precision from '0.00' to '0' -- premium renders with no decimals.
    return template_text.replace("format-number(premium, '0.00')", "format-number(premium, '0')")


def mutate_encoding(template_text: str) -> str:
    # Declare the wrong encoding relative to the file's actual (UTF-8) bytes.
    return template_text.replace('encoding="UTF-8"', 'encoding="ISO-8859-1"', 1)


def mutate_conditional(template_text: str) -> str:
    # Flip the eligibility rule's comparison value.
    return template_text.replace("status = 'active'", "status = 'inactive'")


def mutate_xpath_compile(template_text: str) -> str:
    # Corrupt an XPath expression so the stylesheet fails to compile at all.
    return template_text.replace("select=\"state\"", "select=\"state[\"")


def apply_mutation(category: str, template_text: str, record_text: str):
    if category == "field_mapping":
        return template_text, mutate_field_mapping(record_text)
    if category == "namespace":
        return template_text, mutate_namespace(record_text)
    if category == "rounding":
        return mutate_rounding(template_text), record_text
    if category == "encoding":
        return mutate_encoding(template_text), record_text
    if category == "conditional":
        return mutate_conditional(template_text), record_text
    if category == "xpath_compile":
        return mutate_xpath_compile(template_text), record_text
    raise ValueError(f"unknown category {category}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--good-templates", required=True)
    ap.add_argument("--good-data", required=True)
    ap.add_argument("--out-templates", required=True)
    ap.add_argument("--out-data", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--count", type=int, default=sum(DEFAULT_DISTRIBUTION.values()),
                     help="how many templates to mutate (default: 22, the documented baseline)")
    ap.add_argument("--seed", type=int, default=None, help="omit for a different set every run")
    args = ap.parse_args()

    rng = random.Random(args.seed)

    os.makedirs(args.out_templates, exist_ok=True)
    os.makedirs(args.out_data, exist_ok=True)
    os.makedirs(os.path.dirname(args.answers) or ".", exist_ok=True)

    tpl_files = sorted(f for f in os.listdir(args.good_templates) if f.endswith(".xsl"))
    stems = [os.path.splitext(f)[0] for f in tpl_files]

    victims = rng.sample(stems, min(args.count, len(stems)))

    # Build a category queue matching the documented distribution (looped if --count differs)
    category_pool = []
    for cat, n in DEFAULT_DISTRIBUTION.items():
        category_pool.extend([cat] * n)
    rng.shuffle(category_pool)
    while len(category_pool) < len(victims):
        category_pool.append(rng.choice(CATEGORIES))

    mutation_log = []
    for stem, category in zip(victims, category_pool):
        tpl_src = os.path.join(args.good_templates, stem + ".xsl")
        rec_src = os.path.join(args.good_data, stem + ".xml")
        with open(tpl_src, encoding="utf-8") as f:
            tpl_text = f.read()
        with open(rec_src, encoding="utf-8") as f:
            rec_text = f.read()

        new_tpl, new_rec = apply_mutation(category, tpl_text, rec_text)

        with open(os.path.join(args.out_templates, stem + ".xsl"), "w", encoding="utf-8") as f:
            f.write(new_tpl)
        with open(os.path.join(args.out_data, stem + ".xml"), "w", encoding="utf-8") as f:
            f.write(new_rec)

        mutation_log.append({"id": stem, "category": category})

    # Copy through the untouched (still-good) templates/records unchanged
    for stem in stems:
        if stem in victims:
            continue
        shutil.copy(os.path.join(args.good_templates, stem + ".xsl"), os.path.join(args.out_templates, stem + ".xsl"))
        shutil.copy(os.path.join(args.good_data, stem + ".xml"), os.path.join(args.out_data, stem + ".xml"))

    with open(args.answers, "w", encoding="utf-8") as f:
        json.dump({"seed": args.seed, "mutated": mutation_log}, f, indent=2)

    print(f"Mutated {len(mutation_log)} of {len(stems)} templates.")
    print(f"Candidate set: {args.out_templates} / {args.out_data}")
    print(f"Ground truth (don't peek): {args.answers}")


if __name__ == "__main__":
    main()
