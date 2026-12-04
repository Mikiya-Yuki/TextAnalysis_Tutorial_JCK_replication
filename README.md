# 「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」のリプリケーションパッケージ

[English version](README.en.md)

## 概要

このパッケージは、論文「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」（御器谷裕樹、于海春、林載桓、伊藤亜聖。『アジア研究』に掲載予定）の第Ⅱ章と付録1〜3の計量分析を、第三者が手元で再実行するためのものである。論文の原稿は含まない。

| 言語 | データ | 手法 | 主なソフト | 論文の図表 |
|---|---|---|---|---|
| 日本語 | 国会会議録（参議院予算委員会の首相の発言） | 潜在意味スケーリング（LSS） | R：quanteda、LSX の `textmodel_lss`（k=300）、RMeCab（分かち書き） | 図2、付録1 |
| 中国語 | 中国語版Wikipediaの記事 | 潜在的ディリクレ配分法（LDA、8トピック） | Python：gensim、jieba | 表1、第Ⅱ章2節（Coherence）、付録2（Word Intrusion Test） |
| 韓国語 | 韓国大統領の演説 | Word2Vec＋線形 SVM | Python：KoNLPy の Okt、gensim の Word2Vec、scikit-learn | 図3(b)、付録3 |

環境を整えた後、`./run_all.sh` を1回実行すると、日本語、中国語、韓国語の分析を順に行い、最後に論文の数値と照合する。結果は `output/` に書き出される。所要時間は、下に示す計算機で合わせて20分ほどである（「所要時間、メモリ、ディスク」）。データを元の資料から作り直す手順（`build/`）は任意で、ネット接続と時間が要る。

## データの出典と利用条件

各データの中身、件数、列、取得日、利用条件、SHA-256 は [data/README.md](data/README.md) にある。利用条件は 2026-10-19 に確かめた。

### データを使う権利

- [x] 著者は、この論文で使ったデータを正当に入手し、使う権利を持つ。
- [x] 著者は、このパッケージに入れたデータを再配布する権利を確かめ、その根拠を data/README.md に記録した。

### データのライセンス

データは元の利用条件に従う（「ライセンス」の節）。中国語版Wikipedia由来の `data/wiki_articles_zh_communist.jsonl` は CC BY-SA 4.0 で、Word Intrusion Test の回答（`data/C_word_intrusion_responses.csv`）は CC BY 4.0 で配布する。

### データの入手

- 同梱したデータは、このパッケージで公開する。日本語（`J_senate_pm_speech.csv`）と韓国語（`K_presidential_speech_analysis.csv`）の本文は、政治上の演説の利用を認める規定（日本の著作権法第40条第1項、韓国の著作権法第24条と第24条の2）に基づいて、著者の判断で同梱した（data/README.md §1、§3）。
- 同梱しない生データ（zhwiki のダンプ、韓国大統領演説の PDF）は公開されている。ただし、zhwiki の20250901版の `page.sql.gz` と `categorylinks.sql.gz` は、公開されている入手先が見つからない（未確認。data/README.md §2）。
- 元のデータの取得に、登録や費用は要らない（国会会議録検索システムの API は手続き不要、data.go.kr のファイルデータはログインなしで無料、Wikimedia のダンプは公開されている）。

### データの一覧

| データ | ファイル | 場所 | 同梱 | 出典 |
|---|---|---|---|---|
| 国会会議録（参議院予算委員会） | `J_senate_pm_speech.csv` | `data/` | する | 国立国会図書館（2025） |
| 中国語版Wikipediaのページ | `wiki_articles_zh_communist.jsonl` | `data/` | する | Wikimedia Foundation（2025） |
| zhwiki のダンプ（20250901） | `zhwiki-*-pages-articles-multistream.xml.bz2`、`*-page.sql.gz`、`*-categorylinks.sql.gz` | `data/wiki/` に置く | しない | Wikimedia Foundation（2025） |
| 韓国大統領の演説 | `K_presidential_speech_analysis.csv` | `data/` | する | 行政安全部 大統領記録館（2023） |
| 除いた演説の一覧 | `K_presidential_speech_excluded.csv` | `data/` | する | 同上 |
| 演説の一覧（PDF の URL つき） | `K_presidential_speech_link.csv` | `data/` | する | 同上 |
| 演説の PDF | — | — | しない | 同上 |
| Word Intrusion Test の回答 | `C_word_intrusion_responses.csv` | `data/` | する | 著者 |

### 各データの出典

