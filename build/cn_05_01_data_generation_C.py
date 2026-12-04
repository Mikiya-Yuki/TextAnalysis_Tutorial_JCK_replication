# zhwiki（中国語版Wikipedia）のダンプから、並べ替えキー（categorylinks 表の cl_sortkey）に
# 簡体字の「共产」を含むページを抽出し、本文をプレーンテキストにして JSONL に書き出すスクリプト
#
# パスはパッケージのルート基準で、ダンプの置き場所と出力先はコマンドラインで変えられる。既定の出力先は
# output/cn/build/wiki_articles_zh_communist.jsonl で、同梱データ（data/wiki_articles_zh_communist.jsonl）は上書きしない。
#
# 抽出の動き（2025年9月1日版［20250901］のダンプで確かめたこと。build/cn_audit_dump_selection.py で再確認できる）
#   1. 2025年のダンプの categorylinks 表の列は (cl_from, cl_sortkey, cl_timestamp, cl_sortkey_prefix, cl_type,
#      cl_collation_id, cl_target_id) で、カテゴリ名の列（cl_to）はない（カテゴリは cl_target_id で
#      linktarget 表を参照するが、この表は使っていない）。そのため CAT_REGEX の2つ目の値はカテゴリ名ではなく
#      並べ替えキー（cl_sortkey）である。並べ替えキーは、並べ替えの指定（DEFAULTSORT や [[Category:…|指定]]）が
#      なければ記事名、あれば「指定＋改行＋記事名」で、英字は大文字になる。
#   2. したがって選ばれるのは、少なくとも1つのカテゴリに属し、そのいずれかの並べ替えキーに「共产」を含む
#      ページで、実質的には「記事名に『共产』を含むページ」である。記事名に「共产」を含まないページが入るのは、
#      並べ替えの指定に「共产」を含む場合だけである（同梱の1,482件では「共產主義國家」「共產主義史」「甲央」の3件）。
#      記事名が繁体字（「共產」）のページは、並べ替えの指定に簡体字の「共产」がない限り選ばれない。
#   3. PAGE_REGEX は本文の名前空間（page_namespace = 0）のページだけを読むが、転送ページ（page_is_redirect = 1）は
#      除いていない。転送ページの本文は「#重定向 [[転送先]]」だけなので、出力の本文は「重定向 転送先」などになる
#      （同梱の1,482件のうち189件が転送ページ）。
#   4. page.sql の記事名は空白を「_」で表すが、XMLの記事名は空白のままである。Step 3 は page.sql の記事名と
#      XMLの記事名をそのまま比べるので、記事名に空白を含むページは、選ばれても本文が抽出されない
#      （20250901版では、選ばれた本文名前空間のページ1,738件のうち256件。転送でない記事210件と転送ページ46件）。
#   20250901版では、並べ替えキーの判定で選ばれた page_id は4,246件、そのうち本文の名前空間のページは1,738件、
#   本文が抽出されたのは1,482件（転送でない記事1,293件、転送ページ189件）である。
#
# 実行（任意のステップ。ダンプ約3.8 GB（3ファイルで3,847,961,210バイト）が必要。数十分かかる）:
#   cd <パッケージのルート> && source env.sh
#   .venv/bin/python build/cn_05_01_data_generation_C.py [--dump-dir data/wiki] [--out 出力先]
# ダンプ（data/wiki/ に置く。パッケージには入っていない）:
#   zhwiki-latest-page.sql.gz, zhwiki-latest-categorylinks.sql.gz,
#   zhwiki-latest-pages-articles-multistream.xml.bz2（論文で用いたのは 20250901 版）

import argparse
import gzip
import re
import json
from pathlib import Path
from tqdm import tqdm
import logging
import bz2
import xml.etree.ElementTree as ET
import mwparserfromhell

ROOT = Path(__file__).resolve().parents[1]

# --- ロギング設定 ---
logging.basicConfig(
    format='%(asctime)s : %(levelname)s : %(message)s',
    level=logging.INFO
)

# --- 設定項目 ---
BASE_DIR = ROOT / 'data' / 'wiki'
# 並べ替えキー（cl_sortkey）にこの文字列を含むページを対象とする（2025年のダンプには cl_to の列がないため、
# カテゴリ名ではなく並べ替えキーで判定する。冒頭の説明を参照）
TARGET_CATEGORY_KEYWORDS = ["共产"]
OUTPUT_FILE = ROOT / 'output' / 'cn' / 'build' / 'wiki_articles_zh_communist.jsonl'

# --- ファイルパス ---
PAGE_SQL_GZ = BASE_DIR / 'zhwiki-latest-page.sql.gz'
CATEGORYLINKS_SQL_GZ = BASE_DIR / 'zhwiki-latest-categorylinks.sql.gz'
WIKI_DUMP_XML_BZ2 = BASE_DIR / 'zhwiki-latest-pages-articles-multistream.xml.bz2'

# INSERT文から値のみを抽出するための正規表現
# page 表: (page_id, page_namespace = 0, 'page_title', ...) を読む。転送ページかどうか（page_is_redirect）は見ない
PAGE_REGEX = re.compile(r"\((\d+),0,'(.+?)',")
# categorylinks 表: (cl_from, 'cl_sortkey', ...) を読む。2つ目の値はカテゴリ名ではなく並べ替えキー
CAT_REGEX = re.compile(r"\((\d+),'(.*?)',")

