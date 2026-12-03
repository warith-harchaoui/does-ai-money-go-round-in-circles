# Everything the report says is recomputed from the tables of data/.
PY ?= python3
export PYTHONPATH := src

.PHONY: all results debt numbers figures report check clean
all: results debt numbers

results:  ; $(PY) -m csai.measures
debt:     ; $(PY) -m csai.debt
numbers:  ; $(PY) report/tools/gen_numbers.py
figures:  ; $(PY) -m csai.figures && $(PY) -m csai.figmobile && $(PY) tools/tidy_svg.py
report:   ; bash report/build.sh
check:    ; $(PY) tools/check_data.py
clean:    ; rm -rf report/build