- **日本語**：国立国会図書館「国会会議録検索システム 検索用API」（<https://kokkai.ndl.go.jp/api.html>）で、参議院の予算委員会（1947〜2024年）のうち、発言者の肩書きに「内閣総理大臣」を含む発言53,146件を取得した。取得日は2025-09-12である。API の肩書きの検索は部分一致のため、秘書官や臨時代理などの発言も入っている。分析では首相本人の発言（50,988件）だけを使う。
- **中国語**：中国語版Wikipediaの20250901版のダンプ（2025-09-19 に <https://dumps.wikimedia.org/zhwiki/latest/> から取得）から、`categorylinks` 表の並べ替えキーに「共产」を含むページ1,482件を抜き出した。並べ替えキーはふつう記事名と同じで、1,479件は記事名に「共产」を含む。記事には簡体字と繁体字が混じっているので、分析では OpenCC（`t2s`）で簡体字にそろえる（data/README.md §2）。
- **韓国語**：公共データポータル（data.go.kr）の「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」（<https://www.data.go.kr/data/15084167/fileData.do>。2024-11-01 取得）の一覧にある PDF（dams.pa.go.kr）に埋め込まれたテキストから本文を取り出した。民主化以降の大統領7人（盧泰愚〜文在寅）の5,635件のうち、本文を取得できた4,223件を使う。
- **Word Intrusion Test の回答**：著者が Google フォームで集めた回答のうち、分析に用いた7人の回答。列は各問の回答だけで、個人を特定できる情報はない。

## データファイルの一覧

| ファイル | 出典 | 説明 | 同梱 |
|---|---|---|---|
| `data/J_senate_pm_speech.csv` | 国会会議録 API | 53,146件。分析に使う行（50,988件）は `jp/config.R` で選ぶ | する |
| `data/wiki_articles_zh_communist.jsonl` | zhwiki 20250901 | 1,482件。キー `title`、`text` | する |
| `data/K_presidential_speech_analysis.csv` | 大統領記録館 | 4,223件。韓国語の分析の入力 | する |
| `data/K_presidential_speech_excluded.csv` | 大統領記録館 | 除いた1,412件の一覧（ID、大統領、題名、年、原文の URL、理由） | する |
| `data/K_presidential_speech_link.csv` | data.go.kr | 演説の一覧8,565件（CP949）。データを作り直すときの入力（`build/kr_02`） | する |
| `data/C_word_intrusion_responses.csv` | 著者 | 分析に用いた7人の回答 | する |
| `data/SHA256SUMS` | このパッケージ | 上の6つのデータファイルの SHA-256。`cd data && sha256sum -c SHA256SUMS` で確かめられる | する |
| `jp/pm_terms.csv` | 首相官邸「歴代内閣」（<https://www.kantei.go.jp/jp/rekidainaikaku/index.html>） | 歴代首相の在任期間。このパッケージを作るときに作成した。分析する発言の話者と日付の点検に使う | する |
| `cn/table1_glossary_ja.csv` | 著者 | 表1の特徴語彙の邦訳 | する |
| `checks/expected_jp.csv`、`expected_cn.csv`、`expected_kr.csv` | 論文 | 論文に載っている数値（列 `paper`）と、論文の中の場所（列 `paper_location`） | する |

## 計算の環境

### 必要なソフトとバージョン

検証した環境は Ubuntu 24.04.3 LTS（x86_64）である。ほかの OS（macOS、Windows など）は未確認。Docker は使わない。

- **Python 3.12.3**：uv で管理する（`pyproject.toml`、`uv.lock`、`.python-version`）。uv は 0.10.3 で確かめた。
  - 分析：gensim 4.3.3、numpy 1.26.4、scipy 1.13.1、scikit-learn 1.7.2、pandas 2.3.2、konlpy 0.6.0、JPype1 1.6.0、jieba 0.42.1、opencc-python-reimplemented 0.1.7、matplotlib 3.10.8、tqdm 4.67.1
  - データの作り直し（`--group build`）：requests 2.32.5、beautifulsoup4 4.13.5、PyPDF2 3.0.1、pdf2image 1.17.0、pytesseract 0.3.13、Pillow 11.3.0、mwparserfromhell 0.7.2
- **R 4.3.3**：renv 1.3.1 で管理する（`renv.lock`、`.Rprofile`、`renv/`）。`renv.lock` には73個のパッケージがある。主なもの：quanteda 4.3.1、quanteda.textmodels 0.9.10、quanteda.textstats 0.97.2、LSX 1.5.0、RMeCab 1.11（CRAN にない）、stopwords 2.3（日本語のストップワード `stopwords-iso`）、RSpectra 0.16-2、proxyC 0.5.2、readr 2.1.5、dplyr 1.1.4、stringr 1.5.2、ggplot2 4.0.0、ragg 1.5.0
- **システムのソフト**（uv と renv では固定できないもの）

