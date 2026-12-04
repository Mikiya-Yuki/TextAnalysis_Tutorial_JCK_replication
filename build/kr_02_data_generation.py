"""Korean data, step 1 of 4: download the presidential speeches and extract text.

Paths are relative to the package root, and the output goes to
``build/output/kr/`` (the rebuild never overwrites the shipped data).  If the
link list is missing, the script stops.

Input : data/K_presidential_speech_link.csv  (shipped, read only: the speech
        list with PDF links from the Public Data Portal, data.go.kr 15084167;
        CP949, as downloaded)
Output: build/output/kr/K_presidential_speech.csv  (a copy of the list with
        the columns title/date/body/end added)

For each speech the PDF given in ``원문보기`` is downloaded (0.5 s between
requests).  Text is taken from the PDF text layer with PyPDF2; only when the
text layer is empty is OCR attempted (Tesseract via pytesseract/pdf2image,
language ``kor``).  Failures are written into ``body`` as messages that start
with リンクなし, HTTPエラー, アクセスエラー, 予期せぬエラー, サポート外の形式,
テキスト抽出不可 or OCRエラー; build/kr_05_make_analysis_data.py removes such
speeches (and those with an empty body) from the analysis data as missing.
The file is saved after every speech, so an interrupted run resumes where it
stopped.

This step needs network access; with about 8,600 PDFs it is expected to
take a few hours (not timed).  It was not re-run for the replication package.
Order of the optional rebuild: kr_02 -> kr_03 -> kr_04 -> kr_05.
"""
# 必要なライブラリは `uv sync --frozen --group build` で入る。OCR には、このほか
# Tesseract（韓国語の学習データ）と Poppler が要る（README.md を参照）。

import os
import shutil
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
import PyPDF2
import io
from tqdm import tqdm
import time

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
# 作り直しの出力先。同梱の data/ は上書きしない（置き換えは手作業で行う。README.mdを参照）。
BUILD_OUTPUT_DIR = PROJECT_DIR / "build" / "output" / "kr"

# OCR のライブラリ（pytesseract、pdf2image）がなければ、OCR は使わない
try:
    import pytesseract
    from pdf2image import convert_from_bytes
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

def prepare_target_file(original_path, target_path):
    """一覧を作業用のファイルにコピーし、本文などを入れる列がなければ足す。

    文字コードは、UTF-8 で読めなければ CP949 で読む。
    """
    data_dir = os.path.dirname(target_path)
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        print(f"ディレクトリ '{data_dir}' を作成しました。")

    if not os.path.exists(original_path):
        # 誤ったデータを作らないよう、処理を止める。
        print(f"エラー: 元ファイル '{original_path}' が見つかりません。"
              "パッケージに同梱の一覧（公共データポータル 15084167）を、"
              "この名前で置いてください（README.mdを参照）。")
        return None

    if not os.path.exists(target_path):
        try:
            shutil.copy(original_path, target_path)
            print(f"'{original_path}' を '{target_path}' にコピーしました。")
        except Exception as e:
            print(f"ファイルのコピー中にエラーが発生しました: {e}")
            return None

    try:
        df = pd.read_csv(target_path, sep=',', engine='python')
    except (UnicodeDecodeError, KeyError):
        try:
            df = pd.read_csv(target_path, sep=',', encoding='cp949', engine='python')
        except Exception as e:
            print(f"両方のエンコーディング(UTF-8, cp949)でファイルの読み込みに失敗しました: {e}")
            return None

    # 本文を入れる列 'title', 'date', 'body', 'end' がなければ作る
    new_cols = ['title', 'date', 'body', 'end']
    if 'body' not in df.columns:
        for col in new_cols:
            df[col] = None
        # '연설문_전체' 列があれば削除する
        if '연설문_전체' in df.columns:
            df = df.drop(columns=['연설문_전체'])
        df.to_csv(target_path, sep=',', index=False, encoding='utf-8-sig')
        print(f"列 {new_cols} を '{target_path}' に追加しました。")

    return df

def extract_text_from_pdf_with_ocr(pdf_content):
    """
    PDFコンテンツを画像に変換し、OCRでテキストを抽出する。
    """
    if not OCR_AVAILABLE:
        return "テキスト抽出不可 (OCRライブラリ未導入)"
    try:
        images = convert_from_bytes(pdf_content)
        ocr_text_parts = []
        for img in images:
            # Tesseractで韓国語のOCRを実行
            page_text = pytesseract.image_to_string(img, lang='kor')
            ocr_text_parts.append(page_text)
        full_ocr_text = "\n".join(ocr_text_parts).strip()
        return full_ocr_text if full_ocr_text else "テキスト抽出不可 (OCR試行)"
    except Exception as ocr_error:
        return f"OCRエラー: {ocr_error}"

