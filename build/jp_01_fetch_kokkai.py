"""Fetch the Japanese data (optional build step; needs an internet connection).

Downloads every speech of the House of Councillors Budget Committee
(参議院 予算委員会, 1947-01-01 to 2024-12-31) whose speaker title matches
"内閣総理大臣" from the Diet record search API (国会会議録検索システム 検索用API,
https://kokkai.ndl.go.jp/api.html) and writes them to a CSV file with the
same columns as data/J_senate_pm_speech.csv.

The API matches speakerPosition partially, so the result also contains
acting prime ministers (…内閣総理大臣臨時代理), secretaries, staff of
内閣総理大臣官房, etc. The speeches used in the analysis are selected in
jp/config.R. The shipped data/J_senate_pm_speech.csv (53,146 records) was
downloaded with the same query.

Usage, from the package root (requires the optional "build" dependency
group: `uv sync --frozen --group build`):

    source env.sh
    .venv/bin/python build/jp_01_fetch_kokkai.py
    .venv/bin/python build/jp_01_fetch_kokkai.py --output data/J_senate_pm_speech.csv

By default the result is written to output/jp/build/J_senate_pm_speech.csv,
so that the shipped data file is not overwritten. The API serves 100
records per request and the script waits 3 seconds between requests
(roughly 30-40 minutes in total). Records may be corrected on the server after
our download, so a new download is not guaranteed to be identical to the
shipped file. The record count and SHA-256 of the written file are printed.
"""

# https://kokkai.ndl.go.jp/api.html
import argparse
import csv
import hashlib
import json
import os
import time

import requests

# APIの基本情報
API_ENDPOINT = "https://kokkai.ndl.go.jp/api/speech"
PARAMS = {
    "nameOfMeeting": "予算委員会",
    "from": "1947-01-01",
    "until": "2024-12-31",
    "speakerPosition": "内閣総理大臣",  # 内閣総理大臣の発言に限定（APIは部分一致）
    "nameOfHouse": "参議院",           # 参議院に限定
    "maximumRecords": 100,             # 1回の取得件数を最大値に設定
    "recordPacking": "json"            # 応答形式をJSONに設定
}
DEFAULT_OUTPUT = os.path.join("output", "jp", "build", "J_senate_pm_speech.csv")


def fetch_all_records():
    # データを格納するリスト
    all_records = []

    # データ収集のループ
    next_record_position = 1
    while True:
        print(f"StartRecordからデータを取得中: {next_record_position}")

        # ページングのための開始位置パラメータを設定
        PARAMS["startRecord"] = next_record_position

        try:
            # APIリクエストを送信
            response = requests.get(API_ENDPOINT, params=PARAMS)
            response.raise_for_status()  # HTTPエラーがあれば例外を発生させる

            data = response.json()

            # エラーメッセージをチェック
            if 'message' in data:
                print(f"APIエラー: {data['message']}")
                break

            records = data.get("speechRecord", [])
            if not records:
                print("取得するレコードがありません。")
                break

            # 取得したデータをリストに追加
            all_records.extend(records)

            # 次の取得開始位置を確認
            next_record_position = data.get("nextRecordPosition")
            if not next_record_position:
                print("すべてのデータを取得しました。")
                break

            # サーバー負荷を考慮して3秒待機
            print("3秒間待機します...")
            time.sleep(3)

        except requests.exceptions.RequestException as e:
            print(f"リクエストエラーが発生しました: {e}")
            break
        except json.JSONDecodeError:
            print("JSONのデコードに失敗しました。")
            break
    return all_records


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", default=DEFAULT_OUTPUT,
                        help=f"CSV file to write (default: {DEFAULT_OUTPUT})")
    args = parser.parse_args()

    all_records = fetch_all_records()

    # 取得したデータをCSVファイルに保存
    csv_filename = args.output
    if all_records:
        os.makedirs(os.path.dirname(csv_filename) or ".", exist_ok=True)
        # CSVヘッダーの定義
        keys = all_records[0].keys()

        with open(csv_filename, 'w', newline='', encoding='utf-8') as output_file:
            dict_writer = csv.DictWriter(output_file, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(all_records)

        with open(csv_filename, "rb") as f:
            sha256 = hashlib.sha256(f.read()).hexdigest()
        print(f"データが '{csv_filename}' に保存されました。総件数: {len(all_records)}")
        print(f"SHA-256: {sha256}")
    else:
        print("保存するデータがありません。")


if __name__ == "__main__":
    main()