| ソフト | 使うところ | Ubuntu 24.04 のパッケージ | 確かめた版 |
|---|---|---|---|
| MeCab 0.996 | 日本語の分かち書き（RMeCab） | `mecab`、`libmecab-dev` | 0.996-14ubuntu4 |
| IPA 辞書（UTF-8） | 同上 | `mecab-ipadic-utf8` | 2.7.0-20070801+main-3 |
| OpenJDK（11 か 21） | KoNLPy（Okt） | `openjdk-21-jre-headless`（または `openjdk-11-jre-headless`） | 分析に使ったのは 11.0.32.1。21.0.12.1 でも分かち書きの結果は同じ（下の注） |
| IPAexゴシック | 図2 | `fonts-ipaexfont-gothic` | 00401-3ubuntu1 |
| Noto Sans CJK JP | 図3(b) | `fonts-noto-cjk` | 1:20230817+repack1-3 |
| GNU time | `run_all.sh` が所要時間と最大メモリを記録する | `time` | 1.9-0.2build1 |
| Tesseract と韓国語の学習データ | 韓国語のデータを PDF から作り直すときに、文字が画像として収められた PDF も OCR で読む場合だけ | `tesseract-ocr`、`tesseract-ocr-kor` | 未確認（apt の版は 5.3.4-1build5、1:4.1.0-2） |
| Poppler | 同上（pdf2image） | `poppler-utils` | 24.02.0-1ubuntu9.10 |

注（Java）：KoNLPy は JPype を通して JVM を使う。JPype は、環境変数 `JAVA_HOME` があればその JVM を使い、なければ `java` コマンドの JVM を使う。分析で実際に使われたのは OpenJDK 11.0.32.1（`JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64`）である。韓国語のスクリプトは、実際に使った JVM を `output/kr/environment.json` の `java` に記録する。OpenJDK 21 でも、Okt による分かち書きの結果は完全に一致した（5,635件と4,223件の両方で確かめた）。どちらを入れてもよい。使われる JVM は `.venv/bin/python -c "import jpype; print(jpype.getDefaultJVMPath())"` で確かめられる。

### 乱数の扱い

- 乱数の種は42である。R は `jp/config.R` の `RANDOM_SEED`、Python は `cn/lda_topics.py`、`cn/coherence.py`、`kr/run_kr.py` の `RANDOM_SEED` で指定する。
- すべての実行の前に `source env.sh` をする。`PYTHONHASHSEED=0` とし、`OMP_NUM_THREADS`、`OPENBLAS_NUM_THREADS`、`MKL_NUM_THREADS`、`NUMEXPR_NUM_THREADS` を1にする。`run_all.sh` は自動で読み込む。
- Word2Vec は `workers=1` で学習する。韓国語のスクリプトは同じ環境で Word2Vec を二度学習し、語彙の順と全単語のベクトルが完全に一致するかを確かめる（`output/kr/determinism_check.json`）。
- 別の計算機（CPU、BLAS、Python の配布元の違いなど）で同じ数値になるかは未確認。

### 所要時間、メモリ、ディスク

検証に使った計算機：Intel Core i7-12700（12コア20スレッド）、メモリ 62 GiB、Ubuntu 24.04.3 LTS。計算は1スレッドで行う。ただし、中国語の Coherence（c_v）の計算では、gensim の既定により、（コア数−1）個のプロセスで並列に確率を推定する。

| 部分 | 所要時間（目安） | 最大メモリ（目安） | 空のフォルダでの再実行（2026-10-20） |
|---|---|---|---|
| 日本語（`jp`） | 約6分 | 1.7 GB | 4分53秒、1.8 GB |
| 中国語（`cn`） | 約4分 | 0.3 GB（Coherence のプロセスを合わせても 0.5 GB 未満） | 3分19秒、0.3 GB |
| 韓国語（`kr`） | 約9〜11分 | 1.2 GB | 9分4秒、1.2 GB |
| 照合（`checks`） | 数秒 | — | 0.1秒 |
| 全体 | 約20分 | — | 17分17秒（このほかに、空のフォルダでの `uv sync --frozen` が19秒、`renv::restore()` が2分19秒） |

- 記録は `output/logs/<部分>.time`（GNU time）、`output/jp/logs/timing.csv`、`output/cn/runtime.csv` にある。
- ディスク：データ（`data/`）約100 MB、Python の環境（`.venv/`）約500 MB、R のパッケージ（renv のキャッシュ）約440 MB、出力（`output/`）約160 MB。
- データを作り直すときは、さらに zhwiki のダンプ（約3.8 GB）と演説の PDF の置き場所が要る。

## 環境構築

以下はパッケージのフォルダ（この README のあるフォルダ）で行う。

### 1. システムのパッケージ（Ubuntu 24.04）

