/**
 * normalize.ts -- application-layer (TypeScript) implementation of the
 * data-contract normalization step: take a raw customer record, however
 * it arrives (JSON here), and map it to the canonical shape the XSLT
 * templates expect: { name, policy, premium, status, state }.
 *
 * This is one half of the "where should contract-enforcement logic live"
 * comparison -- see normalize/sql/normalize_sql.py for the database-layer
 * equivalent using a SQL view over the same source rows.
 *
 * Run (no build step needed):
 *   npx tsx normalize.ts data/raw_records.json out/normalized_ts.json
 * or compile first:
 *   npx tsc normalize.ts && node normalize.js data/raw_records.json out/normalized_ts.json
 */

interface RawRecord {
  full_name?: string;
  customer_name?: string;
  policy_number?: string;
  policyId?: string;
  premium_amount?: string | number;
  account_status?: string;
  region_code?: string;
}

interface NormalizedRecord {
  name: string;
  policy: string;
  premium: number;
  status: string;
  state: string;
}

const KNOWN_STATUSES = new Set(["active", "lapsed", "pending", "cancelled"]);

function normalizeOne(raw: RawRecord): NormalizedRecord {
  const name = raw.full_name ?? raw.customer_name;
  const policy = raw.policy_number ?? raw.policyId;
  const premiumRaw = raw.premium_amount;
  const status = (raw.account_status ?? "").toLowerCase();
  const state = (raw.region_code ?? "").toUpperCase();

  if (!name) throw new Error("missing name/customer_name");
  if (!policy) throw new Error("missing policy_number/policyId");
  if (premiumRaw === undefined) throw new Error("missing premium_amount");
  if (!KNOWN_STATUSES.has(status)) throw new Error(`unrecognized status: ${status}`);

  const premium = typeof premiumRaw === "string" ? parseFloat(premiumRaw) : premiumRaw;
  if (Number.isNaN(premium)) throw new Error(`premium not numeric: ${premiumRaw}`);

  return { name, policy, premium: Math.round(premium * 100) / 100, status, state };
}

function main() {
  const [, , inPath, outPath] = process.argv;
  if (!inPath || !outPath) {
    console.error("Usage: normalize.ts <input.json> <output.json>");
    process.exit(2);
  }
  const fs = require("fs");
  const raw: RawRecord[] = JSON.parse(fs.readFileSync(inPath, "utf-8"));

  const results: { id: number; status: string; data?: NormalizedRecord; error?: string }[] = [];
  raw.forEach((r, i) => {
    try {
      results.push({ id: i, status: "OK", data: normalizeOne(r) });
    } catch (e: any) {
      results.push({ id: i, status: "ERROR", error: e.message });
    }
  });

  fs.writeFileSync(outPath, JSON.stringify(results, null, 2));
  const ok = results.filter((r) => r.status === "OK").length;
  console.log(`${ok}/${results.length} records normalized (TypeScript engine)`);
}

main();
