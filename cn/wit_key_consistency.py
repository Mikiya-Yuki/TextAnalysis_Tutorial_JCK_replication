#!/usr/bin/env python3
"""Word Intrusion Test の正解キーと、表1（LDA）のトピックの語との整合性を確かめる（論文 付録2）。

正解キー（著者が回答フォームの設問と照合して確かめた。2026-10-20）について、回答に現れた語（被験者が選んだ語）と、
cn/lda_topics.py が出す各トピックの上位18語（表1の特徴語彙）を突き合わせて、次を確かめる。
  1. 各問の正解の語（侵入者）が、別のトピックの語に入っているか。
  2. 被験者が選んだ正解以外の語が、その問のトピックの語に入っているか。
  3. 問 k とトピック k を対応させたとき、正解キーと回答に現れた語が上記の条件を満たすか。
     回答に現れた語と正解キーに整合する、設問とトピックの1対1の対応も数える。
  4. 回答者が選んだ侵入語以外の語が、付録2で示した出現確率上位5語に入っているか。
     回答データには誰も選ばなかった選択肢がないため、照合は記録された語に限る。

入力: output/cn/lda_k8_topic_words.csv（先に cn/lda_topics.py を実行する）、
      data/C_word_intrusion_responses.csv、正解キー（cn/word_intrusion.py の CORRECT_INTRUDERS）
実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/wit_key_consistency.py
出力（output/cn/）
  wit_key_consistency.csv  問×選ばれた語ごとの表（どのトピックの何位の語か、など）
  wit_key_consistency.txt  確かめた結果のまとめ
"""
import csv
import itertools
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"
sys.path.insert(0, str(ROOT / "cn"))
from word_intrusion import CORRECT_INTRUDERS, load_responses  # noqa: E402

TOP_PAPER = 5   # 付録2「各トピックにおける出現確率上位5単語」


def main():
    words = {}
    for r in csv.DictReader(open(OUT_DIR / "lda_k8_topic_words.csv", encoding="utf-8")):
        words.setdefault(int(r["topic"]), []).append((int(r["rank"]), r["word"]))
    topics = {t: [w for _, w in sorted(v)] for t, v in words.items()}
    n_top = len(next(iter(topics.values())))

    def where(word, top=None):
        """語が入っているトピックと順位のリスト [(topic, rank), ...]"""
        return [(t, ws.index(word) + 1) for t, ws in sorted(topics.items())
                if word in ws and (top is None or ws.index(word) < top)]

    def fmt(places):
        return " ".join(f"T{t}:{r}" for t, r in places) or "-"

    df, columns = load_responses()
    questions = list(CORRECT_INTRUDERS)
    q_num = {q: int(q[1:]) for q in questions}

    rows, lines = [], []
    chosen_other = {}
    for q in questions:
        key = CORRECT_INTRUDERS[q]
        chosen = Counter(df[columns[q]].dropna())
        chosen_other[q] = sorted(w for w in chosen if w != key)
        for word in [key] + chosen_other[q]:
            own = topics[q_num[q]]
            rows.append({
                "question": q, "word": word, "is_correct_key": int(word == key),
                "n_chosen": chosen.get(word, 0),
                f"topics_top{n_top}": fmt(where(word)),
                "rank_in_topic_k": own.index(word) + 1 if word in own else "",
                f"in_topic_k_top{n_top}": int(word in own),
                f"in_topic_k_top{TOP_PAPER}": int(word in own[:TOP_PAPER]),
                f"in_other_topic_top{n_top}": int(any(t != q_num[q] for t, _ in where(word))),
            })
    pd.DataFrame(rows).to_csv(OUT_DIR / "wit_key_consistency.csv", index=False, encoding="utf-8")

    # --- 3. 設問番号とトピック番号の対応 ---
    lines.append(f"表1のトピックの語: 各トピックの上位{n_top}語（cn/lda_topics.py の出力）")
    lines.append("")
    lines.append(f"[1-3] 問 k とトピック k の対応（上位{n_top}語で判定）")
    ok_all = True
    for q in questions:
        k = q_num[q]
        key = CORRECT_INTRUDERS[q]
        key_in_own = key in topics[k]
        key_places = [p for p in where(key) if p[0] != k]
        others_in_own = {w: (topics[k].index(w) + 1 if w in topics[k] else None) for w in chosen_other[q]}
        ok = (not key_in_own) and bool(key_places) and all(v is not None for v in others_in_own.values())
        ok_all &= ok
        other_txt = "、".join(f"{w}（T{k}:{r}位）" if r else f"{w}（T{k}に無し）" for w, r in others_in_own.items()) or "なし"
        lines.append(f"  {q}: 正解「{key}」は T{k} に{'有り（矛盾）' if key_in_own else '無し'}、"
                     f"他のトピックでは {fmt(key_places) if key_places else '無し（矛盾）'}。"
                     f"正解以外に選ばれた語: {other_txt} → {'整合' if ok else '不整合'}")
    lines.append(f"  → 設問と同じ番号のトピックとの対応は、{'全問で正解キーと回答に整合する' if ok_all else '一部の問で正解キーまたは回答に整合しない'}。")

    # --- 正解キーと回答に整合する対応の列挙 ---
    def feasible(q, top):
        key = CORRECT_INTRUDERS[q]
        out = []
        for t, ws in sorted(topics.items()):
            ws = ws[:top]
            if key in ws:
                continue
            if not any(key in v[:n_top] for t2, v in topics.items() if t2 != t):
                continue
            if all(w in ws for w in chosen_other[q]):
                out.append(t)
        return out

    lines.append("")
    for top in (n_top, TOP_PAPER):
        feas = {q: feasible(q, top) for q in questions}
        perms = [p for p in itertools.permutations(sorted(topics)) if all(p[i] in feas[q] for i, q in enumerate(questions))]
        identity = tuple(q_num[q] for q in questions)
        lines.append(f"[3] 正解キーと回答に整合する各問のトピック候補（上位{top}語で判定）")
        for q in questions:
            lines.append(f"  {q}: {', '.join('T%d' % t for t in feas[q]) or 'なし'}")
        lines.append(f"  1対1の割り当て（8問に8トピック）としてありうる数: {len(perms)}"
                     f"（問 k ＝ トピック k の割り当ては{'含まれる' if identity in perms else '含まれない'}）")
        lines.append("")

    # --- 4. 「出現確率上位5単語」との整合 ---
    lines.append(f"[4] 付録2の「出現確率上位{TOP_PAPER}単語」との整合（問 k ＝ トピック k として）")
    any_outside = False
    for q in questions:
        k = q_num[q]
        outside = [f"{w}（{topics[k].index(w) + 1}位）" for w in chosen_other[q]
                   if w in topics[k] and topics[k].index(w) >= TOP_PAPER]
        if outside:
            any_outside = True
            lines.append(f"  {q}: 正解以外に選ばれた語のうち上位{TOP_PAPER}語の外にあるもの: {'、'.join(outside)}")
    if any_outside:
        lines.append(f"  → 上記の語は、付録2で示した出現確率上位{TOP_PAPER}語の範囲を外れている。")
    else:
        lines.append(f"  → 照合した上位{n_top}語のうち、{TOP_PAPER}位より下の語を選んだ回答はなかった。")
    lines.append("各問を同じ番号のトピックに対応させて照合した。誰も選ばなかった選択肢の順位は回答データからは確認できない。")
    text = "\n".join(lines) + "\n"
    print(text)
    (OUT_DIR / "wit_key_consistency.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