```bash
sudo apt update
sudo apt install -y \
    r-base r-base-dev \
    mecab libmecab-dev mecab-ipadic-utf8 \
    openjdk-21-jre-headless \
    fonts-ipaexfont-gothic fonts-noto-cjk \
    libxml2-dev libfontconfig1-dev libfreetype-dev libharfbuzz-dev libfribidi-dev \
    libpng-dev libtiff-dev libjpeg-dev libwebp-dev \
    curl time
```

- Ubuntu 24.04 の標準のリポジトリの `r-base` は R 4.3.3 である（CRAN の apt リポジトリを足していると、別の版が入る）。
- `libxml2-dev` から `libwebp-dev` までは、`renv.lock` の R のパッケージのうち xml2、systemfonts、textshaping、ragg をソースからビルドするときに要る（各パッケージの SystemRequirements による）。
- OpenJDK は11でもよい（`openjdk-11-jre-headless`。「必要なソフトとバージョン」の注）。
- 韓国語のデータを PDF から作り直すときに、文字が画像として収められた PDF も OCR で読む場合だけ、次も入れる。同梱のデータと同じものを作り直すときは入れない（data/README.md §3）。

```bash
sudo apt install -y tesseract-ocr tesseract-ocr-kor poppler-utils
```

確かめ方：

```bash
mecab -D | grep charset                                  # charset: UTF-8
fc-list : family | grep -E "IPAexGothic|Noto Sans CJK JP" # 二つのフォントが出る
java -version                                            # 21（または11）
```

### 2. Python（uv）

```bash
curl -LsSf https://astral.sh/uv/0.10.3/install.sh | sh   # uv 0.10.3 を入れる
uv sync --frozen                    # 分析に使うもの
uv sync --frozen --group build      # データの作り直しにも使うとき
```

- `.python-version` で Python 3.12.3 を指定している。手元に 3.12.3 がないと、uv が Python を取得して使う。このパッケージを確かめたときは、Ubuntu 24.04 の Python 3.12.3（`/usr/bin/python3`）を使った。uv が取得した Python で同じ数値になるかは未確認。
- 確かめ方：`.venv/bin/python -c "from konlpy.tag import Okt; print(Okt().nouns('대통령의 연설문'))"`

### 3. R（renv）と RMeCab

```bash
Rscript -e 'renv::restore()'
```

- `.Rprofile` が `renv/activate.R` を読み込み、renv 1.3.1 を用意する。
- RMeCab は CRAN にない。`renv.lock` は、RMeCab 1.11 を <https://rmecab.jp/R/src/contrib/RMeCab_1.11.tar.gz> から入れるように記録しているので、`renv::restore()` で入る（先に MeCab と `libmecab-dev` を入れておく）。
- 手で入れるときは、作者の README（<https://github.com/IshidaMotohiro/RMeCab>）にある方法（`install.packages("RMeCab", repos = "https://rmecab.jp/R", type = "source")`）ではなく、1.11のソースを直接指定する。このリポジトリには新しい版（1.14以降。R 4.4以上が要る）もあるためである。

```bash
Rscript -e 'install.packages("https://rmecab.jp/R/src/contrib/RMeCab_1.11.tar.gz", repos = NULL, type = "source")'
```

- `RMeCab_1.11.tar.gz` の SHA-256 は `14adf6f284f08cc76eab3724995af20c3b9e203c36ee8c55885f6b8cf1c83d73` である（2026-10-19 に取得）。
- 確かめ方（RMeCab の README の例）：`Rscript -e 'library(RMeCab); print(unlist(RMeCabC("すもももももももものうち")))'`

## プログラムの説明

- `run_all.sh`：日本語 → 中国語 → 韓国語 → 照合の順に実行する。`./run_all.sh kr` のように、一部だけ実行することもできる（`jp`、`cn`、`kr`、`checks`）。
- `env.sh`：乱数とスレッド数の設定。
- `jp/`（日本語、R）：`run_jp.R` が次の四つを順に、それぞれ別の R のプロセスで実行する。実行のたびに、前回の途中のファイル（文書特徴行列、LSX の SVD のキャッシュ）を消してから計算する。環境の記録は `output/jp/logs/environment.txt`、各段の時間とメモリは `output/jp/logs/timing.csv`。
  - `01_preprocess.R`：文への分割、MeCab による分かち書き、文単位の文書特徴行列。分析する発言の話者がすべて首相で、日付がその在任期間に入ることを `jp/pm_terms.csv` で確かめる（`output/jp/pm_terms_check.csv`）。
  - `02_lss_validation.R`：LSS、上位極性語、種語の Leave-One-Out、種語のサブサンプリング、Split-Half（付録1）
  - `03_figure2.R`：図2（`output/jp/figure2_lss.png` と `.pdf`）
  - `04_key_values.R`：論文の数値を `output/jp/key_values.csv` に書き出す
  - `config.R`：設定。首相本人の発言を選ぶ条件は、ここの1か所にある。
  - `pm_terms.csv`：歴代首相の在任期間（首相官邸「歴代内閣」による）。
