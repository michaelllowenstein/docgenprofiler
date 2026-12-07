#!/usr/bin/env python3
"""
generate_corpus.py

Builds the baseline "known-good" practice corpus for docgen-profiler:
  - templates/good/*.xsl   : 48 XSLT templates across 6 document families
  - data/good/*.xml        : one matching source record per template

Re-run any time you want a fresh baseline (it's deterministic unless you
pass --seed to vary field values, and --edge-cases to sprinkle benign
but unusual values -- missing optional fields, long names, accented
characters, zero amounts -- that are still *valid* and should still pass).

This does NOT inject defects. That's tools/defect_injector.py's job, run
against this known-good baseline.
"""
import argparse
import os
import random
import textwrap

FAMILIES = [
    "policy_notice",
    "claim_confirmation",
    "billing_statement",
    "renewal_letter",
    "payment_receipt",
    "eligibility_notice",
]
VARIANTS_PER_FAMILY = 8  # 6 families x 8 = 48 templates total

STATES = ["CA", "NY", "TX", "FL", "IL", "WA", "AZ", "OH", "GA", "NC"]
STATUSES = ["active", "lapsed", "pending", "cancelled"]
NAMES = [
    "Alex Rivera", "Priya Natarajan", "Søren Holm", "Chidi Okafor",
    "Mei Lin Tan", "Jordan Blackfeather", "Fatima Al-Sayed", "Lukas Bauer",
    "Renée Dubois", "Grace Okonkwo", "Hiroshi Watanabe", "Camille Fontaine",
]

TEMPLATE_BODY = """<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <!-- docgen-profiler :: {family} variant {idx:02d} (template id {tid}) -->
  <xsl:output method="xml" indent="yes" encoding="UTF-8"/>

  <xsl:template match="/customer">
    <document type="{family}" templateId="{tid}">
      <recipient>
        <xsl:value-of select="name"/>
      </recipient>
      <policyNumber>
        <xsl:value-of select="policy"/>
      </policyNumber>

      <!-- conditional disclosure: only certain states require this clause -->
      <xsl:choose>
        <xsl:when test="state = 'CA' or state = 'NY' or state = 'WA'">
          <disclosure>State-specific regulatory disclosure applies for <xsl:value-of select="state"/>.</disclosure>
        </xsl:when>
        <xsl:otherwise>
          <disclosure>Standard disclosure applies.</disclosure>
        </xsl:otherwise>
      </xsl:choose>

      <!-- eligibility / conditional business rule -->
      <xsl:choose>
        <xsl:when test="status = 'active'">
          <eligibility>eligible</eligibility>
        </xsl:when>
        <xsl:otherwise>
          <eligibility>not-eligible</eligibility>
        </xsl:otherwise>
      </xsl:choose>

      <!-- numeric formatting: two decimal places, matches currency rendering rules -->
      <premium>
        <xsl:value-of select="format-number(premium, '0.00')"/>
      </premium>
    </document>
  </xsl:template>
</xsl:stylesheet>
"""

RECORD_BODY = """<?xml version="1.0" encoding="UTF-8"?>
<customer>
  <name>{name}</name>
  <policy>POL-{tid}</policy>
  <premium>{premium}</premium>
  <status>{status}</status>
  <state>{state}</state>
</customer>
"""


def build(out_root: str, seed: int, edge_cases: bool) -> None:
    rng = random.Random(seed)
    tpl_dir = os.path.join(out_root, "templates", "good")
    data_dir = os.path.join(out_root, "data", "good")
    os.makedirs(tpl_dir, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)

    manifest = []
    counter = 1
    for family in FAMILIES:
        for variant in range(1, VARIANTS_PER_FAMILY + 1):
            tid = f"T{counter:03d}"
            name = rng.choice(NAMES)
            state = rng.choice(STATES)
            status = rng.choice(STATUSES)
            premium = round(rng.uniform(42.0, 980.0), 2)

            if edge_cases and rng.random() < 0.15:
                # benign-but-unusual values that should still produce valid output
                premium = 0.0
            if edge_cases and rng.random() < 0.10:
                name = name + " " + rng.choice(["Jr.", "III", "-Ø"])

            tpl_path = os.path.join(tpl_dir, f"{tid}_{family}.xsl")
            rec_path = os.path.join(data_dir, f"{tid}_{family}.xml")

            with open(tpl_path, "w", encoding="utf-8") as f:
                f.write(TEMPLATE_BODY.format(family=family, idx=variant, tid=tid))
            with open(rec_path, "w", encoding="utf-8") as f:
                f.write(
                    RECORD_BODY.format(
                        name=name, tid=tid, premium=premium, status=status, state=state
                    )
                )

            manifest.append({"id": tid, "family": family, "template": tpl_path, "record": rec_path})
            counter += 1

    manifest_path = os.path.join(out_root, "corpus_manifest.csv")
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("id,family,template,record\n")
        for m in manifest:
            f.write(f"{m['id']},{m['family']},{m['template']},{m['record']}\n")

    print(f"Generated {len(manifest)} templates + records under {out_root}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=".", help="project root (default: current dir)")
    ap.add_argument("--seed", type=int, default=42, help="RNG seed (change for a fresh-looking baseline)")
    ap.add_argument("--edge-cases", action="store_true", help="sprinkle benign-but-unusual valid values")
    args = ap.parse_args()
    build(args.out, args.seed, args.edge_cases)
