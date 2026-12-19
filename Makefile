# Every result is recomputed from the tables of data/.
PY ?= python3
export PYTHONPATH := src

.PHONY: all results debt dependence cascade figures check test manifest
all: results debt

# results also writes results/tables/flows_nature.csv, the nature of every amount (csai.nature)
results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
dependence: ; $(PY) -m csai.dependence && $(PY) -m csai.figdependence
# cascade reads results/dependence/stress_relations.csv (time against money): the dependence runs first
cascade: dependence ; $(PY) -m csai.cascade && $(PY) -m csai.figcascade
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
check:    ; $(PY) tools/check_data.py
test:     ; $(PY) -m pytest -q tests
# manifest rewrites tests/results.sha256, after a change of results that is meant
manifest: ; $(PY) tests/test_results_unchanged.py
