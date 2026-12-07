# Practice cadence

## Session 1 -- cold baseline
```
make practice-round          # clean + generate corpus + baseline + inject + candidate + diff
cat out/comparison.json      # see which ids PASS / DIFF / ERROR / MISSING
```
Triage every non-PASS id without looking at `answers/mutation_log.json`. For
each, open the candidate template/record, compare against the matching file
in `templates/good` / `data/good`, and decide which of the six categories it
is. Write your guesses to `answers/my_diagnosis.csv` (copy the header from
`answers/my_diagnosis.csv.example`). Note your start/finish time.

```
make score
```
This is your honest baseline: accuracy, false positives/negatives, and
minutes-per-defect. Don't be discouraged by a rough first number -- that's
the point of a baseline.

## Session 2 -- targeted drill
Whichever category scored worst in Session 1 (usually `conditional`, since
it requires understanding business intent rather than just spotting a syntax
break), re-run with a seed that forces more of that category:

```
SEED=101 make inject candidate diff
```
(Note: the injector samples categories from the documented distribution, so
a few different seeds will naturally vary which categories show up more or
less -- try 2-3 seeds if you want a run weighted toward one category.)

## Before any screening call -- one timed full run
```
make clean
make practice-round
```
Time it start to finish, including writing `answers/my_diagnosis.csv` and
running `make score`. Now you have a real, current number: "I ran N
templates through a version-upgrade simulation, classified defects into six
root-cause categories, and fixed them in M minutes" -- not a rehearsed-
sounding anecdote.

## Stretch goals (optional, once the core loop feels fast)
- `make candidate-java` -- re-run the candidate set through the Java engine
  and diff its `_compose_report_java.csv` against the Python engine's report.
  Any mismatch between the two engines on the *same* candidate set is itself
  a worthwhile thing to explain (engine-specific XSLT quirks).
- `make normalize-sql` and (if you have `npx` with internet access)
  `make normalize-ts` -- compare how the same malformed/missing-field records
  in `data/raw_records.json` get handled by a SQL view vs. application code.
  Useful for articulating the "where should contract validation live" design
  question if it comes up in conversation.
- If you get real xPression/Exstream access later, re-express a few of the
  injected defect categories (namespace drift, rounding, conditional flips)
  as actual xPression template edits, to connect the drill to the real tool.