- `cn/`（中国語、Python）：`run_cn.py` が次の五つを順に実行し、各段の時間とメモリを `output/cn/runtime.csv` に記録する。
  - `lda_topics.py`：LDA（8トピック）、表1（`output/cn/`）
  - `coherence.py`：トピック数4〜15の Coherence（c_v）。前処理は表1と同じ
  - `word_intrusion.py`：Word Intrusion Test の Model Precision（付録2）
  - `wit_key_consistency.py`：正解キーと表1のトピックの語の整合性
  - `key_values.py`：論文の数値を `output/cn/key_values.csv` に書き出す
- `kr/`（韓国語、Python）：`run_kr.py`。Word2Vec、時代語の除外、SVM、交差検証、訓練語彙の再標本化（1,000回）、頻度比とエントロピーの閾値の感度分析、類似語の確認、図3(b)（`output/kr/president_scores_bootstrap_plot.png`）、論文の数値の書き出し（`output/kr/key_values.csv`）。
- `checks/`：`expected_jp.csv`、`expected_cn.csv`、`expected_kr.csv`（論文の数値と、論文の中の場所の一覧）と `compare.py`（照合）。
- `build/`（任意）：元の資料からデータを作り直すスクリプトと、データを点検するスクリプト（「データを作り直す」）。
- `output/`：実行すると作られる。パッケージには入れない。

コードのライセンスは MIT である（`LICENSE`）。

## 実行手順

1. 「環境構築」の1〜3を行う。
2. 次を実行する。

```bash
source env.sh
./run_all.sh          # 実行権限がないときは bash run_all.sh
```

3. 照合の結果は `output/checks/comparison.csv` にある。列 `match` が `TRUE` なら、論文の値と一致している（`NA` は、論文に値のない参考値）。

- 一部だけ実行するときは `./run_all.sh jp` のようにする。各部分を直接実行するときは、先に `source env.sh` をしてから、次のように実行する。照合の前に、照合する言語の分析を済ませておく。

| 部分 | コマンド |
|---|---|
| 日本語 | `Rscript jp/run_jp.R` |
| 中国語 | `.venv/bin/python cn/run_cn.py` |
| 韓国語 | `.venv/bin/python kr/run_kr.py` |
| 照合 | `.venv/bin/python checks/compare.py` |

- 結果は `output/jp/`、`output/cn/`、`output/kr/`、`output/checks/` に書き出され、前回の結果は上書きされる。

### データを作り直す（任意）

日本語と韓国語はネット接続が、中国語はダンプのファイルが要り、どれも時間がかかる。取得元の更新で、同梱のデータと同じにならないことがある。先に `uv sync --frozen --group build` と `source env.sh` を行う。詳しくは data/README.md の各節。

| データ | 手順 | 出力 | 所要時間の目安 |
|---|---|---|---|
| 日本語 | `.venv/bin/python build/jp_01_fetch_kokkai.py` | `output/jp/build/J_senate_pm_speech.csv` | 30〜40分（約530回のリクエストを3秒おきに送る。未計測） |
| 中国語 | ダンプを `data/wiki/` に置き、`.venv/bin/python build/cn_05_01_data_generation_C.py` | `output/cn/build/wiki_articles_zh_communist.jsonl` | 数十分（未計測） |
| 中国語（点検） | ダンプを `data/wiki/` に置き、`.venv/bin/python build/cn_audit_dump_selection.py` | `output/cn/build_audit/` | 2〜3分（最大メモリ約0.8 GB） |
| 韓国語 | `build/kr_02_data_generation.py` → `kr_03_preprocessing.py` → `kr_04_label.py` → `kr_05_make_analysis_data.py`（入力は同梱の `data/K_presidential_speech_link.csv`） | `build/output/kr/` | 数時間（約8,500件の PDF。未計測） |
| 韓国語（点検） | `.venv/bin/python build/kr_06_check_pdf_text_layer.py --pdf-dir <パッケージの外のフォルダ>` | `output/kr/pdf_check/pdf_text_layer_check.csv` | 未計測（標本の8件の PDF を取得する） |

作り直したデータは、自動では同梱のデータを置き換えない。分析に使うときは、出力を `data/` の同じ名前のファイルに手で置き換えてから、分析を実行する。置き換えると、結果は論文の数値と変わりうる。

## 図表とプログラムの対応

再現できるもの：

- [x] 本文の数値すべて
- [x] 図表すべて（図1と図3(a)は概念図なので除く。図3(a)に載る件数と Accuracy、F1 は `kr/run_kr.py` の出力による）

