#!/usr/bin/env python3
r"""zhwikiダンプで、中国語コーパス（data/wiki_articles_zh_communist.jsonl、1,482件）の抽出条件が
実際にどう働いたかを確かめる（任意のステップ。ダンプが必要。XMLダンプ＝本文は読まない）。

build/cn_05_01_data_generation_C.py の Step 1/2（page.sql.gz と categorylinks.sql.gz の処理）を
同じ正規表現で再現し、あわせて各行を列ごとに正しく読み分けて、次を output/cn/build_audit/ に書く。
  (a) 記事名に「共产」を含まない記事が選ばれた理由（「共产」を含む並べ替えキー cl_sortkey の値）
  (b) 本文の名前空間（0）にある転送でない記事のうち、記事名に「共产」「共產」を含むものの数と、
      そのうち1,482件に入っているものの数、入らなかったものの理由
  (c) 抽出のスクリプトが選んだ記事名のうち、XMLの記事名と突き合わず本文が抽出されなかったもの

2025年のダンプの categorylinks 表には、カテゴリ名の列（cl_to）がなく、2列目は並べ替えキー
（cl_sortkey。ふつうは記事名、DEFAULTSORT などの指定があれば「指定\n記事名」を大文字にしたもの）である。
抽出のスクリプトの正規表現 \((\d+),'(.*?)', はこの並べ替えキーに当たっている。

実行: cd <パッケージのルート> && source env.sh
      .venv/bin/python build/cn_audit_dump_selection.py [--dump-dir data/wiki]
所要時間は約2分、最大メモリは約0.8GB（20250901版のダンプ。XMLは読まない）。

出力（output/cn/build_audit/）
  summary.json                        件数のまとめ（ダンプの完了日時を含む）
  a_exceptions_sortkeys.csv           記事名に「共产」を含まない3件の、カテゴリごとの並べ替えキーと並べ替えの指定
  a_sortkey_hits_title_without_共产.csv 並べ替えキーに「共产」を含むが記事名に含まない本文名前空間のページ
  b_title_candidates.csv              記事名に「共产」「共產」を含む本文名前空間のページ（転送ページを含む）と、1,482件に入ったか
  c_selected_by_extraction_logic.csv    抽出のスクリプトが選んだ本文名前空間のページと、本文が抽出されたか（されなかった理由）
"""
import argparse
import csv
import gzip
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 抽出のスクリプト（build/cn_05_01_data_generation_C.py）の正規表現とキーワード
EXTRACT_PAGE_REGEX = re.compile(r"\((\d+),0,'(.+?)',")
EXTRACT_CAT_REGEX = re.compile(r"\((\d+),'(.*?)',")
KEYWORD = "共产"
KEYWORD_TRAD = "共產"

# 列ごとに読み分けるための正規表現（MySQLの文字列のエスケープを考慮する）
S = r"'((?:[^'\\]|\\.)*)'"
PAGE_ROW = re.compile(
    r"\((\d+),(-?\d+)," + S + r",(\d+),(\d+),([-+0-9.eE]+)," + S + r",(?:" + S + r"|NULL),(\d+),(\d+),"
    r"(?:" + S + r"|NULL),(?:" + S + r"|NULL)\)")
CL_ROW = re.compile(r"\((\d+)," + S + "," + S + "," + S + r",'(page|subcat|file)',(\d+),(\d+)\)")

_ESC = {'0': '\0', "'": "'", '"': '"', 'b': '\b', 'n': '\n', 'r': '\r', 't': '\t', 'Z': '\x1a', '\\': '\\'}


def unescape(s):
    if '\\' not in s:
        return s
    return re.sub(r'\\(.)', lambda m: _ESC.get(m.group(1), m.group(1)), s)


def iter_rows(line, row_regex):
    """INSERT 文の行を、行の頭から順に（すき間なく）読み分ける。読めなければ例外。"""
    pos = line.index(" VALUES ") + len(" VALUES ")
    while True:
        m = row_regex.match(line, pos)
        if m is None:
            raise ValueError(f"cannot parse row at offset {pos}: {line[pos:pos + 200]!r}")
        yield m
        pos = m.end()
        if line.startswith(",", pos):
            pos += 1
            continue
        if line.startswith(";", pos):
            return
        raise ValueError(f"unexpected text after row at offset {pos}: {line[pos:pos + 50]!r}")


