# Every result is recomputed from the tables of data/.
PY ?= python3
MAPS_ROOT ?= $(HOME)/sprezzature-maps
MAPS_FIGURES_ROOT ?= $(HOME)/sprezzature-figures
MAPS_DATE ?= 2026-12-22
export PYTHONPATH := src

.PHONY: all everything results debt dependence cascade figures maps check counts test test-fast manifest
all: results debt
# everything recomputes every result, redraws every figure, rewrites the manifest, then runs the tests (20 to 60
# minutes). The order matters: results before debt (debt reads exposure_sellers_H1.csv), dependence before cascade
# (cascade reads stress_relations.csv), figures after both. Run it serially (no -j).
everything: all dependence cascade figures manifest test

# results also writes results/tables/flows_nature.csv, the nature of every amount (csai.nature)
results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
dependence: ; $(PY) -m csai.dependence && $(PY) -m csai.figdependence
# cascade reads results/dependence/stress_relations.csv (time against money): the dependence runs first
cascade: dependence ; $(PY) -m csai.cascade && $(PY) -m csai.figcascade
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
maps:     ; PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="src:$(MAPS_ROOT):$(MAPS_FIGURES_ROOT)" $(PY) tools/maps.py "$(MAPS_ROOT)" "$(MAPS_DATE)"
check:    ; $(PY) tools/check_data.py
# counts rewrites the row counts marked <!-- n:KEY -->…<!-- /n --> in the Markdown documents, from data/
counts:   ; $(PY) tools/doc_counts.py $(wildcard *.md)
test:     ; $(PY) -m pytest -q tests
# test-fast skips the tests marked slow (the recomputation of every result): the CI of every push runs it
test-fast: ; $(PY) -m pytest -q -m "not slow" tests
# manifest rewrites tests/results.sha256, after a change of results that is meant
manifest: ; $(PY) tests/test_results_unchanged.py
