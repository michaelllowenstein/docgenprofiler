.PHONY: setup corpus baseline candidate compare-py compare-java diff score batch ondemand normalize clean java-build

PY := python3

setup:
	$(PY) -m pip install --break-system-packages -r requirements.txt

corpus:
	$(PY) corpus/generate_corpus.py --out . --seed 42 --edge-cases

# Baseline: compose the known-good set with the Python (reference) engine.
# This output is "expected" for every later comparison.
baseline:
	$(PY) engines/py_composer.py --templates templates/good --data data/good --out out/baseline

# Inject a fresh defect set (change --seed for a different practice run every time)
inject:
	$(PY) tools/defect_injector.py \
		--good-templates templates/good --good-data data/good \
		--out-templates templates/candidate --out-data data/candidate \
		--answers answers/mutation_log.json --seed $${SEED:-7}

# Candidate: compose the (possibly defective) candidate set -- this is the run you triage.
candidate: inject
	$(PY) engines/py_composer.py --templates templates/candidate --data data/candidate --out out/candidate

java-build:
	mkdir -p build/java
	javac -d build/java engines/java/Composer.java

candidate-java: inject java-build
	java -cp build/java Composer templates/candidate data/candidate out/candidate_java

diff:
	$(PY) tools/compare.py --baseline out/baseline --candidate out/candidate --report out/comparison.json

# Batch mode: whole set, report at the end (mirrors a real nightly regen job)
batch: baseline
	$(PY) engines/py_composer.py --templates templates/candidate --data data/candidate --out out/candidate --mode batch

# On-demand mode: per-document status as it runs (mirrors real-time single-doc generation)
ondemand: baseline
	$(PY) engines/py_composer.py --templates templates/candidate --data data/candidate --out out/candidate --mode ondemand

# After you've triaged out/comparison.json and written answers/my_diagnosis.csv:
score:
	$(PY) tools/score.py --mutation-log answers/mutation_log.json --diagnosis answers/my_diagnosis.csv

normalize-sql:
	$(PY) normalize/sql/normalize_sql.py data/raw_records.json out/normalized_sql.json

normalize-ts:
	cd normalize/ts && npx --yes tsx normalize.ts ../../data/raw_records.json ../../out/normalized_ts.json

clean:
	rm -rf out build templates/candidate data/candidate answers/mutation_log.json

# Full cold-practice cycle in one shot (except the manual diagnosis + score step, which is the point):
practice-round: clean corpus baseline candidate diff
	@echo ""
	@echo "Now triage out/comparison.json, write answers/my_diagnosis.csv, then run:"
	@echo "  make score"
