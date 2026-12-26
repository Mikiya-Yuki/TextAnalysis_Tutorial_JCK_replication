#!/usr/bin/env python3
"""Word Intrusion Test（単語侵入テスト）の Model Precision（論文 付録2）

回答: data/C_word_intrusion_responses.csv（分析に用いた7人の回答。1行が1人。列は元の書き出しと同じ Q1〜Q8）。
すべての行で計算する。

Model Precision（Chang et al. 2009 の MP_k^m）:
  問 k の MP = (正解の侵入者を選んだ被験者の数) ÷ (被験者の数 S)。これを全8問で平均する。

実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/word_intrusion.py

出力（output/cn/）
  word_intrusion_precision.csv  問ごとの正解者数・回答者数・Model Precision
  word_intrusion_summary.json   回答者数、平均 Model Precision など
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"
csv_path = ROOT / "data" / "C_word_intrusion_responses.csv"

# 正解の侵入者（著者が回答フォームの設問と照合し、正しいことを確かめた〔2026-10-20〕）。
# 表1のトピックの語との整合性は cn/wit_key_consistency.py で確かめる
CORRECT_INTRUDERS = {
    "Q1": "武装",
    "Q2": "苏联",
    "Q3": "空军",
    "Q4": "青年",
    "Q5": "牌子",
    "Q6": "藏族",
    "Q7": "日本",
    "Q8": "会议",
}


def load_responses():
    """回答を読み、(回答, 問の列名の対応 {"Q1": 列名, ...}) を返す。"""
    df = pd.read_csv(csv_path)
    columns = {}
    for col in df.columns:
        label = col.split(".")[0]
        if label in CORRECT_INTRUDERS:
            columns[label] = col
    if sorted(columns) != sorted(CORRECT_INTRUDERS):
        raise SystemExit(f"問の列が見つかりません: {sorted(columns)}")
    return df, columns


def precision_table(df, columns):
    """問ごとの正解者数・回答者数・Model Precision と、その平均を返す。"""
    rows = []
    for q_label, correct_word in CORRECT_INTRUDERS.items():
        answers = df[columns[q_label]].dropna()
        total = len(answers)
        correct_count = int((answers == correct_word).sum())
        precision = correct_count / total if total > 0 else 0.0
        rows.append({"question": q_label, "correct_word": correct_word, "n_correct": correct_count,
                     "n_respondents": total, "precision": precision})
    mean_precision = sum(r["precision"] for r in rows) / len(rows)
    return rows, mean_precision


def print_table(title, rows, mean_precision):
    print(f"=== {title} ===")
    print(f"{'問題':<6} {'正解単語':<10} {'正解者数':>8} {'回答者数':>8} {'Precision':>10}")
    print("-" * 50)
    for r in rows:
        print(f"{r['question']:<6} {r['correct_word']:<10} {r['n_correct']:>8} {r['n_respondents']:>8} "
              f"{r['precision']:>10.3f}")
    print("-" * 50)
    print(f"{'平均':<6} {'':10} {'':>8} {'':>8} {mean_precision:>10.3f}\n")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df, columns = load_responses()

    rows, mean_precision = precision_table(df, columns)
    print_table(f"Model Precision（{len(df)} 人の回答）", rows, mean_precision)
    print(f"全トピック平均 Model Precision: {mean_precision:.3f}")

    out = [{"question": r["question"], "correct_word": r["correct_word"], "n_correct": r["n_correct"],
            "n_respondents": r["n_respondents"], "precision": repr(float(r["precision"]))} for r in rows]
    pd.DataFrame(out).to_csv(OUT_DIR / "word_intrusion_precision.csv", index=False, encoding="utf-8")
    summary = {
        "n_respondents": int(len(df)),
        "n_questions": len(CORRECT_INTRUDERS),
        "n_correct_total": int(sum(r["n_correct"] for r in rows)),
        "n_answers_total": int(sum(r["n_respondents"] for r in rows)),
        "mean_precision": float(mean_precision),
    }
    (OUT_DIR / "word_intrusion_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                                         encoding="utf-8")


if __name__ == '__main__':
    main()
