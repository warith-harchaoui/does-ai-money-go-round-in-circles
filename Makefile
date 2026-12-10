# Every result is recomputed from the tables of data/.
PY ?= python3
export PYTHONPATH := src

.PHONY: all results debt dependence cascade figures check
all: results debt

results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
dependence: ; $(PY) -m csai.dependence && $(PY) -m csai.figdependence
cascade:  ; $(PY) -m csai.cascade && $(PY) -m csai.figcascade
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
check:    ; $(PY) tools/check_data.py
