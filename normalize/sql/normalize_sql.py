#!/usr/bin/env python3
"""
normalize_sql.py -- database-layer implementation of the same data-contract
normalization step as normalize/ts/normalize.ts, using a SQL VIEW instead of
application code. Uses sqlite3 (Python stdlib) so it runs with zero extra
dependencies; the SQL itself is portable to Postgres/MySQL with minor
dialect changes (noted inline).

This is the other half of the "where should contract-enforcement logic
live" comparison for your interview prep: same input, same output shape,
logic expressed in SQL instead of TypeScript. Worth being able to argue
both sides -- SQL is declarative and close to the data, but harder to unit
test and to get good error messages out of; application code is easier to
test and log from, but duplicates logic the database could enforce once.

Run:
    python3 normalize_sql.py data/raw_records.json out/normalized_sql.json
"""
import json
import sqlite3
import sys


SCHEMA = """
CREATE TABLE raw_records (
    id INTEGER PRIMARY KEY,
    full_name TEXT, customer_name TEXT,
    policy_number TEXT, policyId TEXT,
    premium_amount TEXT,
    account_status TEXT,
    region_code TEXT
);
"""

# Postgres/MySQL note: COALESCE/UPPER/LOWER/ROUND are standard across all three;
# the CAST(... AS REAL) below becomes ::numeric in Postgres, DECIMAL(10,2) in MySQL.
VIEW_SQL = """
CREATE VIEW normalized AS
SELECT
    id,
    COALESCE(full_name, customer_name)              AS name,
    COALESCE(policy_number, policyId)                AS policy,
    ROUND(CAST(premium_amount AS REAL), 2)            AS premium,
    LOWER(account_status)                             AS status,
    UPPER(region_code)                                AS state
FROM raw_records;
"""

KNOWN_STATUSES = {"active", "lapsed", "pending", "cancelled"}


def main():
    if len(sys.argv) != 3:
        print("Usage: normalize_sql.py <input.json> <output.json>")
        sys.exit(2)
    in_path, out_path = sys.argv[1], sys.argv[2]

    with open(in_path, encoding="utf-8") as f:
        raw = json.load(f)

    conn = sqlite3.connect(":memory:")
    conn.execute(SCHEMA)
    for i, r in enumerate(raw):
        conn.execute(
            "INSERT INTO raw_records VALUES (?,?,?,?,?,?,?,?)",
            (
                i,
                r.get("full_name"), r.get("customer_name"),
                r.get("policy_number"), r.get("policyId"),
                str(r.get("premium_amount")) if r.get("premium_amount") is not None else None,
                r.get("account_status"), r.get("region_code"),
            ),
        )
    conn.execute(VIEW_SQL)

    results = []
    for row in conn.execute("SELECT * FROM normalized"):
        rid, name, policy, premium, status, state = row
        # Business-rule validation still has to happen somewhere even with a
        # view doing the mapping -- this is the crux of the comparison: the
        # SQL gets you the *shape*, but constraint logic still needs a home.
        errors = []
        if not name:
            errors.append("missing name/customer_name")
        if not policy:
            errors.append("missing policy_number/policyId")
        if premium is None:
            errors.append("premium not numeric or missing")
        if status not in KNOWN_STATUSES:
            errors.append(f"unrecognized status: {status}")

        if errors:
            results.append({"id": rid, "status": "ERROR", "error": "; ".join(errors)})
        else:
            results.append({
                "id": rid, "status": "OK",
                "data": {"name": name, "policy": policy, "premium": premium, "status": status, "state": state},
            })

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    ok = sum(1 for r in results if r["status"] == "OK")
    print(f"{ok}/{len(results)} records normalized (SQL engine)")


if __name__ == "__main__":
    main()