def tail_comment(path, marker="-- Dump completed on"):
    """gzip の末尾近くにある mysqldump の完了日時（全体を読むので時間がかかる）。"""
    found = ""
    with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith(marker):
                found = line.strip()
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dump-dir", type=Path, default=ROOT / "data" / "wiki")
    parser.add_argument("--corpus", type=Path, default=ROOT / "data" / "wiki_articles_zh_communist.jsonl")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output" / "cn" / "build_audit")
    args = parser.parse_args()
    page_sql = args.dump_dir / "zhwiki-latest-page.sql.gz"
    cl_sql = args.dump_dir / "zhwiki-latest-categorylinks.sql.gz"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    corpus_titles = [json.loads(l)["title"] for l in open(args.corpus, encoding="utf-8")]
    corpus_set = set(corpus_titles)

    # ---- page.sql.gz ----
    ns0 = {}                 # page_id -> (title, is_redirect, page_len)   （本文の名前空間の全ページ）
    extract_title_diff = {}     # 抽出のスクリプトの正規表現で読んだ記事名が正しい記事名と違うもの
    n_extract_matches = 0
    n_rows_page = 0
    max_touched = ""
    with gzip.open(page_sql, "rt", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("INSERT INTO"):
                continue
            for m in iter_rows(line, PAGE_ROW):
                n_rows_page += 1
                page_id, ns, title = int(m.group(1)), int(m.group(2)), unescape(m.group(3))
                touched = m.group(7)
                if touched > max_touched:
                    max_touched = touched
                if ns == 0:
                    ns0[page_id] = (title, int(m.group(4)), int(m.group(10)))
            for m in EXTRACT_PAGE_REGEX.finditer(line):
                n_extract_matches += 1
                pid, t = int(m.group(1)), m.group(2).replace("\\'", "'")
                r = ns0.get(pid)
                if r is None or r[0] != t:
                    extract_title_diff[pid] = t
    print(f"page.sql: {n_rows_page} rows, {len(ns0)} in namespace 0, extraction regex matches {n_extract_matches}, "
          f"extraction-regex titles differing {len(extract_title_diff)} ({time.time() - t0:.0f} s)", flush=True)

    cand = {pid: v for pid, v in ns0.items() if KEYWORD in v[0] or KEYWORD_TRAD in v[0]}
    title_to_id = {v[0]: pid for pid, v in ns0.items() if v[0] in corpus_set or v[0].replace("_", " ") in corpus_set}

    # ---- categorylinks.sql.gz ----
    target_ids_extract = set()       # 抽出のスクリプトの判定（並べ替えキーに「共产」）で選ばれた page_id
    target_ids_robust = set()     # 同じ判定を、列を正しく読み分けた並べ替えキーで行ったもの
    cand_rows = defaultdict(list) # 記事名に共产/共產を含むページの全カテゴリ行
    hit_rows_other = defaultdict(list)  # 並べ替えキーに共产を含むが、記事名に共产を含まない本文名前空間のページの行
    n_rows_cl = 0
    types = Counter()
    max_cl_ts = ""
    with gzip.open(cl_sql, "rt", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("INSERT INTO"):
                continue
            for m in EXTRACT_CAT_REGEX.finditer(line):
                page_id, category_title = m.groups()
                category_title = category_title.replace('_', ' ').replace("\\'", "'")
                if KEYWORD in category_title:
                    target_ids_extract.add(int(page_id))
            for m in iter_rows(line, CL_ROW):
                n_rows_cl += 1
                cl_from = int(m.group(1))
                sortkey = unescape(m.group(2))
                ts = m.group(3)
                prefix = unescape(m.group(4))
                cl_type = m.group(5)
                target_id = int(m.group(7))
                types[cl_type] += 1
                if ts > max_cl_ts:
                    max_cl_ts = ts
                hit = KEYWORD in sortkey.replace('_', ' ')
                if hit:
                    target_ids_robust.add(cl_from)
                row = {"sortkey": sortkey, "sortkey_prefix": prefix, "cl_type": cl_type,
                       "cl_target_id": target_id, "sortkey_has_kw": int(hit)}
                if cl_from in cand:
                    cand_rows[cl_from].append(row)
                elif hit and cl_from in ns0:
                    hit_rows_other[cl_from].append(row)
    print(f"categorylinks.sql: {n_rows_cl} rows {dict(types)} ({time.time() - t0:.0f} s)", flush=True)

    # ---- 抽出のスクリプトの抽出対象（Step 2 の最後）と、XMLの記事名との突き合わせ ----
    def extract_title(pid):
        return extract_title_diff.get(pid, ns0[pid][0])

    target_titles = {extract_title(pid) for pid in target_ids_extract if pid in ns0}
    # XMLの記事名は page_title の「_」を空白にしたもの。抽出のスクリプトは page.sql の記事名をそのまま比べる
    selected_rows = []
    for pid in sorted(target_ids_extract):
        if pid not in ns0:
            continue
        title, is_redirect, page_len = ns0[pid]
        t = extract_title(pid)
        xml_title = title.replace("_", " ")
        matches_xml = (t == xml_title)
        reason = ""
        if not matches_xml:
            reason = "記事名に空白（page.sql では _）または記号のエスケープがあり、XMLの記事名と一致しない"
        elif page_len == 0:
            reason = "本文が空"
        selected_rows.append({"page_id": pid, "title": xml_title, "is_redirect": is_redirect, "page_len": page_len,
                              "title_has_jiantizi_kw": int(KEYWORD in title), "in_corpus": int(xml_title in corpus_set),
                              "predicted_extracted": int(matches_xml and page_len > 0), "reason_not_extracted": reason})
    predicted = {r["title"] for r in selected_rows if r["predicted_extracted"]}

    # ---- (b) 本文の名前空間・転送でない記事のうち、記事名に共产／共產を含むもの ----
    cand_out = []
    for pid, (title, is_redirect, page_len) in sorted(cand.items()):
        rows = cand_rows.get(pid, [])
        xml_title = title.replace("_", " ")
        in_corpus = int(xml_title in corpus_set)
        reason = ""
        if not in_corpus:
            if is_redirect:
                reason = "転送ページ"
            elif not rows:
                reason = "カテゴリの行がない（並べ替えキーがない）"
            elif not any(r["sortkey_has_kw"] for r in rows):
                reason = "並べ替えキーに「共产」を含まない（記事名が繁体字の「共產」など）"
            elif "_" in title:
                reason = "記事名に空白があり、XMLの記事名と一致しない"
            else:
                reason = "その他"
        cand_out.append({"page_id": pid, "title": xml_title, "has_共产": int(KEYWORD in title),
                         "has_共產": int(KEYWORD_TRAD in title), "is_redirect": is_redirect, "page_len": page_len,
                         "n_category_rows": len(rows), "any_sortkey_has_共产": int(any(r["sortkey_has_kw"] for r in rows)),
                         "in_corpus": in_corpus, "reason_not_in_corpus": reason})

    def count(cond):
        return sum(1 for r in cand_out if cond(r))

    nonredir = [r for r in cand_out if r["is_redirect"] == 0]
    summary = {
        "dump_files": {"page": str(page_sql.name), "categorylinks": str(cl_sql.name)},
        "max_page_touched": max_touched,
        "max_cl_timestamp": max_cl_ts,
        "page_rows": n_rows_page,
        "page_rows_namespace0": len(ns0),
        "page_namespace0_redirects": sum(1 for v in ns0.values() if v[1] == 1),
        "categorylinks_rows": n_rows_cl,
        "categorylinks_rows_by_type": dict(types),
        "extraction_regex_page_matches": n_extract_matches,
        "extraction_regex_titles_differing_from_true_title": len(extract_title_diff),
        "target_ids_extraction": len(target_ids_extract),
        "target_ids_robust": len(target_ids_robust),
        "target_ids_extraction_equals_robust": target_ids_extract == target_ids_robust,
        "target_ids_extraction_in_namespace0": sum(1 for p in target_ids_extract if p in ns0),
        "target_titles_extraction": len(target_titles),
        "target_titles_extraction_redirects": sum(1 for r in selected_rows if r["is_redirect"]),
        "predicted_extracted": len(predicted),
        "predicted_extracted_articles": sum(1 for r in selected_rows if r["predicted_extracted"] and not r["is_redirect"]),
        "predicted_extracted_redirects": sum(1 for r in selected_rows if r["predicted_extracted"] and r["is_redirect"]),
        "selected_not_extracted_articles": sum(1 for r in selected_rows if not r["predicted_extracted"] and not r["is_redirect"]),
        "selected_not_extracted_redirects": sum(1 for r in selected_rows if not r["predicted_extracted"] and r["is_redirect"]),
        "predicted_equals_corpus": predicted == corpus_set,
        "corpus_n": len(corpus_titles),
        "corpus_not_predicted": sorted(corpus_set - predicted),
        "predicted_not_in_corpus": sorted(predicted - corpus_set),
        "selected_not_extracted": [r["title"] for r in selected_rows if not r["predicted_extracted"]],
        "ns0_nonredirect_title_共产": count(lambda r: r["is_redirect"] == 0 and r["has_共产"]),
        "ns0_nonredirect_title_共产_in_corpus": count(lambda r: r["is_redirect"] == 0 and r["has_共产"] and r["in_corpus"]),
        "ns0_nonredirect_title_共產": count(lambda r: r["is_redirect"] == 0 and r["has_共產"]),
        "ns0_nonredirect_title_共產_in_corpus": count(lambda r: r["is_redirect"] == 0 and r["has_共產"] and r["in_corpus"]),
        "ns0_nonredirect_title_both": count(lambda r: r["is_redirect"] == 0 and r["has_共产"] and r["has_共產"]),
        "ns0_redirect_title_共产": count(lambda r: r["is_redirect"] == 1 and r["has_共产"]),
        "ns0_redirect_title_共產": count(lambda r: r["is_redirect"] == 1 and r["has_共產"]),
        "reasons_not_in_corpus_nonredirect_共产": dict(Counter(r["reason_not_in_corpus"] for r in nonredir
                                                             if r["has_共产"] and not r["in_corpus"])),
        "reasons_not_in_corpus_nonredirect_共產": dict(Counter(r["reason_not_in_corpus"] for r in nonredir
                                                             if r["has_共產"] and not r["in_corpus"])),
        "seconds": round(time.time() - t0, 1),
    }

    # ---- (a) 記事名に「共产」を含まないのに選ばれた記事 ----
    exceptions = []
    for title in corpus_titles:
        if KEYWORD in title:
            continue
        pid = title_to_id.get(title)
        rows = cand_rows.get(pid) or hit_rows_other.get(pid) or []
        for r in rows:
            exceptions.append({"page_id": pid, "title": title, **r})
    other_hits = []
    for pid, rows in sorted(hit_rows_other.items()):
        for r in rows:
            other_hits.append({"page_id": pid, "title": ns0[pid][0].replace("_", " "), "is_redirect": ns0[pid][1],
                               "in_corpus": int(ns0[pid][0].replace("_", " ") in corpus_set), **r})

    def write(name, rows):
        with open(args.out_dir / name, "w", encoding="utf-8", newline="") as handle:
            if not rows:
                handle.write("")
                return
            w = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write("a_exceptions_sortkeys.csv", exceptions)
    write("a_sortkey_hits_title_without_共产.csv", other_hits)
    write("b_title_candidates.csv", cand_out)
    write("c_selected_by_extraction_logic.csv", selected_rows)
    summary["dump_completed_page"] = tail_comment(page_sql)
    summary["dump_completed_categorylinks"] = tail_comment(cl_sql)
    summary["seconds_total"] = round(time.time() - t0, 1)
    (args.out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
