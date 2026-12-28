# Every result is recomputed from the tables of data/.
PY ?= python3
MAPS_ROOT ?= $(HOME)/sprezzature-maps
MAPS_FIGURES_ROOT ?= $(HOME)/sprezzature-figures
# the study date of csai.conventions, read once (CSAI_STUDY_DATE overrides it there)
MAPS_DATE ?= $(shell PYTHONPATH=src $(PY) -c "from csai.conventions import STUDY_DATE; print(STUDY_DATE)")
export PYTHONPATH := src

.PHONY: all everything results debt dependence cascade figures maps extra-figures all-figures refresh evidence check counts test test-fast verify manifest lint ci ci-full hooks
all: results debt
# everything checks data/, recomputes every result, redraws every figure, and runs the fast tests.
# Run `make manifest` explicitly after an intended result change, and `make verify` for full reproducibility.
everything: check all dependence cascade figures test-fast

# results also writes results/tables/flows_nature.csv, the nature of every amount (csai.nature)
results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
dependence: ; $(PY) -m csai.dependence && $(PY) -m csai.figdependence
# cascade reads results/dependence/stress_relations.csv (time against money): the dependence runs first
cascade: dependence ; $(PY) -m csai.cascade && $(PY) -m csai.figcascade
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
maps:     ; PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="src:$(MAPS_ROOT):$(MAPS_FIGURES_ROOT)" $(PY) tools/maps.py "$(MAPS_ROOT)" "$(MAPS_DATE)"
extra-figures: ; PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="src:$(MAPS_FIGURES_ROOT)" $(PY) tools/extra_figures.py "$(MAPS_FIGURES_ROOT)" "$(MAPS_DATE)"
all-figures: figures maps extra-figures
# refresh rewrites the counts of the documents before the tests, which compare them with data/ and results/
refresh:  check all dependence cascade figures maps extra-figures counts test-fast
evidence: ; $(PY) tools/evidence_tables.py
check:    ; $(PY) tools/check_data.py
# counts rewrites the numbers marked <!-- n:KEY -->…<!-- /n --> and the tables marked <!-- table:NAME --> in the
# Markdown documents, from data/ and results/
counts:   ; $(PY) tools/doc_counts.py $(wildcard *.md)
# test runs every test, the recomputation of every result against tests/results.sha256 included (make ci-full)
test:     ; $(PY) -m pytest -q tests
# test-fast skips the tests marked slow (the recomputation of every result): make ci runs it before every push
test-fast: ; $(PY) -m pytest -q -m "not slow" tests
# verify is another name for test
verify:   test
# manifest rewrites tests/results.sha256, after a change of results that is meant
manifest: ; $(PY) tests/test_results_unchanged.py
lint:     ; $(PY) -m ruff check src tests tools
# the CI runs on this machine, on a clean checkout of HEAD (tools/ci.sh); hooks makes git push refuse a commit
# that ci has not passed: run make ci, then git push
ci:       ; tools/ci.sh fast
ci-full:  ; tools/ci.sh full
hooks:    ; git config core.hooksPath .githooks