空のフォルダに複製したパッケージで、`uv sync --frozen`、`renv::restore()`（どちらも空のキャッシュから）、`./run_all.sh` を実行し、論文に載る135個の数値がすべて一致することを確かめた（2026-10-20）。出力の数値と図は、作業用の環境での出力とバイト単位で同じだった。

| 論文の図表・数値 | プログラム | 出力（`output/` の下） | 備考 |
|---|---|---|---|
| 図1 | なし | — | 概念図。パッケージでは作らない |
| 第Ⅱ章1節の件数（発言、文、首相の数） | `jp/01_preprocess.R` | `jp/corpus_counts.csv`、`jp/sentences_by_speaker.csv` | |
| 図2 | `jp/03_figure2.R` | `jp/figure2_lss.png`、`jp/figure2_lss.pdf`、`jp/figure2_values.csv`、`jp/lss_figure2_speech_level_intervals.csv` | 区間は発言間変動に基づく95%区間 |
| 付録1(i) 上位極性語 | `jp/02_lss_validation.R` | `jp/lss_top_polarity_words.csv` | |
| 付録1(ii) 種語の Leave-One-Out | `jp/02_lss_validation.R` | `jp/lss_seed_loo.csv`、`jp/lss_seed_loo_speaker_scores.csv` | |
| 付録1(iii) 種語のサブサンプリング | `jp/02_lss_validation.R` | `jp/lss_seed_subsampling.csv`、`jp/lss_seed_subsampling_runs.csv` | |
| 付録1(iv) Split-Half | `jp/02_lss_validation.R` | `jp/lss_split_half.csv` | |
| 表1 | `cn/lda_topics.py` | `cn/lda_k8_topic_words.csv`、`cn/lda_k8_topics.txt` | 邦訳は `cn/table1_glossary_ja.csv` |
| 第Ⅱ章2節の Coherence（0.53〜0.58） | `cn/coherence.py` | `cn/coherence_cv.csv`、`cn/coherence_summary.json` | 前処理は表1と同じ。トピック数8のモデルは表1のモデルと同じ |
| 付録2の Word Intrusion Test | `cn/word_intrusion.py` | `cn/word_intrusion_precision.csv`、`cn/word_intrusion_summary.json` | 正解キーの点検は `cn/wit_key_consistency.csv`、`cn/wit_key_consistency.txt` |
| 図3(a) | なし | — | 分析手順の概念図。パッケージでは作らない |
| 図3(b) | `kr/run_kr.py` | `kr/president_scores_bootstrap_plot.png`、`kr/bootstrap_summary.csv` | |
| 第Ⅱ章3節の語彙数、類似語 | `kr/run_kr.py` | `kr/word_similarity_checks.csv`、`kr/key_values.csv` | |
| 時代語（631語） | `kr/run_kr.py` | `kr/time_word_statistics.csv` | |
| 交差検証（Accuracy、weighted F1） | `kr/run_kr.py` | `kr/cv_summary.json`、`kr/cv_fold_metrics.csv` | |
| 付録3の頻度比閾値（2〜5倍） | `kr/run_kr.py` | `kr/frequency_threshold_results.csv`、`kr/frequency_threshold_spearman.csv`、`kr/labeled_words_ratio_*.csv` | |
| 付録3のエントロピー閾値（0.3／0.5／0.7） | `kr/run_kr.py` | `kr/entropy_threshold_results.csv`、`kr/entropy_threshold_spearman.csv` | |
| 大統領×年の演説数（除く前と除いた後） | `kr/run_kr.py` | `kr/speech_counts_by_president_year.csv`、`kr/speech_counts_by_president_year.md` | 「既知の制約」の表 |
| 論文の数値との照合 | `checks/compare.py` | `checks/comparison.csv` | |

## 既知の制約