def build_target_title_set():
    """
    page.sql.gzとcategorylinks.sql.gzを処理し、
    並べ替えキーに「共产」を含む本文名前空間のページの記事名（page.sql の表記。空白は「_」）のセットを構築する
    """
    if not (PAGE_SQL_GZ.exists() and CATEGORYLINKS_SQL_GZ.exists()):
        logging.error("SQLダンプファイルが見つかりません。パスを確認してください。")
        return None

    logging.info("Step 1/3: page_id -> title マッピングを作成中...（本文の名前空間。転送ページを含む）")
    id_to_title = {}
    with gzip.open(PAGE_SQL_GZ, 'rt', encoding='utf-8', errors='ignore') as f:
        for line in tqdm(f, desc="Processing page.sql.gz"):
            if not line.startswith("INSERT INTO"): continue
            for match in PAGE_REGEX.finditer(line):
                page_id, page_title = match.groups()
                id_to_title[int(page_id)] = page_title.replace("\\'", "'")
    logging.info(f"-> {len(id_to_title)} 件のページ情報を読み込みました。")

    logging.info("Step 2/3: 並べ替えキー（cl_sortkey）に「共产」を含むpage_idを収集中...")
    target_page_ids = set()
    with gzip.open(CATEGORYLINKS_SQL_GZ, 'rt', encoding='utf-8', errors='ignore') as f:
        for line in tqdm(f, desc="Processing categorylinks.sql.gz"):
            if not line.startswith("INSERT INTO"): continue
            for match in CAT_REGEX.finditer(line):
                # category_title という名前だが、中身は並べ替えキー（cl_sortkey）である
                page_id, category_title = match.groups()
                category_title = category_title.replace('_', ' ').replace("\\'", "'")

                # 部分一致: キーワードが並べ替えキーに含まれているかチェック
                for keyword in TARGET_CATEGORY_KEYWORDS:
                    if keyword in category_title:
                        target_page_ids.add(int(page_id))
                        # 一致するものが見つかったら、この行に対するループは抜ける
                        break

    logging.info(f"-> {len(target_page_ids)} 件のターゲットpage_idが見つかりました（すべての名前空間）。")

    # 本文の名前空間（Step 1 で読んだページ）だけに絞る
    target_titles = {id_to_title[pid] for pid in target_page_ids if pid in id_to_title}
    logging.info(f"-> {len(target_titles)} 件のユニークな記事タイトルを抽出対象とします。")
    return target_titles

def extract_and_write_articles(target_titles):
    """
    WikipediaのXMLダンプを、標準ライブラリを使ってメモリ効率よく処理する
    （XMLの記事名を page.sql の記事名とそのまま比べるため、記事名に空白を含むページは抽出されない）
    """
    if not WIKI_DUMP_XML_BZ2.exists():
        logging.error(f"{WIKI_DUMP_XML_BZ2} が見つかりません。")
        return

    logging.info("Step 3/3: 記事本文の抽出を開始... (標準XMLパーサー使用)")

    count = 0
    # XML の名前空間（要素を探すときに要る）
    ns_match = re.compile(r'\{(.+)\}')

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with bz2.open(WIKI_DUMP_XML_BZ2, "rt", encoding="utf-8", errors="ignore") as f_in, \
         open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:

        # iterparseでXMLをストリーミング処理
        events = ET.iterparse(f_in, events=('start', 'end'))

        elem = None
        namespace = ''

        for event, elem in tqdm(events, desc="Extracting articles"):
            # 名前空間を一度だけ取得する
            if not namespace and elem.tag:
                match = ns_match.match(elem.tag)
                if match:
                    namespace = match.group(1)

            # </page> タグを見つけたら、その記事の処理を行う
            if event == 'end' and elem.tag == f"{{{namespace}}}page":
                title_elem = elem.find(f"{{{namespace}}}title")

                if title_elem is not None and title_elem.text in target_titles:
                    # revision/text のパスから本文を取得（転送ページも除かない）
                    text_elem = elem.find(f"{{{namespace}}}revision/{{{namespace}}}text")
                    if text_elem is not None and text_elem.text:
                        wikicode = mwparserfromhell.parse(text_elem.text)
                        plain_text = wikicode.strip_code().strip()

                        record = {"title": title_elem.text, "text": plain_text}
                        f_out.write(json.dumps(record, ensure_ascii=False) + '\n')
                        count += 1

                # 処理済みの要素をメモリから解放する
                elem.clear()

    logging.info(f"合計 {count} 件の記事を {OUTPUT_FILE} に出力しました。")


def parse_args():
    parser = argparse.ArgumentParser(description="zhwikiダンプから、並べ替えキーに「共产」を含むページを抽出する")
    parser.add_argument("--dump-dir", type=Path, default=BASE_DIR,
                        help="ダンプの置き場所（既定: data/wiki）")
    parser.add_argument("--out", type=Path, default=OUTPUT_FILE,
                        help="出力するJSONL（既定: output/cn/build/wiki_articles_zh_communist.jsonl）")
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_args()
    BASE_DIR = args.dump_dir
    PAGE_SQL_GZ = BASE_DIR / 'zhwiki-latest-page.sql.gz'
    CATEGORYLINKS_SQL_GZ = BASE_DIR / 'zhwiki-latest-categorylinks.sql.gz'
    WIKI_DUMP_XML_BZ2 = BASE_DIR / 'zhwiki-latest-pages-articles-multistream.xml.bz2'
    OUTPUT_FILE = args.out
    titles_to_extract = build_target_title_set()
    if titles_to_extract:
        extract_and_write_articles(titles_to_extract)
    else:
        logging.error("抽出対象のタイトルが見つからなかったため、処理を中断しました。")
