"""Korean data, step 2 of 4: remove hanja and identify failed text extractions.

Paths are relative to the package root; input and output are in
``build/output/kr/`` (the rebuild never overwrites the shipped ``data/``).
The functions ``failed_extraction_reason`` and ``split_failed_extractions``
identify speeches whose text could not be obtained (kr_02 wrote an error
message, or nothing, into ``body``).  Such speeches are treated as missing
and removed from the analysis data by build/kr_05_make_analysis_data.py; they
cannot be removed here because the camp (``categ``) that defines the analysis
target is only added by kr_04.

Input : build/output/kr/K_presidential_speech.csv          (output of kr_02)
Output: build/output/kr/K_presidential_speech_cleaned.csv  (``body`` -> ``body_clean``)

Order of the optional rebuild: kr_02 -> kr_03 -> kr_04 -> kr_05.
"""

import pandas as pd
import re
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]

# --- 定数の定義 ---
# 作り直しの入出力は build/output/kr/ に置く。同梱の data/ は上書きしない。
BUILD_OUTPUT_DIR = PROJECT_DIR / 'build' / 'output' / 'kr'
INPUT_FILE_PATH = str(BUILD_OUTPUT_DIR / 'K_presidential_speech.csv')
OUTPUT_FILE_PATH = str(BUILD_OUTPUT_DIR / 'K_presidential_speech_cleaned.csv')
TARGET_COLUMN = 'body'
NEW_COLUMN = 'body_clean'
# CJK統合漢字のUnicode範囲にマッチする正規表現パターン
HANJA_REGEX_PATTERN = r'[\u4e00-\u9fff]+'

# 本文を取得できなかったときに kr_02 が body に書く文字列の先頭と、除く理由の名前。
# 「OCRエラー」は、文字が画像として収められたPDF（テキスト層のないPDF）で、本文を取得できなかった演説。
# kr_02 はこうしたPDFにOCRを試みるが、同梱のデータを作った環境にはTesseractがなく、OCRは行われていない。
FAILED_EXTRACTION_MARKERS = {
    'OCRエラー': 'ocr_error',
    'リンクなし': 'no_link',
    'HTTPエラー': 'http_error',
    'アクセスエラー': 'access_error',
    '予期せぬエラー': 'unexpected_error',
    'サポート外の形式': 'unsupported_format',
    'テキスト抽出不可': 'text_extraction_failed',
    '内容なし': 'no_content',
}
# 本文が空（PDFから取れた行が2行以下）のときの理由の名前。
EMPTY_BODY_REASON = 'empty_body'
EXCLUSION_REASON_COLUMN = 'exclusion_reason'

def preprocess_korean_text(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pandas DataFrameの指定されたテキスト列から漢字を除去し、新しい列として追加する。

    Args:
        df (pd.DataFrame): 処理対象のDataFrame。
                           TARGET_COLUMN が含まれている必要がある。

    Returns:
        pd.DataFrame: 漢字が除去され、NEW_COLUMN が追加されたDataFrame。
    """
    print(f"'{TARGET_COLUMN}' 列から漢字を除去しています...")

    # 対象列が存在するか確認
    if TARGET_COLUMN not in df.columns:
        print(f"エラー: DataFrameに '{TARGET_COLUMN}' 列が見つかりません。", file=sys.stderr)
        sys.exit(1)

    # 元のDataFrameのコピーを作成し、新しい列を追加
    df_processed = df.copy()

    # 対象列のNaN値を空文字列に置換し、漢字を除去して新しい列に格納
    df_processed[NEW_COLUMN] = df_processed[TARGET_COLUMN].fillna('').str.replace(HANJA_REGEX_PATTERN, '', regex=True)

    # 元の 'body' 列を削除
    df_processed = df_processed.drop(columns=[TARGET_COLUMN])

    return df_processed

def failed_extraction_reason(text) -> str | None:
    """
    本文を取得できなかった演説なら除く理由の名前を、取得できていれば None を返す。

    body（漢字を除く前）と body_clean（除いた後）のどちらにも使える。印の文字列に
    含まれる漢字（「予期」「外」「形式」「抽出不可」「内容」）は body_clean では
    消えているので、漢字を除いた印でも判定する。
    """
    if pd.isna(text) or not str(text).strip():
        return EMPTY_BODY_REASON
    text = str(text)
    for marker, reason in FAILED_EXTRACTION_MARKERS.items():
        if text.startswith(marker) or text.startswith(re.sub(HANJA_REGEX_PATTERN, '', marker)):
            return reason
    return None

def split_failed_extractions(df: pd.DataFrame, column: str = NEW_COLUMN) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    本文を取得できた行（列は元のまま）と、取得できなかった行（理由の列を足す）に分ける。
    """
    reasons = df[column].map(failed_extraction_reason)
    kept = df[reasons.isna()].copy()
    excluded = df[reasons.notna()].copy()
    excluded[EXCLUSION_REASON_COLUMN] = reasons[reasons.notna()]
    return kept, excluded

def main():
    """
    スクリプトのメイン実行関数。
    データの読み込み、前処理の実行、結果の表示を行う。
    """
    try:
        # CSVファイルをDataFrameに読み込む
        print(f"'{INPUT_FILE_PATH}' を読み込んでいます...")
        df = pd.read_csv(INPUT_FILE_PATH)

        # テキストの前処理を実行
        df_cleaned = preprocess_korean_text(df)

        # 結果の検証と表示
        print("\n--- 処理結果のプレビュー ---")
        # クリーニング後のテキストを表示
        print(df_cleaned.head())

        # 本文を取得できなかった演説の数（除くのは kr_05 で、分析対象の行に限る）
        _, failed = split_failed_extractions(df_cleaned)
        print("\n--- 本文を取得できなかった演説（全期間、理由別） ---")
        print(failed[EXCLUSION_REASON_COLUMN].value_counts().to_string())

        # 結果を新しいCSVファイルに保存する
        print(f"\n処理結果を '{OUTPUT_FILE_PATH}' に保存しています...")
        df_cleaned.to_csv(OUTPUT_FILE_PATH, index=False, encoding='utf-8-sig')

    except FileNotFoundError:
        print(f"エラー: ファイル '{INPUT_FILE_PATH}' が見つかりません。", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"予期せぬエラーが発生しました: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
