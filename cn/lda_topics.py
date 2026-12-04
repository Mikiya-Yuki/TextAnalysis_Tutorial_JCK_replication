#!/usr/bin/env python3
"""中国語Wikipedia記事のLDAトピック分析（論文 第Ⅱ章2節、表1）

パスはパッケージのルート基準で、結果は output/cn/ にファイルとして保存する。

実行: cd <パッケージのルート> && source env.sh && .venv/bin/python cn/lda_topics.py

出力（output/cn/）
  lda_k8_topics.txt         各トピックの上位18語の表示
  lda_k8_topic_words.csv    topic, rank, word, probability（各トピックの上位18語。表1の特徴語彙）
  lda_k8_summary.json       記事数、辞書の語数などの要約
"""
import json
import logging
import re
import sys
from pathlib import Path

import jieba
import opencc
import pandas as pd
from gensim import corpora, models
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "cn"

# 実行状況をログに出す
logging.basicConfig(
    format='%(asctime)s : %(levelname)s : %(message)s',
    level=logging.INFO
)
# gensim の詳細なログは WARNING 以上だけを表示する
logging.getLogger('gensim').setLevel(logging.WARNING)

# --- 分析のパラメータ設定 ---
INPUT_FILE = ROOT / 'data' / 'wiki_articles_zh_communist.jsonl'  # 分析対象のデータファイル
NUM_TOPICS = 8       # 抽出するトピックの数
RANDOM_SEED = 42     # 乱数シード
NUM_WORDS = 18       # 各トピックについて表示する語数（表1の特徴語彙）

# OpenCC で繁体字を簡体字に変換する
cc = opencc.OpenCC('t2s')

# 漢字（一-龥）以外の文字を除くためのパターン
CJK_CLEANER = re.compile(r'[^一-龥]+')

# ストップワード（重複している語もそのまま残している）
stopwords = {
    '的', '了', '在', '是', '我', '有', '和', '也', '不', '就', '人', '都', '而', '及', '与',
    '或', '之', '其', '者', '以', '于', '为', '被', '则', '从', '使', '得', '由', '可',
    '等', '地', '此', '上', '下', '个', '后', '中', '前', '大', '小', '多', '少', '一',
    '月', '日', '年',

    # 代名詞
    '你', '他', '她', '它', '我们', '你们', '他们', '她们', '它们', '自己', '别人',
    '这', '那', '这些', '那些', '这里', '那里', '哪儿', '哪里', '什么', '谁', '怎么',
    '怎样', '为什么', '几',

    # 助詞・接続詞
    '着', '过', '吧', '吗', '呢', '啊', '呀', '嘛', '嗬',
    '因为', '所以', '但是', '但', '可是', '而且', '并且', '然而', '虽然', '如果',
    '于是', '然后', '由于', '因此', '另外', '还有', '还有',

    # 副詞
    '很', '最', '太', '更', '非常', '十分', '已经', '常常', '必须', '可能', '也许',
    '还', '只', '又', '再', '将', '要', '会', '能', '总', '几乎', '简直',

    # 前置詞
    '把', '向', '跟', '对', '关于', '除了', '当', '给', '根据', '按照',

    # 数詞・量詞
    '二', '三', '四', '五', '六', '七', '八', '九', '十', '百', '千', '万', '亿',
    '两', '些', '点', '种', '次', '回', '块', '只', '条', '位', '名',

    # よく使われる動詞・名詞・形容詞
    '没有', '说', '做', '来', '去', '看', '想', '知道', '觉得', '认为', '进行',
    '时候', '事情', '问题', '情况', '方面', '国家', '社会', '公司', '部门',
    '一个', '一些', '一种', '一样', '所谓', '而已', '各种', '各', '每', '某'
    }


def load_data(file_path):
    """JSONL形式のファイルを1行ずつ読み込み、データフレームに変換する。"""
    logging.info(f"'{Path(file_path).relative_to(ROOT)}' からデータを読み込んでいます...")
    records = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            records.append(json.loads(line))
    logging.info(f"-> {len(records)} 件の記事を読み込みました。")
    return pd.DataFrame(records)


def preprocess_text(text, stopwords):
    """繁体字を簡体字に統一し、漢字以外を除去し、jieba で分割し、ストップワードと1文字語を除く。"""
    text = cc.convert(text)
    text = CJK_CLEANER.sub('', text)
    words = jieba.lcut(text)
    tokens = [word for word in words if word not in stopwords and len(word) > 1]
    return tokens


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # データを読む
    df = load_data(INPUT_FILE)

    # 前処理
    tqdm.pandas(desc="記事のテキストを単語リストに変換中")
    df['tokens'] = df['text'].progress_apply(lambda x: preprocess_text(x, stopwords))
    print("\n--- 前処理後のデータの先頭5行（tokensカラム） ---")
    print(df[['title', 'tokens']].head())

    # 辞書とコーパスを作る
    logging.info("LDAモデルの学習準備（辞書とコーパスの作成）を開始します...")
    dictionary = corpora.Dictionary(df['tokens'])
    n_vocab_before_filter = len(dictionary)
    # 5記事未満にしか出ない語と、全記事の50%を超えて出る語を除く
    dictionary.filter_extremes(no_below=5, no_above=0.5)
    corpus = [dictionary.doc2bow(tokens) for tokens in df['tokens']]

    # LDA を学習する
    logging.info(f"{NUM_TOPICS}個のトピックでLDAモデルの学習を開始します...")
    lda_model = models.LdaModel(
        corpus=corpus,
        id2word=dictionary,
        num_topics=NUM_TOPICS,
        random_state=RANDOM_SEED,
        passes=50,
        alpha='auto',
        eta='auto',
    )

    # 結果を画面とファイルに出す
    lines = [f"\n--- 抽出された{NUM_TOPICS}個のトピック ---"]
    topic_word_rows = []
    topics = lda_model.print_topics(num_words=NUM_WORDS)
    for topic_id, topic_string in topics:
        lines.append(f"トピック {topic_id + 1}:")
        words = re.findall(r'"(.*?)"', topic_string)
        lines.append(f"  キーワード: {' '.join(words)}\n")

        # 語の確率（丸めない値）。並び順が print_topics と同じであることを確かめる
        shown = lda_model.show_topic(topic_id, topn=NUM_WORDS)
        if [w for w, _ in shown] != words:
            sys.exit(f"トピック {topic_id + 1}: print_topics と show_topic の語の並びが一致しません")
        for rank, (word, prob) in enumerate(shown, start=1):
            topic_word_rows.append({"topic": topic_id + 1, "rank": rank, "word": word,
                                    "probability": repr(float(prob))})
        lines.append("-" * 60 + "\n")
    text = "\n".join(lines) + "\n"
    print(text)
    (OUT_DIR / "lda_k8_topics.txt").write_text(text, encoding="utf-8")

    pd.DataFrame(topic_word_rows).to_csv(OUT_DIR / "lda_k8_topic_words.csv", index=False, encoding="utf-8")

    summary = {
        "n_articles": int(len(df)),
        "n_tokens_after_preprocessing": int(df['tokens'].apply(len).sum()),
        "n_vocab_before_filter_extremes": int(n_vocab_before_filter),
        "n_vocab_after_filter_extremes": int(len(dictionary)),
        "num_topics": NUM_TOPICS,
        "random_seed": RANDOM_SEED,
        "passes": 50,
        "alpha": [float(a) for a in lda_model.alpha],
        "num_words_per_topic": NUM_WORDS,
    }
    (OUT_DIR / "lda_k8_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                                 encoding="utf-8")


if __name__ == '__main__':
    main()
