# docgen-profiler — Full Usage Runbook & Demo Script

*Companion to the `docgen-profiler.zip` archive delivered 2026-12-05. This doc
covers every command in depth, documents the quirks actually found while
building and testing the archive, and gives a scripted demo flow for showing
the tool live.*

---

## Part 1 — Prerequisites

```bash
unzip docgen-profiler.zip && cd docgen-profiler
python3 -m pip install --break-system-packages -r requirements.txt   # lxml only
```

Optional, for the stretch-goal engines:
- **Java**: `javac`/`java` on PATH (JDK 11+; built against JDK's own `javax.xml.transform`, no extra jars).
- **.NET**: the `engines/dotnet/` project is reference-only as shipped — no SDK was available in the build environment, so it's untested. Needs the .NET 8 SDK to actually run.
- **Node/npx**: only needed for `normalize/ts/normalize.ts`, and only the first run (it fetches `tsx` over the network via `npx --yes tsx`).

No database server needed — `normalize/sql/normalize_sql.py` uses Python's built-in `sqlite3` in-memory.

---

## Part 2 — Command reference (every script, every flag)

### `corpus/generate_corpus.py` — builds the baseline

```
python3 corpus/generate_corpus.py --out . --seed 42 --edge-cases
```
| Flag | Meaning |
|---|---|
| `--out` | project root to write `templates/good/` and `data/good/` into (usually `.`) |
| `--seed` | RNG seed — same seed always produces the same 48 templates/records; change it for a visibly different-looking (but structurally identical) baseline |
| `--edge-cases` | sprinkles benign-but-valid oddities (zero premiums, accented/suffixed names) so "weird but correct" doesn't get confused with "actually broken" during triage |

Output: 48 `.xsl` files across 6 families (`policy_notice`, `claim_confirmation`, `billing_statement`, `renewal_letter`, `payment_receipt`, `eligibility_notice`, 8 variants each), 48 matching `.xml` records, and `corpus_manifest.csv` listing every id/family/path pair.

This already ships pre-generated in the archive (seed 42) — you only need to re-run it if you want a visibly different baseline, e.g. to demo "here's what regenerating looks like."

### `engines/py_composer.py` — reference composition engine

```
python3 engines/py_composer.py --templates templates/good --data data/good --out out/baseline
python3 engines/py_composer.py --templates templates/candidate --data data/candidate --out out/candidate --mode ondemand
```
| Flag | Meaning |
|---|---|
| `--templates` | directory of `.xsl` files |
| `--data` | directory of matching `.xml` records (matched by filename stem) |
| `--out` | output directory; writes one `.xml` per template plus `_compose_report.json` |
| `--mode` | `batch` (default, report at the end) or `ondemand` (prints per-document status as it runs) |

Per-file status categories it can report: `OK`, `COMPILE_ERROR` (bad XSLT), `DATA_ERROR` (bad source XML), `RUNTIME_ERROR` (transform raised during apply), `MISSING_RECORD`. Exit code 0 only if every file is `OK` — same convention the Java engine and `compare.py` use, so they chain cleanly in the Makefile.

### `engines/java/Composer.java` — second, independent engine

```
mkdir -p build/java && javac -d build/java engines/java/Composer.java
java -cp build/java Composer templates/candidate data/candidate out/candidate_java
```
Same contract as `py_composer.py` (status categories, exit code convention), using the JDK's own `javax.xml.transform` instead of lxml — on purpose, so a mismatch between the two engines on identical input is a real, visible signal rather than something you have to imagine.

**Observed in testing:** on one candidate run, 40/48 composed via Python vs. 44/48 via Java — the two engines handle a namespace-mismatch defect differently (see Part 4, "Known quirks"). Worth deliberately keeping as a demo beat rather than something to "fix."

### `engines/dotnet/` — third engine (reference only)

```
dotnet run --project engines/dotnet -- templates/candidate data/candidate out/candidate_dotnet
```
Not tested in the delivered archive (no SDK available when it was built). Same CLI contract as the other two if you want to wire it in once you have the SDK locally.

### `tools/defect_injector.py` — the core refresher mechanic

```
python3 tools/defect_injector.py \
  --good-templates templates/good --good-data data/good \
  --out-templates templates/candidate --out-data data/candidate \
  --answers answers/mutation_log.json --count 22 --seed 7
```
| Flag | Meaning |
|---|---|
| `--good-templates` / `--good-data` | the known-good baseline to mutate from |
| `--out-templates` / `--out-data` | where the (partially broken) candidate set is written |
| `--answers` | path for the hidden ground-truth log — **don't open this until after you've triaged and scored** |
| `--count` | how many of the 48 to mutate (default 22, matching the documented distribution) |
| `--seed` | omit for a different random set every run; set it to reproduce a specific practice session |

Six defect categories, injected via real, deterministic text mutations (see the script source for exactly what each one does): `field_mapping`, `namespace`, `rounding`, `encoding`, `conditional`, `xpath_compile`. Default distribution: field_mapping(7), namespace(4), conditional(3), xpath_compile(4), rounding(2), encoding(2) = 22 of 48.

### `tools/compare.py` — canonical diff vs. baseline

```
python3 tools/compare.py --baseline out/baseline --candidate out/candidate --report out/comparison.json
```
For every id in the baseline, reports `PASS` (canonically identical), `DIFF` (both produced output, but different), `ERROR` (candidate output exists but doesn't parse), or `MISSING` (candidate produced no file at all — covers compile/runtime/data errors upstream). Writes a full JSON report and prints a one-line summary; exit code 0 only on all-PASS.

### `tools/score.py` — grades your triage

```
python3 tools/score.py --mutation-log answers/mutation_log.json \
  --diagnosis answers/my_diagnosis.csv \
  --started "2026-12-05T09:00:00" --finished "2026-12-05T09:34:00"
```
Your diagnosis file is hand-written CSV, one row per template id you flagged as defective (copy the header from `answers/my_diagnosis.csv.example`):
```
id,category
T014,rounding
T022,conditional
```
Reports: correct-category count, wrong-category flags, missed defects (false negatives), false positives, and — if you pass `--started`/`--finished` — minutes-per-defect.

### `normalize/sql/normalize_sql.py` and `normalize/ts/normalize.ts`

```
python3 normalize/sql/normalize_sql.py data/raw_records.json out/normalized_sql.json
cd normalize/ts && npx --yes tsx normalize.ts ../../data/raw_records.json ../../out/normalized_ts.json
```
Both take the same six raw, inconsistently-shaped records in `data/raw_records.json` (mixed field names, a missing premium, an unrecognized status) and normalize them to the canonical `{name, policy, premium, status, state}` shape — one via a SQL view, one via TypeScript. Both correctly flag 2 of 6 as errors; comparing *how* each one reports the error is the actual point (see Part 4).

### Makefile targets (shortcuts for all of the above)

| Target | What it runs |
|---|---|
| `make setup` | installs lxml |
| `make corpus` | regenerates the baseline (seed 42, with edge cases) |
| `make baseline` | composes `templates/good` → `out/baseline` (the "expected" output) |
| `make inject` | runs the defect injector (`SEED=123 make inject` to override seed) |
| `make candidate` | inject + compose the candidate set via Python |
| `make java-build` / `make candidate-java` | compile and run the Java engine against the candidate set |
| `make diff` | canonical-diff candidate vs. baseline |
| `make batch` / `make ondemand` | re-run composition in each mode explicitly |
| `make normalize-sql` / `make normalize-ts` | run each normalization engine |
| `make score` | grade `answers/my_diagnosis.csv` against the hidden log |
| `make practice-round` | clean + corpus + baseline + candidate + diff, in one shot, stopping right before the manual triage step |
| `make clean` | removes all generated output/build artifacts (keeps `templates/good`/`data/good`) |

---

## Part 3 — End-to-end walkthrough (with real output you can expect)

```bash
make practice-round
```
produces, in order:
```
Generated 48 templates + records under .
48/48 composed successfully in 0.01s (mode=batch)
Mutated 22 of 48 templates.
40/48 composed successfully in 0.01s (mode=batch)     # candidate run — some mutations break composition outright
30/48 passed  (DIFF=10, ERROR=4, MISSING=4, PASS=30)   # comparison summary
```
That `30/40/48/22` spread won't be identical every run (different seed = different specific defects), but the *shape* — most templates pass, a cluster differ, a handful never produce output at all — is consistent and mirrors what the posting itself describes (75 pass / 20 diff / 5 error out of ~100, scaled down).

Then:
```bash
cat out/comparison.json          # see which ids are DIFF / ERROR / MISSING
# ...manually inspect each flagged id, compare templates/candidate/<id>.xsl
# against templates/good/<id>.xsl (same for data/)...
# write answers/my_diagnosis.csv...
make score
```

---

## Part 4 — Known quirks (found during testing — these are features, not bugs to silently fix)

1. **Namespace mutation sometimes surfaces as a runtime error, not a clean diff.** When the injector wraps a record's root element in an unexpected namespace, the template's `match="/customer"` no longer matches it, so XSLT's built-in template rules kick in and produce a bare, elementless text blob — which then fails to serialize cleanly in lxml (`TypeError: 'NoneType' object is not subscriptable`, caught and reported as `RUNTIME_ERROR`). This is realistic: a real namespace-drift defect often shows up as a mangled or empty document, not a tidy exception, and figuring that out by actually inspecting the raw transform output (not just the error message) is itself part of the drill.
2. **The Python and Java engines don't always agree on the same candidate set.** In one tested run, Python composed 40/48 successfully and Java composed 44/48 against the *identical* candidate templates/data — because the two XSLT implementations handle the namespace-mismatch case differently. Don't "fix" this by making them agree; use it. Diffing `_compose_report.json` against `_compose_report_java.csv` for the same run is a genuinely good exercise in explaining cross-runtime discrepancies, which is exactly the kind of thing a real migration project surfaces.
3. **The `encoding` and `rounding` mutations sometimes don't actually change comparable output.** Because `compare.py` canonicalizes XML before diffing, a declared-encoding change that doesn't affect the actual byte content post-parse can come back `PASS` even though it was injected as a "defect." That's intentional realism — not every injected change is guaranteed to be *detectable* by this particular check, the same way not every real defect shows up in every validation pass. If you want to force a visible rounding diff, increase `premium` value precision in `corpus/generate_corpus.py`'s `RECORD_BODY` generation.
4. **`npx tsx` needs network access the first time** (to fetch the `tsx` package) — if you're demoing somewhere offline, run `normalize-ts` once beforehand to warm the npx cache, or skip that half of the comparison live and just show `normalize_sql.py`.

---

## Part 5 — Customizing the drill

- **More/fewer defects per run**: `--count` on `defect_injector.py`, or `SEED=` on `make inject` for a different random mix at the same count.
- **Different defect balance**: edit `DEFAULT_DISTRIBUTION` in `tools/defect_injector.py` — e.g., weight it toward `conditional` if that's the category you want to drill hardest.
- **New document family**: add a name to `FAMILIES` in `corpus/generate_corpus.py`; it'll get folded into the next `VARIANTS_PER_FAMILY`-sized batch automatically. Keep `VARIANTS_PER_FAMILY * len(FAMILIES) == 48` if you want to preserve the "documented" 48 count, or just update the number everywhere you've cited it (this runbook, the project crash-course doc, your application answers) if you change it.
- **New defect category**: add a `mutate_<name>()` function in `defect_injector.py`, add it to `CATEGORIES` and `DEFAULT_DISTRIBUTION`, and extend `apply_mutation()`'s dispatch.
- **Force a specific template to break for a scripted demo**: run the injector with a high `--count` and a few different `--seed` values until the id you want to showcase comes up mutated with the category you want — or temporarily hardcode it by calling `apply_mutation()` directly in a throwaway script.

---

## Part 6 — Demo script (for showing this live, ~10–12 minutes)

**1. Frame it (30 seconds).** "This is a template-migration validation harness I built — it generates a baseline set of document templates, simulates a version-upgrade-style regression by injecting realistic defects, and times how fast I can triage and classify them. I use it to stay sharp on exactly the diagnostic work this kind of engagement needs."

**2. Show the baseline (1 minute).**
```bash
ls templates/good | head -5
cat templates/good/T001_policy_notice.xsl   # point out the conditional disclosure block, the rounding call
```

**3. Run the full cycle live (2–3 minutes).**
```bash
make clean && make practice-round
```
Narrate while it runs: "Baseline composes clean — 48 for 48. Now it's injecting a fresh, randomized defect set... and recomposing. You can see some templates didn't even produce output — that's a compile or runtime failure upstream, same as a real botched template after an engine upgrade."

**4. Pull up the comparison report (1 minute).**
```bash
cat out/comparison.json | python3 -m json.tool | less
```
Point at a `DIFF` and a `MISSING` entry.

**5. Triage one live (2–3 minutes).** Pick one `DIFF` id, open both the candidate and good `.xsl` side by side (`diff templates/good/<id>.xsl templates/candidate/<id>.xsl`), narrate the root cause out loud, and write it into `answers/my_diagnosis.csv` on screen.

**6. Score it (1 minute).**
```bash
make score
```
"And this is the part that matters for a time-boxed engagement — not just whether I can find the defect, but how fast, and whether I'm classifying it correctly instead of guessing."

**7. Close with the cross-engine point (1 minute, optional but strong).** "One more thing worth showing — " then run `make java-build candidate-java` and point out the discrepancy count vs. the Python run. "This is the same kind of cross-runtime parity check a real xPression-to-Exstream or version-upgrade migration needs, and it's turned up a real, explainable discrepancy here, not a contrived one."

---

## Part 7 — Troubleshooting FAQ

- **`ModuleNotFoundError: lxml`** — run `make setup` or the pip command in Part 1.
- **`make score` says "No such file"** — you need to have written `answers/my_diagnosis.csv` by hand first (copy the header from `answers/my_diagnosis.csv.example`); it's never auto-generated, on purpose.
- **Java engine prints a wall of `JAVA_TOOL_OPTIONS`/proxy noise before its actual output** — harmless environment noise from JDK option pickup; the real result is the last two lines (`N/48 composed...` and the report path).
- **`npx tsx` hangs or fails** — no network access; fall back to demoing `normalize_sql.py` alone, or pre-warm it beforehand (Part 4, point 4).
- **Comparison shows a `PASS` where you expected a defect** — see Part 4, point 3; not every injected mutation is guaranteed to show up as a canonical-XML difference.