1. **韓国語の欠けた演説の偏り**　本文を取得できなかった演説を除いても、欠けた演説が特定の大統領と年に集中している問題は残る。除いた演説は、金大中（822件 → 171件。残った171件のうち151件が2002年で、1998年と1999年は0件）、李明博（819件 → 214件。うち197件が2008年）、盧泰愚の1992年（109件 → 9件）に集中する。除いた演説の大部分（1,392件）は、文字が画像として収められた PDF で、PDF に埋め込まれたテキストがない。OCR を使って PDF から作り直せば、本文を取れる演説が増え、結果も変わる。大統領記録館のウェブサイトの各演説のページには本文が HTML で載っているので、将来は OCR を使わずに本文を補える可能性がある（data/README.md §3）。

   大統領×年の演説数（除いた後 / 除く前。空欄はその年の演説がないことを示す。`output/kr/speech_counts_by_president_year.md` と同じ）

   | 年 | 盧泰愚 | 金泳三 | 金大中 | 盧武鉉 | 李明博 | 朴槿恵 | 文在寅 |
   |---:|---:|---:|---:|---:|---:|---:|---:|
   | 1988 | 75 / 75 | | | | | | |
   | 1989 | 118 / 118 | | | | | | |
   | 1990 | 130 / 130 | | | | | | |
   | 1991 | 169 / 169 | | | | | | |
   | 1992 | 9 / 109 | | | | | | |
   | 1993 | | 130 / 130 | | | | | |
   | 1994 | | 129 / 129 | | | | | |
   | 1995 | | 152 / 152 | | | | | |
   | 1996 | | 174 / 174 | | | | | |
   | 1997 | | 136 / 136 | | | | | |
   | 1998 | | 7 / 7 | 0 / 175 | | | | |
   | 1999 | | | 0 / 151 | | | | |
   | 2000 | | | 1 / 172 | | | | |
   | 2001 | | | 8 / 160 | | | | |
   | 2002 | | | 151 / 153 | | | | |
   | 2003 | | | 11 / 11 | 154 / 158 | | | |
   | 2004 | | | | 160 / 162 | | | |
   | 2005 | | | | 164 / 170 | | | |
   | 2006 | | | | 136 / 140 | | | |
   | 2007 | | | | 145 / 147 | | | |
   | 2008 | | | | 3 / 3 | 197 / 201 | | |
   | 2009 | | | | | 12 / 216 | | |
   | 2010 | | | | | 3 / 139 | | |
   | 2011 | | | | | 0 / 138 | | |
   | 2012 | | | | | 2 / 119 | | |
   | 2013 | | | | | 0 / 6 | 106 / 106 | |
   | 2014 | | | | | | 134 / 134 | |
   | 2015 | | | | | | 152 / 152 | |
   | 2016 | | | | | | 101 / 101 | |
   | 2017 | | | | | | | 171 / 174 |
   | 2018 | | | | | | | 302 / 304 |
   | 2019 | | | | | | | 313 / 313 |
   | 2020 | | | | | | | 267 / 290 |
   | 2021 | | | | | | | 239 / 249 |
   | 2022 | | | | | | | 62 / 62 |
   | 計 | 501 / 601 | 728 / 728 | 171 / 822 | 762 / 780 | 214 / 819 | 493 / 493 | 1,354 / 1,392 |

2. **日本語の古い会議録**　1955年より前の会議録は、旧字体や促音の大書き（「よつて」など）で記録されており、MeCab がこの時期に特有の語を生む。これらの語が、種語「自立」を通じて吉田茂と芦田均の得点を押し上げている（「自立」を除くと、二人の得点は0付近に下がる）。また、Split-Half の値は文の二分の仕方で大きく変わる（21通りの二分で0.479〜0.876。この計算はパッケージに入れていない）。
3. **中国語のコーパス**
   - 抽出は `categorylinks` 表の並べ替えキーに「共产」を含むかで行った。並べ替えキーはふつう記事名と同じだが、1,482件のうち3件は記事名に「共产」を含まない。
   - 1,482件のうち189件は転送ページで、本文は「重定向 転送先」のような1行である。
   - 記事名に空白を含むページは、抽出の処理で落ちている（記事名に「共产」を含む転送でない記事1,500件のうち210件）。
   - 記事名が繁体字（「共產」）の記事は、110件のうち2件しか入っていない。
   - 論文は「トピック数4から15において」と書いているが、Coherence を計算したのは4、6、8、10、12、15の6通りである。
4. **Word Intrusion Test**　正解キーは、著者がフォームの設問と照合して確かめた（2026-10-20）。ただし、回答に出てくる語と表1の語を突き合わせると、少なくとも Q4 と Q6 の6語は、付録2の記述のようにトピックの上位5語から作られたのではなく、上位18語の中から選ばれたとみられる。
5. **データの作り直し**　ネット接続と時間が要り、取得元の更新で結果が変わりうる。zhwiki の20250901版はもう dumps.wikimedia.org にない（XML の写しは Internet Archive にある。SQL の2ファイルの入手先は未確認）。韓国語の演説の PDF が取得した時点から変わっていないかは確かめていない。
6. **日本語のデータ**　`J_senate_pm_speech.csv` は、API の部分一致のため、首相本人でない発言（2,158件）を含む。分析では使わない。
7. **計算の環境**　検証したのは Ubuntu 24.04（x86_64）だけである。ほかの OS や計算機で同じ数値になるかは未確認。
8. **図1と図3(a)**　概念図なので、パッケージでは作らない。

## ライセンス