def extract_text_from_url(url):
    """URL の資料（PDF か HTML）から本文を取り出す。

    PDF は、テキスト層が空のときだけ OCR を試みる。リンクがないときや失敗したときは、
    その理由の文を返す。
    """
    if pd.isna(url) or not str(url).strip():
        return "リンクなし"

    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        time.sleep(0.5)
        response = requests.get(url, headers=headers, timeout=30, stream=True)
        response.raise_for_status()

        content_type = response.headers.get('Content-Type', '').lower()

        is_pdf = 'application/pdf' in content_type or url.lower().endswith('.pdf')

        if is_pdf:
            pdf_content = response.content
            text_content = ""
            try:
                with io.BytesIO(pdf_content) as pdf_file:
                    reader = PyPDF2.PdfReader(pdf_file)
                    if reader.is_encrypted:
                        reader.decrypt('')
                    pages_text = [page.extract_text() for page in reader.pages if page.extract_text()]
                    text_content = "\n".join(pages_text).strip()
            except Exception:
                text_content = ""

            if text_content:
                return text_content
            else:
                print(f"\nPyPDF2でのテキスト抽出に失敗。OCRを試行します... URL: {url}")
                return extract_text_from_pdf_with_ocr(pdf_content)

        elif 'text/html' in content_type:
            soup = BeautifulSoup(response.content, 'html.parser')
            main_content = soup.find('body') or soup
            return main_content.get_text(separator='\n', strip=True)
        else:
            return f"サポート外の形式: '{content_type}' (URL: {url})"

    except requests.exceptions.HTTPError as e:
        return f"HTTPエラー: {e.response.status_code}"
    except requests.exceptions.RequestException as e:
        return f"アクセスエラー: {e}"
    except Exception as e:
        return f"予期せぬエラー: {e}"

def main():
    """一覧の各演説の本文を取り出し、作業用のファイルに保存する。"""
    original_csv_path = str(DATA_DIR / 'K_presidential_speech_link.csv')
    target_csv_path = str(BUILD_OUTPUT_DIR / 'K_presidential_speech.csv')

    print("--- 処理を開始します ---")

    if OCR_AVAILABLE:
        print("INFO: OCR機能が利用可能です。画像ベースのPDFも処理されます。")
    else:
        print("WARN: OCRライブラリが不足しているため、画像ベースのPDFは処理できません。")
        print("WARN: 詳細は 'README.md' を確認してください。")

    df = prepare_target_file(original_csv_path, target_csv_path)
    if df is None:
        print("--- ファイルの準備に失敗したため、処理を中断します ---")
        return

    print(f"'{target_csv_path}' の処理を開始します。進捗は逐次ファイルに保存されます。")

    with tqdm(total=df.shape[0], desc="演説文抽出中") as pbar:
        for index, row in df.iterrows():
            # 'body'列が空かどうかで未処理か判定する
            if pd.isna(row['body']):
                text = extract_text_from_url(row['원문보기'])

                # 取得したテキストを分割して各列に格納する
                # 取得したテキストがエラーメッセージでないことを確認
                if text and not text.startswith(("リンクなし", "HTTPエラー", "アクセスエラー", "予期せぬエラー", "サポート外の形式", "テキスト抽出不可", "OCRエラー")):
                    # テキストを改行で分割し、空行は除外
                    lines = [line for line in text.splitlines() if line.strip()]

                    # 行数に応じて各列に格納
                    if len(lines) >= 3:
                        df.at[index, 'title'] = lines[0]
                        df.at[index, 'date'] = lines[1]
                        # 3行目から最後から2番目までを結合して本文とする
                        df.at[index, 'body'] = "\n".join(lines[2:-1])
                        df.at[index, 'end'] = lines[-1]
                    elif len(lines) == 2:
                        df.at[index, 'title'] = lines[0]
                        df.at[index, 'date'] = lines[1]
                        df.at[index, 'body'] = ""  # 本文なし
                        df.at[index, 'end'] = ""    # 最終行なし
                    elif len(lines) == 1:
                        df.at[index, 'title'] = lines[0]
                        df.at[index, 'date'] = ""
                        df.at[index, 'body'] = ""
                        df.at[index, 'end'] = ""
                    else: # テキストが空だった場合
                        df.at[index, 'body'] = "内容なし"
                else:
                    # エラーメッセージやリンクなしの場合はbody列に記録
                    df.at[index, 'body'] = text

                try:
                    df.to_csv(target_csv_path, sep=',', index=False, encoding='utf-8-sig')
                except Exception as e:
                    pbar.write(f"エラー: ファイル '{target_csv_path}' の保存に失敗しました。 - {e}")

            pbar.update(1)

    print(f"最終結果は '{target_csv_path}' に保存されています。")

if __name__ == '__main__':
    main()
