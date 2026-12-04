#!/usr/bin/env python3
"""中国語LDAのトピック数ごとの Coherence（c_v）（論文 第Ⅱ章2節「トピック数4から15において…0.53〜0.58」）

前処理は表1と同じ（cn/lda_topics.py の preprocess_text と stopwords をそのまま使う）。
トピック数8のモデルは表1のモデルそのものになる（各トピックの上位18語が表1と一致することを確かめる）。

実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/coherence.py
      （cn/lda_topics.py を先に実行しておくと、トピック数8のモデルと表1の一致を確かめる）

出力（output/cn/）
  coherence_cv.csv        num_topics, coherence_cv（丸めない値）
  coherence_summary.json  記事数、辞書の語数、トピック数8のモデルが表1と一致するか（1／0）など
"""
import csv
import json
import logging
import sys
import warnings
from pathlib import Path

from gensim import corpora, models as gensim_models
from gensim.models import CoherenceModel

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"
DATA = ROOT / "data" / "wiki_articles_zh_communist.jsonl"
TABLE1_WORDS = OUT_DIR / "lda_k8_topic_words.csv"

sys.path.insert(0, str(ROOT / "cn"))
import lda_topics  # noqa: E402  表1の前処理（preprocess_text、stopwords）をそのまま使う

warnings.filterwarnings('ignore')
logging.getLogger('gensim').setLevel(logging.WARNING)

RANDOM_SEED = 42
TOPIC_RANGE = [4, 6, 8, 10, 12, 15]   # 計算するトピック数（論文の「トピック数4から15」）
NUM_WORDS_TABLE1 = 18


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA, encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle]
    tokens = [lda_topics.preprocess_text(r["text"], lda_topics.stopwords) for r in records]
    dictionary = corpora.Dictionary(tokens)
    dictionary.filter_extremes(no_below=5, no_above=0.5)
    corpus = [dictionary.doc2bow(t) for t in tokens]
    print(f"記事数: {len(records)}、辞書の語数: {len(dictionary)}（表1と同じ前処理）", flush=True)

    table1 = None
    if TABLE1_WORDS.exists():
        table1 = {}
        with open(TABLE1_WORDS, encoding="utf-8", newline="") as handle:
            for r in csv.DictReader(handle):
                table1.setdefault(int(r["topic"]), []).append((int(r["rank"]), r["word"]))
        table1 = {t: [w for _, w in sorted(v)] for t, v in table1.items()}

    results = []
    k8_is_table1 = ""
    for n_topics in TOPIC_RANGE:
        lda = gensim_models.LdaModel(
            corpus=corpus,
            id2word=dictionary,
            num_topics=n_topics,
            random_state=RANDOM_SEED,
            passes=50,
            alpha='auto',
            eta='auto',
        )
        cm = CoherenceModel(model=lda, texts=tokens, dictionary=dictionary, coherence='c_v')
        score = cm.get_coherence()
        results.append((n_topics, score))
        print(f"  トピック数={n_topics}: Coherence (c_v) = {score:.4f}", flush=True)
        if n_topics == 8 and table1 is not None:
            words = {t + 1: [w for w, _ in lda.show_topic(t, topn=NUM_WORDS_TABLE1)] for t in range(8)}
            k8_is_table1 = int(words == table1)
            print(f"  トピック数8のモデルの上位{NUM_WORDS_TABLE1}語は表1と{'一致する' if k8_is_table1 else '一致しない'}",
                  flush=True)

    with open(OUT_DIR / "coherence_cv.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["num_topics", "coherence_cv"])
        writer.writerows([(k, repr(float(v))) for k, v in results])

    summary = {
        "preprocessing": "cn/lda_topics.py（表1と同じ）",
        "n_articles": len(records),
        "n_vocab_after_filter_extremes": len(dictionary),
        "topic_range": TOPIC_RANGE,
        "random_seed": RANDOM_SEED,
        "coherence": "c_v",
        "topn": 20,
        "k8_is_table1_model": k8_is_table1,
    }
    (OUT_DIR / "coherence_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf-8")


if __name__ == "__main__":
    main()
