"""Korean data, step 3 of 4: add the camp of each president (column ``categ``).

Paths are relative to the package root; the file is in ``build/output/kr/``
(the rebuild never overwrites the shipped ``data/``).

Input/Output: build/output/kr/K_presidential_speech_cleaned.csv (overwritten in
place)
categ: 0 = before democratization, 1 = conservative, 2 = progressive.

Order of the optional rebuild: kr_02 -> kr_03 -> kr_04 -> kr_05.
"""
import pandas as pd
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]

# データを読む（作り直しの出力。同梱の data/ は上書きしない）
file_path = PROJECT_DIR / 'build' / 'output' / 'kr' / 'K_presidential_speech_cleaned.csv'
df = pd.read_csv(file_path)

# 大統領名の一覧
unique_presidents = df['대통령'].unique()

# 大統領と陣営の対応（0＝民主化以前、1＝保守系、2＝進歩系）
president_to_category = {
    # 民主化以前 (0)
    '이승만': 0, '윤보선': 0, '박정희': 0, '최규하': 0, '전두환': 0,
    # 民主化以降 - 保守系 (1)
    '노태우': 1, '김영삼': 1, '이명박': 1, '박근혜': 1, '윤석열': 1,
    # 民主化以降 - 進歩系 (2)
    '김대중': 2, '노무현': 2, '문재인': 2
}

# 陣営の列 categ を作る
df['categ'] = df['대통령'].map(president_to_category)

# 対応表にない大統領名があれば知らせる
if df['categ'].isnull().any():
    print("\n警告: カテゴリ分類が不明な大統領がいます。")
    print(df[df['categ'].isnull()]['대통령'].unique())

# ファイルに上書きして保存する
df.to_csv(file_path, index=False, encoding='utf-8-sig')
