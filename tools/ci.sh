#!/bin/sh
# The CI of the study, run on this machine: GitHub Actions is not used.
#
#   tools/ci.sh [fast|full] [COMMIT]
#
# fast (default) lints the code, checks the tables of data/ and runs every test but the recomputation of results/;
# the pre-push hook of .githooks/ runs it on every pushed commit. full recomputes every result against its published
# hash, reproduces the dependence and the cascade exactly, and redraws the figures; run it after a change of data/
# or of src/csai, and once a day.
#
# Both run on a clean detached checkout of COMMIT (default HEAD) in ~/.cache/csai-ci/wt-MODE, never on a working tree
# another session is editing, with the Python packages pinned in requirements.txt installed in ~/.cache/csai-ci/venv.
# A green run leaves a mark in ~/.cache/csai-ci/green/, which the pre-push hook reads instead of running it again.
set -eu

MODE=${1:-fast}
REPO=$(git rev-parse --show-toplevel)
COMMIT=$(git -C "$REPO" rev-parse --verify "${2:-HEAD}^{commit}")
CACHE=${CSAI_CI_CACHE:-$HOME/.cache/csai-ci}
# one checkout per mode, so that a fast run never removes the checkout of a full run still going
WT=$CACHE/wt-$MODE
VENV=$CACHE/venv
# the versions the workflows pinned, outside requirements.txt
TOOLS="pytest==9.1.1 ruff==0.16.10"

case $MODE in fast|full) ;; *) echo "usage: tools/ci.sh [fast|full] [COMMIT]" >&2; exit 2 ;; esac

# The environment is rebuilt when requirements.txt or the tool pins change.
STAMP=$( (cat "$REPO/requirements.txt"; echo "$TOOLS") | shasum -a 256 | cut -c1-16)
if [ "$(cat "$VENV/.stamp" 2>/dev/null)" != "$STAMP" ]; then
    rm -rf "$VENV"
    uv venv -q --python 3.13 "$VENV"
    # shellcheck disable=SC2086
    uv pip install -q --python "$VENV/bin/python" -r "$REPO/requirements.txt" $TOOLS
    echo "$STAMP" > "$VENV/.stamp"
fi
PY=$VENV/bin/python

git -C "$REPO" worktree remove --force "$WT" 2>/dev/null || rm -rf "$WT"
git -C "$REPO" worktree prune
git -C "$REPO" worktree add -q --detach "$WT" "$COMMIT"
trap 'git -C "$REPO" worktree remove --force "$WT" 2>/dev/null || true' EXIT
cd "$WT"
export PATH="$VENV/bin:$PATH"

echo "ci $MODE on $(git log --oneline -1 | cut -c1-72)"
if [ "$MODE" = fast ]; then
    make lint PY="$PY"
    make check PY="$PY"
    make test-fast PY="$PY"
else
    make check PY="$PY"
    make all PY="$PY"
    # the nature of the amounts is classified as reviewed, and every result keeps its published hash
    make test PY="$PY"
    # the dependence ratio and the default cascade are reproduced exactly
    PYTHONPATH=src "$PY" -m csai.dependence > /dev/null
    PYTHONPATH=src "$PY" -m csai.cascade > /dev/null
    git diff --exit-code results/dependence results/dependence.json results/cascade results/cascade.json
    # the figures are redrawn from the tables (rsvg-convert and the fonts of fonts/ installed, see requirements.txt)
    make figures PY="$PY"
fi
mkdir -p "$CACHE/green" && touch "$CACHE/green/$MODE-$COMMIT"
echo "ci $MODE green on $COMMIT"
