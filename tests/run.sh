#!/bin/sh
# Runs the test files at the same time. Each one has its own service, port and folders.
# The layout tests are the slow part, so they are divided over three runs.
# The exit code is 0 only if each run passed.
cd "$(dirname "$0")/.." || exit 1
export BAD=$(mktemp); trap 'rm -f "$BAD"' EXIT       # the full output of each run that failed, printed again at the end
R=tests/test_core.py::test_no_overlap_in_random_chains
{
  ls tests/test_*.py | grep -v "test_core\|test_harness"
  for f in tests/test_harness.py tests/test_harness_misp.py; do for k in "" "not "; do echo "$f -k '${k}(chain or conditions or function)'"; done; done
  echo "tests/test_core.py --deselect $R"
  for start in 0 1 2; do for i in $(seq $start 3 39); do printf '%s[%s] ' "$R" "$i"; done; echo; done
} | tr '[]' '{}' | xargs -d '\n' -P 4 -I@ sh -c 'n=$(echo "@" | tr "{}" "[]"); out=$(eval ".venv/bin/python -m pytest -q $n" 2>&1); r=$?
echo "$out" | grep -E "^(FAILED|ERROR|E  )|passed|failed|error" | sed "s|^|$(echo "$n" | cut -c1-60): |"; [ $r = 0 ] || printf "%s\n" "== $n" "$out" >> "$BAD"; exit $r' && echo "All passed." || { cat "$BAD"; grep -E "^(==|FAILED|ERROR)" "$BAD"; echo "NOT PASSED."; exit 1; }