- **コード**：MIT ライセンス（`LICENSE`）。著作者は The authors、2026年。`run_all.sh`、`env.sh`、`build/`、`jp/`、`cn/`、`kr/`、`checks/` のファイルに適用する。
- **データ**：元の利用条件に従う。詳しくは data/README.md。

| ファイル | 利用条件 |
|---|---|
| `data/wiki_articles_zh_communist.jsonl` | CC BY-SA 4.0（<https://creativecommons.org/licenses/by-sa/4.0/>）。中国語版Wikipediaのページの本文から、ウィキ記法を取り除いたもの。帰属表示などは data/README.md §2 |
| `data/J_senate_pm_speech.csv` | 国立国会図書館の利用条件と著作権法第40条第1項による。著者の判断で同梱した（data/README.md §1） |
| `data/K_presidential_speech_analysis.csv` | 大統領記録館の著作権政策と韓国著作権法第24条、第24条の2による。著者の判断で同梱した（data/README.md §3） |
| `data/K_presidential_speech_excluded.csv`、`data/K_presidential_speech_link.csv` | 一覧（data.go.kr）は利用許諾範囲の制限なし（data/README.md §4、§5） |
| `data/C_word_intrusion_responses.csv` | CC BY 4.0（<https://creativecommons.org/licenses/by/4.0/>）。著者が集めたデータで、回答者から公開の同意を得ている（data/README.md §6） |

## 引用

論文：

> 御器谷裕樹、于海春、林載桓、伊藤亜聖「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」『アジア研究』（掲載予定）。

刊行年、巻、号、ページ、DOI は、刊行されてから書く（TODO（著者））。

このパッケージ：御器谷裕樹、于海春、林載桓、伊藤亜聖「『日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践』のリプリケーションパッケージ」、GitHub、<https://github.com/Mikiya-Yuki/TextAnalysis_Tutorial_JCK_replication>。版（タグ）は、公開するときに書く（TODO（著者））。

## 参考文献

### データ

- 国立国会図書館「国会会議録検索システム 検索用API」<https://kokkai.ndl.go.jp/api.html>（2025年9月12日取得）。
- Wikimedia Foundation「zhwiki dump 20250901」（pages-articles-multistream.xml.bz2、page.sql.gz、categorylinks.sql.gz）<https://dumps.wikimedia.org/zhwiki/latest/>（2025年9月19日取得。写し：<https://archive.org/details/wikipedia-20250901-zh-pages-articles>）。
- 행정안전부 대통령기록관「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」공공데이터포털、<https://www.data.go.kr/data/15084167/fileData.do>（2024年11月1日取得）。
- 행정안전부 대통령기록관「대통령연설기록」<https://www.pa.go.kr/research/contents/speech/index.jsp>（PDF を取得した日の記録はない）。
- 首相官邸「歴代内閣」<https://www.kantei.go.jp/jp/rekidainaikaku/index.html>（`jp/pm_terms.csv` の出典）。

### 手法（論文の参考文献から）

- Blei, David M., Ng, Andrew Y. and Jordan, Michael I. (2003), "Latent Dirichlet Allocation," *Journal of Machine Learning Research*, 3, pp. 993–1022.
- Chang, Jonathan, Boyd-Graber, Jordan, Gerrish, Sean, Wang, Chong and Blei, David M. (2009), "Reading tea leaves: How humans interpret topic models," in *Advances in Neural Information Processing Systems 22*, pp. 288-296.
- Kudo, Taku, Yamamoto, Kaoru and Matsumoto, Yuji (2004), "Applying Conditional Random Fields to Japanese Morphological Analysis," in *Proceedings of the 2004 Conference on Empirical Methods in Natural Language Processing*, pp. 230–237.
- Mikolov, Tomas, Ilya Sutskever, Kai Chen, Greg S. Corrado and Jeff Dean (2013), "Distributed representations of words and phrases and their compositionality," *Advances in Neural Information Processing Systems 26*.
- Park, Eunjeong L. and Cho, Sungzoon (2014), "KoNLPy: Korean natural language processing in Python," in *Proceedings of the 26th Annual Conference on Human & Cognitive Language Technology*, pp. 133-136.
- Watanabe, Kohei (2021), "Latent Semantic Scaling: A Semisupervised Text Analysis Technique for New Domains and Languages," *Communication Methods and Measures*, 15(2), pp. 81-102.

### README の構成

- Vilhuber, Lars, Marie Connolly, Miklós Koren, Joan Llull and Peter Morrow (2022), "A template README for social science replication packages" (v1.1), Zenodo, <https://doi.org/10.5281/zenodo.7293838>.

## 謝辞

この README の構成は、Social Science Data Editors の template README（<https://social-science-data-editors.github.io/template_README/>。2026-10-19 に参照）に従った。
