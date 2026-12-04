#!/usr/bin/env bash
# Run the analyses of the package in order: Japanese -> Chinese -> Korean -> checks.
#
# Usage:
#   ./run_all.sh              run everything
#   ./run_all.sh jp cn        run only the named parts (jp, cn, kr, checks)
#
# Results go to output/. Wall-clock time and peak memory of each part are
# written to output/logs/<part>.time.
set -euo pipefail
cd "$(dirname "$0")"
source env.sh

PY=.venv/bin/python
if [[ ! -x "$PY" ]]; then
  echo "Python environment not found. Run 'uv sync --frozen' first." >&2
  exit 1
fi

run_jp()     { Rscript jp/run_jp.R; }
run_cn()     { "$PY" cn/run_cn.py; }
run_kr()     { "$PY" kr/run_kr.py; }
run_checks() { "$PY" checks/compare.py; }

parts=("$@")
if [[ ${#parts[@]} -eq 0 ]]; then
  parts=(jp cn kr checks)
fi

mkdir -p output/logs
for part in "${parts[@]}"; do
  case "$part" in
    jp|cn|kr|checks) ;;
    *) echo "unknown part: $part (use jp, cn, kr or checks)" >&2; exit 2 ;;
  esac
  echo "=== $part: started $(date '+%F %T')"
  /usr/bin/time -v -o "output/logs/$part.time" bash -c "$(declare -f "run_$part"); PY=$PY run_$part"
  echo "=== $part: finished $(date '+%F %T')"
done
