#!/usr/bin/env python3
"""論文に載る中国語の数値を output/cn/key_values.csv（列: key, value。丸めない値）にまとめる。

cn/lda_topics.py、cn/coherence.py、cn/word_intrusion.py の出力（output/cn/）を読む。
キーの定義（論文のどこに載る値か、論文の値、小数の桁数）は checks/expected_cn.csv にある。

表1の特徴語彙は論文では邦訳で載っているため、再現したトピックの上位18語（中国語）を
cn/table1_glossary_ja.csv（表1で用いた訳語の対応表。中国語の語1つに訳語1つ）で訳し、
「、」で区切った文字列にして論文の表記と比べられるようにする。対応表にない語は［語］と書く。

実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/key_values.py
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"
GLOSSARY = ROOT / "cn" / "table1_glossary_ja.csv"
WIT_CSV = ROOT / "data" / "C_word_intrusion_responses.csv"
CORPUS = ROOT / "data" / "wiki_articles_zh_communist.jsonl"
REDIRECT_TEXT = re.compile(r"^\s*#?\s*(重定向|REDIRECT)", re.IGNORECASE)


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    values = []

    def add(key, value):
        values.append((key, value))

    # --- コーパスとLDA（表1） ---
    lda = read_json(OUT_DIR / "lda_k8_summary.json")
    add("cn.corpus.n_articles", lda["n_articles"])
    # コーパスの説明（記事名に「共产」を含む記事）の例外の数（参考値。data/README.md §2）
    with open(CORPUS, encoding="utf-8") as handle:
        titles = [json.loads(line)["title"] for line in handle]
    if len(titles) != lda["n_articles"]:
        raise SystemExit("コーパスの記事数が LDA の出力と一致しません")
    add("cn.corpus.n_titles_with_keyword", sum("共产" in t for t in titles))
    add("cn.corpus.n_titles_without_keyword", sum("共产" not in t for t in titles))
    add("cn.corpus.n_titles_traditional_keyword", sum("共產" in t for t in titles))
    # 転送ページ（本文が「重定向 転送先」「REDIRECT 転送先」だけのページ）の数。この判定がダンプの
    # page_is_redirect と一致すること（189件）は build/cn_audit_dump_selection.py で確かめた
    with open(CORPUS, encoding="utf-8") as handle:
        texts = [json.loads(line)["text"] for line in handle]
    is_redirect = [bool(REDIRECT_TEXT.match(t)) for t in texts]
    add("cn.corpus.n_redirect_pages", sum(is_redirect))
    add("cn.corpus.n_nonredirect_articles", len(texts) - sum(is_redirect))
    add("cn.corpus.n_nonredirect_titles_with_keyword",
        sum(1 for t, red in zip(titles, is_redirect) if not red and "共产" in t))
    add("cn.lda.num_topics", lda["num_topics"])

    glossary = {r["zh"]: r["ja"] for r in read_csv(GLOSSARY)}
    words = {}
    for r in read_csv(OUT_DIR / "lda_k8_topic_words.csv"):
        words.setdefault(int(r["topic"]), []).append((int(r["rank"]), r["word"]))
    for topic in sorted(words):
        ranked = [w for _, w in sorted(words[topic])]
        add(f"cn.table1.topic{topic}.words", "、".join(glossary.get(w, f"［{w}］") for w in ranked))

    # --- Coherence（c_v） ---
    coh = read_csv(OUT_DIR / "coherence_cv.csv")
    ks = [int(r["num_topics"]) for r in coh]
    cvs = [float(r["coherence_cv"]) for r in coh]
    add("cn.coherence.k_min", min(ks))
    add("cn.coherence.k_max", max(ks))
    add("cn.coherence.cv_min", repr(min(cvs)))
    add("cn.coherence.cv_max", repr(max(cvs)))
    for k, cv in zip(ks, cvs):
        add(f"cn.coherence.cv_k{k}", repr(cv))

    # --- Word Intrusion Test（付録2） ---
    wit = read_json(OUT_DIR / "word_intrusion_summary.json")
    add("cn.wit.n_subjects", wit["n_respondents"])
    add("cn.wit.n_questions", wit["n_questions"])
    # 各問の6語の構成は回答フォームの設問文「请选出与其他5个词语不合群的词」（他の5語と合わない語を選べ）から読む
    with open(WIT_CSV, encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle))
    others = {int(m.group(1)) for col in header for m in [re.search(r"与其他(\d+)个词语", col)] if m}
    if len(others) != 1:
        raise SystemExit(f"設問文から「他の語の数」を一意に読めません: {sorted(others)}")
    n_topic_words = others.pop()
    add("cn.wit.n_topic_words_per_list", n_topic_words)
    add("cn.wit.n_words_per_list", n_topic_words + 1)
    add("cn.wit.random_expectation", repr(1 / (n_topic_words + 1)))
    add("cn.wit.mean_precision", repr(wit["mean_precision"]))
    for r in read_csv(OUT_DIR / "word_intrusion_precision.csv"):
        add(f"cn.wit.precision_{r['question'].lower()}", r["precision"])

    keys = [k for k, _ in values]
    if len(keys) != len(set(keys)):
        raise SystemExit("key が重複しています")
    with open(OUT_DIR / "key_values.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["key", "value"])
        writer.writerows(values)
    print(f"{len(values)} 個の値を {(OUT_DIR / 'key_values.csv').relative_to(ROOT)} に書き出しました。")


if __name__ == "__main__":
    main()
