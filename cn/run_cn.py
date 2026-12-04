#!/usr/bin/env python3
"""中国語の分析（LDA、Coherence、Word Intrusion Test）を順に実行する入口。

実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/run_cn.py
      一部だけ実行する場合: .venv/bin/python cn/run_cn.py lda word_intrusion key_values

各ステップは別のプロセスとして実行し、所要時間と最大メモリ（最大常駐セットサイズ）を
output/cn/runtime.csv に記録する。結果はすべて output/cn/ に書き出される。
論文の照合用の値は output/cn/key_values.csv に書き出す。
"""
import csv
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"

STEPS = [
    ("lda", "cn/lda_topics.py", "LDA（8トピック）、表1"),
    ("coherence", "cn/coherence.py", "トピック数4〜15の Coherence（c_v）。表1と同じ前処理"),
    ("word_intrusion", "cn/word_intrusion.py", "Word Intrusion Test の Model Precision（付録2）"),
    ("wit_key_consistency", "cn/wit_key_consistency.py", "Word Intrusion Test の正解キーと表1のトピックの語の整合性"),
    ("key_values", "cn/key_values.py", "論文の数値を output/cn/key_values.csv にまとめる"),
]

# env.sh と同じ設定（乱数のハッシュとスレッド数を固定する）。source env.sh をしていなくても子プロセスには入れる
FIXED_ENV = {
    "PYTHONHASHSEED": "0",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
}


def main():
    wanted = sys.argv[1:] or [name for name, _, _ in STEPS]
    unknown = [w for w in wanted if w not in {name for name, _, _ in STEPS}]
    if unknown:
        sys.exit(f"unknown step(s): {', '.join(unknown)} (use: {', '.join(n for n, _, _ in STEPS)})")

    env = os.environ.copy()
    for key, value in FIXED_ENV.items():
        if env.get(key) != value:
            print(f"note: {key} is not {value!r}; setting it for the analysis steps (source env.sh to avoid this note)")
            env[key] = value

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    records = []
    for name, script, description in STEPS:
        if name not in wanted:
            continue
        print(f"=== cn/{name}: {description}", flush=True)
        start = time.perf_counter()
        process = subprocess.Popen([sys.executable, str(ROOT / script)], cwd=ROOT, env=env)
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
        seconds = time.perf_counter() - start
        max_rss_mb = usage.ru_maxrss / 1024  # Linux では KiB 単位
        print(f"=== cn/{name}: {seconds:.1f} s, max RSS {max_rss_mb:.0f} MB, exit {process.returncode}", flush=True)
        records.append({"step": name, "script": script, "seconds": f"{seconds:.1f}",
                        "max_rss_mb": f"{max_rss_mb:.0f}", "exit_code": process.returncode})
        if process.returncode != 0:
            break

    runtime_path = OUT_DIR / "runtime.csv"
    with open(runtime_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["step", "script", "seconds", "max_rss_mb", "exit_code"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    failed = [r for r in records if r["exit_code"] != 0]
    if failed:
        sys.exit(f"step {failed[0]['step']} failed (exit {failed[0]['exit_code']})")


if __name__ == "__main__":
    main()
