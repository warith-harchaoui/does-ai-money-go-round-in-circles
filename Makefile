# Every result is recomputed from the tables of data/.
PY ?= python3
export PYTHONPATH := src

.PHONY: all results debt dependence cascade numbers figures report check clean
all: results debt

results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
dependence: ; $(PY) -m csai.dependence && $(PY) -m csai.figdependence
cascade:  ; $(PY) -m csai.cascade && $(PY) -m csai.figcascade
numbers:  ; $(PY) report/tools/gen_numbers.py
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
report:   ; bash report/build.sh
check:    ; $(PY) tools/check_data.py
clean:    ; rm -rf report/build
