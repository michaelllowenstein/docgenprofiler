# docgen-profiler

A self-built template-validation harness for business-document generation,
repurposed as a rehearsal pipeline for OpenText xPression-style migration/
troubleshooting work. Domain-agnostic (generic insurance-flavored business
documents -- notices, confirmations, statements -- not a single vertical).

**Read `REALITY_CHECK.md` first** if you were hoping this came with a real
OpenText xPression/Exstream install -- it doesn't, and can't; see that file
for why and what to do instead.

## What's here

```
corpus/generate_corpus.py      generate the 48-template known-good baseline
templates/good/, data/good/    the baseline itself (6 document families x 8 variants)
tools/defect_injector.py       mutates a subset into templates/candidate + data/candidate,
                                writes hidden ground truth to answers/mutation_log.json
engines/py_composer.py         reference XSLT composition engine (Python + lxml)
engines/java/Composer.java     second, independent XSLT engine (JDK built-in, no deps) --
                                 cross-runtime parity checking against py_composer.py
engines/dotnet/                third engine, C#/.NET -- reference only (no SDK in this
                                 archive's build environment; same honest caveat as the
                                 original project lineage)
normalize/ts/normalize.ts      data-contract normalization, application layer (TypeScript)
normalize/sql/normalize_sql.py same normalization, database layer (SQL view via sqlite3)
tools/compare.py               canonical XML diff: candidate output vs. baseline (expected)
tools/score.py                 grades your triage against the hidden mutation log + timing
answers/                       mutation_log.json lands here after injection -- don't peek
                                 until you've written your diagnosis
PRACTICE_SESSION.md            the drill cadence: cold run -> targeted run -> timed run
REALITY_CHECK.md               honest note on xPression/Exstream local-install limits
```

## Quickstart

```bash
python3 -m pip install --break-system-packages -r requirements.txt   # just lxml

make corpus      # generates templates/good + data/good (48 templates, 6 families)
make baseline    # composes the known-good set -> out/baseline (this is "expected")
make candidate   # injects a fresh defect set, composes it -> out/candidate
make diff        # canonical-diffs candidate vs. baseline -> out/comparison.json

cat out/comparison.json   # see which ids are PASS / DIFF / ERROR / MISSING
```

Then triage cold (see `PRACTICE_SESSION.md`), write `answers/my_diagnosis.csv`,
and run `make score` to find out how you did -- accuracy and time-per-defect,
against the hidden ground truth in `answers/mutation_log.json`.

One command runs the whole cycle up to the point you need to triage by hand:
```bash
make practice-round
```

## Why it's built this way

- **Two independent XSLT engines (Python/lxml + Java's built-in javax.xml.transform)**
  compose the same templates against the same data, so a mismatch between them
  on supposedly-identical input is itself a real signal worth noticing --
  exactly the kind of cross-runtime discrepancy a real version-upgrade project
  has to account for.
- **Six uneven, realistic defect categories** (not five tidy groups of five)
  because real triage queues don't arrive pre-sorted.
- **Hidden ground truth** (`answers/mutation_log.json`) forces cold diagnosis
  instead of pattern-matching a fixture you've already memorized.
- **Fresh seeds every run** (`make candidate SEED=123` via the `inject` target,
  or just re-run `make practice-round`) mean this stays a genuine drill rather
  than a one-time artifact.
- **Batch vs. on-demand modes** (`make batch` / `make ondemand`) mirror the
  actual requirement to validate document-generation workflows both ways.

See the companion project docs for more context:
- `OpenText_xPression_Crash_Course.md` -- terminology, architecture, likely
  interview angles
- `docgen-profiler_Runbook_and_Local_Setup.md` -- the original spec this
  archive implements
