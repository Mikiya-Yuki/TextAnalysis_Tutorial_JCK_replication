# Replication package for 「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」

[日本語版](README.md)

## Overview

This package lets third parties re-run, on their own computers, the quantitative analyses in Chapter II and Appendices 1 to 3 of the paper 「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」 ("Quantitative Text Analysis in Japanese, Chinese, and Korean: Applications and Practices in Area Studies") by Yuki Mikiya, Haichun Yu, Jaehwan Lim and Asei Ito, forthcoming in *Ajia Kenkyu* (*Asian Studies*). The manuscript itself is not included.

| Language | Data | Method | Main software | Figures and tables in the paper |
|---|---|---|---|---|
| Japanese | Diet records (speeches of Prime Ministers in the Budget Committee of the House of Councillors) | Latent Semantic Scaling (LSS) | R: quanteda, `textmodel_lss` of LSX (k = 300), RMeCab (word segmentation) | Figure 2, Appendix 1 |
| Chinese | Articles of the Chinese Wikipedia | Latent Dirichlet Allocation (LDA, 8 topics) | Python: gensim, jieba | Table 1, Section II.2 (coherence), Appendix 2 (Word Intrusion Test) |
| Korean | Speeches of Korean presidents | Word2Vec + linear SVM | Python: Okt of KoNLPy, Word2Vec of gensim, scikit-learn | Figure 3(b), Appendix 3 |

After setting up the environment, a single run of `./run_all.sh` performs the Japanese, Chinese and Korean analyses in this order and finally compares the results with the numbers in the paper. Results are written to `output/`. On the computer on which the package was tested, this takes about 20 minutes in total ("Memory, runtime and storage requirements"). Rebuilding the data from the original sources (`build/`) is optional and needs an internet connection and time.

## Data availability and provenance

The content, number of records, columns, retrieval dates, terms of use and SHA-256 of each data file are given in [data/README.en.md](data/README.en.md). The terms of use were checked on 2026-10-19.

### Statement about rights

- [x] The authors have legitimate access to, and permission to use, the data used in this paper.
- [x] The authors have checked that they may redistribute the data in this package and have documented the basis in data/README.en.md.

### License for data

The data remain subject to the terms of their sources (section "License"). `data/wiki_articles_zh_communist.jsonl`, derived from the Chinese Wikipedia, is distributed under CC BY-SA 4.0, and the responses to the Word Intrusion Test (`data/C_word_intrusion_responses.csv`) under CC BY 4.0.

### Summary of availability

- The data included in the package are published with it. The Japanese (`J_senate_pm_speech.csv`) and Korean (`K_presidential_speech_analysis.csv`) texts are included by the authors' decision, on the basis of the provisions that allow the use of political speeches (Article 40(1) of the Japanese Copyright Act; Articles 24 and 24-2 of the Korean Copyright Act) (data/README.en.md §1, §3).
- The raw data that are not included (the zhwiki dump and the PDFs of the Korean speeches) are publicly available. However, we found no public source for the 20250901 versions of `page.sql.gz` and `categorylinks.sql.gz` of zhwiki (not confirmed; data/README.en.md §2).
- No registration or fee is needed to obtain the original data (the Diet record API needs no registration; file data on data.go.kr can be downloaded free of charge without logging in; the Wikimedia dumps are public).

### List of data

| Data | Files | Location | Provided | Source |
|---|---|---|---|---|
| Diet records (Budget Committee, House of Councillors) | `J_senate_pm_speech.csv` | `data/` | Yes | National Diet Library (2025) |
| Pages of the Chinese Wikipedia | `wiki_articles_zh_communist.jsonl` | `data/` | Yes | Wikimedia Foundation (2025) |
| zhwiki dump (20250901) | `zhwiki-*-pages-articles-multistream.xml.bz2`, `*-page.sql.gz`, `*-categorylinks.sql.gz` | put in `data/wiki/` | No | Wikimedia Foundation (2025) |
| Speeches of Korean presidents | `K_presidential_speech_analysis.csv` | `data/` | Yes | Presidential Archives, Ministry of the Interior and Safety (2023) |
| List of the removed speeches | `K_presidential_speech_excluded.csv` | `data/` | Yes | Same |
| List of speeches (with PDF URLs) | `K_presidential_speech_link.csv` | `data/` | Yes | Same |
| PDFs of the speeches | — | — | No | Same |
| Responses to the Word Intrusion Test | `C_word_intrusion_responses.csv` | `data/` | Yes | The authors |

### Details on each data source

- **Japanese**: through the search API of the National Diet Library's Diet Record Search System (<https://kokkai.ndl.go.jp/api.html>), we obtained the 53,146 speeches in the Budget Committee of the House of Councillors (1947 to 2024) whose speaker title contains 「内閣総理大臣」 (Prime Minister). The data were retrieved on 2025-09-12. Because the API matches the title partially, the file also contains speeches by secretaries, acting Prime Ministers and others. The analysis uses only the speeches made by the Prime Minister in person (50,988).
- **Chinese**: from the 20250901 dump of the Chinese Wikipedia (downloaded on 2025-09-19 from <https://dumps.wikimedia.org/zhwiki/latest/>), we extracted the 1,482 pages whose sort key in the `categorylinks` table contains 「共产」. The sort key is usually the same as the page title, and 1,479 titles contain 「共产」. The articles mix simplified and traditional characters; the analysis converts them to simplified characters with OpenCC (`t2s`) (data/README.en.md §2).
- **Korean**: the texts were taken from the text embedded in the PDFs (dams.pa.go.kr) listed in the Public Data Portal (data.go.kr) dataset 「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」 (<https://www.data.go.kr/data/15084167/fileData.do>; downloaded 2024-11-01). Of the 5,635 speeches of the seven presidents after democratization (Roh Tae-woo to Moon Jae-in), the 4,223 whose text was obtained are used.
- **Responses to the Word Intrusion Test**: the responses of the seven respondents used in the analysis, from the responses the authors collected with Google Forms. The columns contain only the answer to each question; there is no information that identifies a respondent.

## Dataset list

| File | Source | Description | Provided |
|---|---|---|---|
| `data/J_senate_pm_speech.csv` | Diet record API | 53,146 speeches. The rows used in the analysis (50,988) are selected in `jp/config.R` | Yes |
| `data/wiki_articles_zh_communist.jsonl` | zhwiki 20250901 | 1,482 pages. Keys `title`, `text` | Yes |
| `data/K_presidential_speech_analysis.csv` | Presidential Archives | 4,223 speeches. Input of the Korean analysis | Yes |
| `data/K_presidential_speech_excluded.csv` | Presidential Archives | List of the 1,412 removed speeches (ID, president, title, year, URL of the original, reason) | Yes |
| `data/K_presidential_speech_link.csv` | data.go.kr | List of 8,565 speeches (CP949). Input for rebuilding the data (`build/kr_02`) | Yes |
| `data/C_word_intrusion_responses.csv` | The authors | Responses of the seven respondents used in the analysis | Yes |
| `data/SHA256SUMS` | This package | SHA-256 of the six data files above; check them with `cd data && sha256sum -c SHA256SUMS` | Yes |
| `jp/pm_terms.csv` | Prime Minister's Office of Japan, 「歴代内閣」 (list of cabinets; <https://www.kantei.go.jp/jp/rekidainaikaku/index.html>) | Terms of office of the Prime Ministers, made when this package was built. Used to check the speakers and dates of the speeches analysed | Yes |
| `cn/table1_glossary_ja.csv` | The authors | Japanese translations of the words in Table 1 | Yes |
| `checks/expected_jp.csv`, `expected_cn.csv`, `expected_kr.csv` | The paper | Numbers printed in the paper (column `paper`) and where they are printed (column `paper_location`) | Yes |

## Computational requirements

### Software requirements

The package was tested on Ubuntu 24.04.3 LTS (x86_64). Other operating systems (macOS, Windows, etc.) have not been tested. Docker is not used.

- **Python 3.12.3**, managed with uv (`pyproject.toml`, `uv.lock`, `.python-version`). Tested with uv 0.10.3.
  - Analysis: gensim 4.3.3, numpy 1.26.4, scipy 1.13.1, scikit-learn 1.7.2, pandas 2.3.2, konlpy 0.6.0, JPype1 1.6.0, jieba 0.42.1, opencc-python-reimplemented 0.1.7, matplotlib 3.10.8, tqdm 4.67.1
  - Rebuilding the data (`--group build`): requests 2.32.5, beautifulsoup4 4.13.5, PyPDF2 3.0.1, pdf2image 1.17.0, pytesseract 0.3.13, Pillow 11.3.0, mwparserfromhell 0.7.2
- **R 4.3.3**, managed with renv 1.3.1 (`renv.lock`, `.Rprofile`, `renv/`). `renv.lock` lists 73 packages. Main ones: quanteda 4.3.1, quanteda.textmodels 0.9.10, quanteda.textstats 0.97.2, LSX 1.5.0, RMeCab 1.11 (not on CRAN), stopwords 2.3 (Japanese stop words, `stopwords-iso`), RSpectra 0.16-2, proxyC 0.5.2, readr 2.1.5, dplyr 1.1.4, stringr 1.5.2, ggplot2 4.0.0, ragg 1.5.0
- **System software** (cannot be pinned by uv or renv)

| Software | Used for | Ubuntu 24.04 package | Tested version |
|---|---|---|---|
| MeCab 0.996 | Japanese word segmentation (RMeCab) | `mecab`, `libmecab-dev` | 0.996-14ubuntu4 |
| IPA dictionary (UTF-8) | Same | `mecab-ipadic-utf8` | 2.7.0-20070801+main-3 |
| OpenJDK (11 or 21) | KoNLPy (Okt) | `openjdk-21-jre-headless` (or `openjdk-11-jre-headless`) | The analysis used 11.0.32.1; 21.0.12.1 gives the same segmentation (note below) |
| IPAexGothic | Figure 2 | `fonts-ipaexfont-gothic` | 00401-3ubuntu1 |
| Noto Sans CJK JP | Figure 3(b) | `fonts-noto-cjk` | 1:20230817+repack1-3 |
| GNU time | `run_all.sh` records run time and peak memory | `time` | 1.9-0.2build1 |
| Tesseract and its Korean language data | Only when rebuilding the Korean data from the PDFs and also reading the PDFs that store the text as images with OCR | `tesseract-ocr`, `tesseract-ocr-kor` | Not tested (apt versions 5.3.4-1build5, 1:4.1.0-2) |
| Poppler | Same (pdf2image) | `poppler-utils` | 24.02.0-1ubuntu9.10 |

Note (Java): KoNLPy uses a JVM through JPype. JPype uses the JVM given by the environment variable `JAVA_HOME` if it is set, and otherwise the JVM of the `java` command. The analysis actually used OpenJDK 11.0.32.1 (`JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64`). The Korean script records the JVM it used in `java` of `output/kr/environment.json`. With OpenJDK 21 the word segmentation by Okt was exactly the same (checked for both the 5,635 and the 4,223 speeches). Either version may be installed. The JVM in use can be checked with `.venv/bin/python -c "import jpype; print(jpype.getDefaultJVMPath())"`.

### Controlled randomness

- The random seed is 42. In R it is set by `RANDOM_SEED` in `jp/config.R`; in Python by `RANDOM_SEED` in `cn/lda_topics.py`, `cn/coherence.py` and `kr/run_kr.py`.
- Run `source env.sh` before every run. It sets `PYTHONHASHSEED=0` and sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` to 1. `run_all.sh` sources it automatically.
- Word2Vec is trained with `workers=1`. The Korean script trains Word2Vec twice in the same environment and checks that the vocabulary order and all word vectors are identical (`output/kr/determinism_check.json`).
- Whether the same numbers are obtained on other computers (different CPU, BLAS, or Python build) has not been checked.

### Memory, runtime and storage requirements

Test computer: Intel Core i7-12700 (12 cores, 20 threads), 62 GiB of memory, Ubuntu 24.04.3 LTS. The computations use one thread, except that, by gensim's default, the coherence (c_v) of the Chinese analysis estimates the probabilities in parallel with (number of cores − 1) processes.

| Part | Run time (approx.) | Peak memory (approx.) | Run in an empty folder (2026-10-20) |
|---|---|---|---|
| Japanese (`jp`) | about 6 minutes | 1.7 GB | 4 min 53 s, 1.8 GB |
| Chinese (`cn`) | about 4 minutes | 0.3 GB (below 0.5 GB including the coherence processes) | 3 min 19 s, 0.3 GB |
| Korean (`kr`) | about 9 to 11 minutes | 1.2 GB | 9 min 4 s, 1.2 GB |
| Checks (`checks`) | a few seconds | — | 0.1 s |
| Total | about 20 minutes | — | 17 min 17 s (plus 19 s for `uv sync --frozen` and 2 min 19 s for `renv::restore()` in the empty folder) |

- The records are in `output/logs/<part>.time` (GNU time), `output/jp/logs/timing.csv` and `output/cn/runtime.csv`.
- Storage: data (`data/`) about 100 MB, Python environment (`.venv/`) about 500 MB, R packages (renv cache) about 440 MB, output (`output/`) about 160 MB.
- Rebuilding the data needs additional space for the zhwiki dump (about 3.8 GB) and the PDFs of the speeches.

## Setting up the environment

Run the following in the package folder (the folder containing this README).

### 1. System packages (Ubuntu 24.04)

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

- The `r-base` package in the standard Ubuntu 24.04 repositories is R 4.3.3 (if the CRAN apt repository has been added, a different version is installed).
- `libxml2-dev` to `libwebp-dev` are needed to build from source the R packages xml2, systemfonts, textshaping and ragg in `renv.lock`, according to their SystemRequirements.
- OpenJDK 11 may be used instead (`openjdk-11-jre-headless`; see the note in "Software requirements").
- Install the following only when rebuilding the Korean data from the PDFs and also reading the PDFs that store the text as images with OCR. Do not install them to rebuild the same data as shipped (data/README.en.md §3).

```bash
sudo apt install -y tesseract-ocr tesseract-ocr-kor poppler-utils
```

Checks:

```bash
mecab -D | grep charset                                  # charset: UTF-8
fc-list : family | grep -E "IPAexGothic|Noto Sans CJK JP" # both fonts are listed
java -version                                            # 21 (or 11)
```

### 2. Python (uv)

```bash
curl -LsSf https://astral.sh/uv/0.10.3/install.sh | sh   # uv 0.10.3 (tested version)
uv sync --frozen                    # packages for the analyses
uv sync --frozen --group build      # also the packages for rebuilding the data
```

- `.python-version` specifies Python 3.12.3. If Python 3.12.3 is not available, uv downloads one. The test environment used the Python 3.12.3 of Ubuntu 24.04 (`/usr/bin/python3`). Whether a Python downloaded by uv gives the same numbers has not been checked.
- Check: `.venv/bin/python -c "from konlpy.tag import Okt; print(Okt().nouns('대통령의 연설문'))"`

### 3. R (renv) and RMeCab

```bash
Rscript -e 'renv::restore()'
```

- `.Rprofile` sources `renv/activate.R`, which sets up renv 1.3.1.
- RMeCab is not on CRAN. `renv.lock` records that RMeCab 1.11 is installed from <https://rmecab.jp/R/src/contrib/RMeCab_1.11.tar.gz>, so `renv::restore()` installs it (install MeCab and `libmecab-dev` first).
- To install it by hand, give the source of version 1.11 directly, rather than using the method in its author's README (<https://github.com/IshidaMotohiro/RMeCab>), `install.packages("RMeCab", repos = "https://rmecab.jp/R", type = "source")`, because that repository also has newer versions (1.14 and later, which need R 4.4 or later):

```bash
Rscript -e 'install.packages("https://rmecab.jp/R/src/contrib/RMeCab_1.11.tar.gz", repos = NULL, type = "source")'
```

- The SHA-256 of `RMeCab_1.11.tar.gz` is `14adf6f284f08cc76eab3724995af20c3b9e203c36ee8c55885f6b8cf1c83d73` (downloaded on 2026-10-19).
- Check (the example in the RMeCab README): `Rscript -e 'library(RMeCab); print(unlist(RMeCabC("すもももももももものうち")))'`

## Description of programs/code

- `run_all.sh`: runs Japanese → Chinese → Korean → checks. Parts can be run alone, for example `./run_all.sh kr` (`jp`, `cn`, `kr`, `checks`).
- `env.sh`: settings for random numbers and thread counts.
- `jp/` (Japanese, R): `run_jp.R` runs the following four steps in order, each in its own R process. Every run first deletes the intermediate files of the previous run (the document-feature matrix and the SVD cache of LSX). The environment is recorded in `output/jp/logs/environment.txt`, and the time and memory of each step in `output/jp/logs/timing.csv`.
  - `01_preprocess.R`: splitting into sentences, word segmentation with MeCab, sentence-level document-feature matrix. It checks with `jp/pm_terms.csv` that every speaker analysed is a Prime Minister and that every speech falls within his term of office (`output/jp/pm_terms_check.csv`).
  - `02_lss_validation.R`: LSS, top polarity words, leave-one-out of seed words, subsampling of seed words, split-half (Appendix 1)
  - `03_figure2.R`: Figure 2 (`output/jp/figure2_lss.png` and `.pdf`)
  - `04_key_values.R`: writes the numbers in the paper to `output/jp/key_values.csv`
  - `config.R`: settings. The condition that selects the speeches by the Prime Minister is defined here, in one place.
  - `pm_terms.csv`: terms of office of the Prime Ministers (from 「歴代内閣」 of the Prime Minister's Office of Japan).
- `cn/` (Chinese, Python): `run_cn.py` runs the following five steps in order and records the time and memory of each in `output/cn/runtime.csv`.
  - `lda_topics.py`: LDA (8 topics), Table 1 (`output/cn/`)
  - `coherence.py`: coherence (c_v) for 4 to 15 topics, with the same preprocessing as Table 1
  - `word_intrusion.py`: Model Precision of the Word Intrusion Test (Appendix 2)
  - `wit_key_consistency.py`: consistency of the answer key with the topic words of Table 1
  - `key_values.py`: writes the numbers in the paper to `output/cn/key_values.csv`
- `kr/` (Korean, Python): `run_kr.py`. Word2Vec, removal of period-specific words, SVM, cross-validation, resampling of the training vocabulary (1,000 times), sensitivity to the frequency-ratio and entropy thresholds, similar-word checks, Figure 3(b) (`output/kr/president_scores_bootstrap_plot.png`), and the numbers in the paper (`output/kr/key_values.csv`).
- `checks/`: `expected_jp.csv`, `expected_cn.csv`, `expected_kr.csv` (list of the numbers in the paper and where they are printed) and `compare.py` (comparison).
- `build/` (optional): scripts that rebuild the data from the original sources and scripts that check the data ("Rebuilding the data").
- `output/`: created when the code is run. Not part of the package.

The code is licensed under the MIT License (`LICENSE`).

## Instructions to replicators

1. Carry out steps 1 to 3 of "Setting up the environment".
2. Run:

```bash
source env.sh
./run_all.sh          # or: bash run_all.sh (if the file is not executable)
```

3. The comparison with the paper is written to `output/checks/comparison.csv`. `TRUE` in column `match` means that the number agrees with the paper (`NA` marks reference values that the paper does not print).

- To run one part, use for example `./run_all.sh jp`. To run a part directly, first run `source env.sh`, then the command below. Before running the checks, run the analyses of the languages to be checked.

| Part | Command |
|---|---|
| Japanese | `Rscript jp/run_jp.R` |
| Chinese | `.venv/bin/python cn/run_cn.py` |
| Korean | `.venv/bin/python kr/run_kr.py` |
| Checks | `.venv/bin/python checks/compare.py` |

- Results are written to `output/jp/`, `output/cn/`, `output/kr/` and `output/checks/`; earlier results are overwritten.

### Rebuilding the data (optional)

The Japanese and Korean rebuilds need an internet connection, the Chinese rebuild needs the dump files, and all of them take time. Because the sources may have been updated, the result may differ from the shipped data. First run `uv sync --frozen --group build` and `source env.sh`. Details are in each section of data/README.en.md.

| Data | Steps | Output | Run time (approx.) |
|---|---|---|---|
| Japanese | `.venv/bin/python build/jp_01_fetch_kokkai.py` | `output/jp/build/J_senate_pm_speech.csv` | 30 to 40 minutes (about 530 requests sent 3 seconds apart; not timed) |
| Chinese | Put the dump in `data/wiki/` and run `.venv/bin/python build/cn_05_01_data_generation_C.py` | `output/cn/build/wiki_articles_zh_communist.jsonl` | tens of minutes (not timed) |
| Chinese (check) | Put the dump in `data/wiki/` and run `.venv/bin/python build/cn_audit_dump_selection.py` | `output/cn/build_audit/` | 2 to 3 minutes (peak memory about 0.8 GB) |
| Korean | `build/kr_02_data_generation.py` → `kr_03_preprocessing.py` → `kr_04_label.py` → `kr_05_make_analysis_data.py` (input: the shipped `data/K_presidential_speech_link.csv`) | `build/output/kr/` | a few hours (about 8,500 PDFs; not timed) |
| Korean (check) | `.venv/bin/python build/kr_06_check_pdf_text_layer.py --pdf-dir <folder outside the package>` | `output/kr/pdf_check/pdf_text_layer_check.csv` | not timed (downloads the PDFs of a sample of 8 speeches) |

Rebuilt data never replace the shipped data automatically. To use them in the analysis, replace the file of the same name in `data/` by hand and then run the analysis. With replaced data, the results may differ from the numbers in the paper.

## List of tables and programs

The provided code reproduces:

- [x] All numbers given in the text of the paper
- [x] All tables and figures in the paper (except Figures 1 and 3(a), which are conceptual diagrams; the counts, accuracy and F1 shown in Figure 3(a) come from the output of `kr/run_kr.py`)

In a copy of the package in an empty folder, we ran `uv sync --frozen`, `renv::restore()` (both with empty caches) and `./run_all.sh`; all 135 numbers printed in the paper matched (2026-10-20). The numbers and figures were byte-identical to those of the working environment.

| Figure/table/number in the paper | Program | Output (under `output/`) | Note |
|---|---|---|---|
| Figure 1 | None | — | Conceptual diagram; not produced by the package |
| Counts in Section II.1 (speeches, sentences, Prime Ministers) | `jp/01_preprocess.R` | `jp/corpus_counts.csv`, `jp/sentences_by_speaker.csv` | |
| Figure 2 | `jp/03_figure2.R` | `jp/figure2_lss.png`, `jp/figure2_lss.pdf`, `jp/figure2_values.csv`, `jp/lss_figure2_speech_level_intervals.csv` | The intervals are 95% intervals based on variation across speeches |
| Appendix 1(i) top polarity words | `jp/02_lss_validation.R` | `jp/lss_top_polarity_words.csv` | |
| Appendix 1(ii) leave-one-out of seed words | `jp/02_lss_validation.R` | `jp/lss_seed_loo.csv`, `jp/lss_seed_loo_speaker_scores.csv` | |
| Appendix 1(iii) subsampling of seed words | `jp/02_lss_validation.R` | `jp/lss_seed_subsampling.csv`, `jp/lss_seed_subsampling_runs.csv` | |
| Appendix 1(iv) split-half | `jp/02_lss_validation.R` | `jp/lss_split_half.csv` | |
| Table 1 | `cn/lda_topics.py` | `cn/lda_k8_topic_words.csv`, `cn/lda_k8_topics.txt` | Japanese translations in `cn/table1_glossary_ja.csv` |
| Coherence in Section II.2 (0.53 to 0.58) | `cn/coherence.py` | `cn/coherence_cv.csv`, `cn/coherence_summary.json` | Same preprocessing as Table 1; the 8-topic model is the Table 1 model |
| Word Intrusion Test in Appendix 2 | `cn/word_intrusion.py` | `cn/word_intrusion_precision.csv`, `cn/word_intrusion_summary.json` | Check of the answer key: `cn/wit_key_consistency.csv`, `cn/wit_key_consistency.txt` |
| Figure 3(a) | None | — | Conceptual diagram of the procedure; not produced by the package |
| Figure 3(b) | `kr/run_kr.py` | `kr/president_scores_bootstrap_plot.png`, `kr/bootstrap_summary.csv` | |
| Vocabulary size and similar words in Section II.3 | `kr/run_kr.py` | `kr/word_similarity_checks.csv`, `kr/key_values.csv` | |
| Period-specific words (631) | `kr/run_kr.py` | `kr/time_word_statistics.csv` | |
| Cross-validation (accuracy, weighted F1) | `kr/run_kr.py` | `kr/cv_summary.json`, `kr/cv_fold_metrics.csv` | |
| Frequency-ratio thresholds (2 to 5) in Appendix 3 | `kr/run_kr.py` | `kr/frequency_threshold_results.csv`, `kr/frequency_threshold_spearman.csv`, `kr/labeled_words_ratio_*.csv` | |
| Entropy thresholds (0.3, 0.5, 0.7) in Appendix 3 | `kr/run_kr.py` | `kr/entropy_threshold_results.csv`, `kr/entropy_threshold_spearman.csv` | |
| Speeches by president and year (before and after removal) | `kr/run_kr.py` | `kr/speech_counts_by_president_year.csv`, `kr/speech_counts_by_president_year.md` | Table in "Known limitations" |
| Comparison with the numbers in the paper | `checks/compare.py` | `checks/comparison.csv` | |

## Known limitations

1. **Concentration of the missing Korean speeches**　Removing the speeches whose text could not be obtained does not remove the concentration of the missing speeches in particular presidents and years. The removed speeches are concentrated in Kim Dae-jung (822 → 171 speeches; 151 of the 171 are from 2002, and none is from 1998 or 1999), Lee Myung-bak (819 → 214; 197 from 2008) and Roh Tae-woo's 1992 (109 → 9). Most of the removed speeches (1,392) are PDFs that store the text as images and have no embedded text. Rebuilding the data from the PDFs with OCR would recover the text of more speeches and change the results. The speech pages of the Presidential Archives website show the text as HTML, so the missing texts might in future be filled in without OCR (data/README.en.md §3).

   Speeches by president and year (after removal / before removal; a blank cell means no speech in that year; same as `output/kr/speech_counts_by_president_year.md`)

   | Year | Roh Tae-woo | Kim Young-sam | Kim Dae-jung | Roh Moo-hyun | Lee Myung-bak | Park Geun-hye | Moon Jae-in |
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
   | Total | 501 / 601 | 728 / 728 | 171 / 822 | 762 / 780 | 214 / 819 | 493 / 493 | 1,354 / 1,392 |

2. **Early Japanese Diet records**　Records from before 1955 use old character forms and write the small kana of geminate consonants in full size (such as 「よつて」), and MeCab produces words specific to this period. Through the seed word 「自立」, these words raise the scores of Yoshida Shigeru and Ashida Hitoshi (without 「自立」 their scores fall to around 0). The split-half value also depends strongly on how the sentences are split in two (0.479 to 0.876 over 21 splits; this calculation is not included in the package).
3. **Chinese corpus**
   - The pages were selected by whether the sort key in the `categorylinks` table contains 「共产」. The sort key is usually the same as the page title, but 3 of the 1,482 titles do not contain 「共产」.
   - 189 of the 1,482 pages are redirects, whose text is a single line such as 「重定向 <target>」.
   - Pages whose title contains a space are lost in the extraction (210 of the 1,500 non-redirect articles whose title contains 「共产」).
   - Only 2 of the 110 articles whose title has the traditional form 「共產」 are included.
   - The paper says "for 4 to 15 topics", but the coherence was computed for six numbers of topics only: 4, 6, 8, 10, 12 and 15.
4. **Word Intrusion Test**　The authors checked the answer key against the questions of the form (2026-10-20). However, comparing the words that appear in the responses with the words of Table 1 suggests that at least the six words of Q4 and Q6 were not made from the top five words of a topic, as Appendix 2 says, but chosen from its top 18 words.
5. **Rebuilding the data**　This needs an internet connection and time, and the results may change because the sources may have been updated. The 20250901 dump of zhwiki is no longer on dumps.wikimedia.org (a copy of the XML file is on the Internet Archive; no source for the two SQL files was found). We have not checked whether the PDFs of the Korean speeches have changed since they were downloaded.
6. **Japanese data**　Because of the partial matching of the API, `J_senate_pm_speech.csv` contains 2,158 speeches that are not by the Prime Minister. They are not used in the analysis.
7. **Computing environment**　The package was tested only on Ubuntu 24.04 (x86_64). Whether the same numbers are obtained on other operating systems or computers has not been checked.
8. **Figures 1 and 3(a)**　They are conceptual diagrams and are not produced by the package.

## License

- **Code**: MIT License (`LICENSE`), copyright 2026 The authors. It applies to `run_all.sh`, `env.sh` and the files in `build/`, `jp/`, `cn/`, `kr/` and `checks/`.
- **Data**: subject to the terms of their sources; details in data/README.en.md.

| File | Terms |
|---|---|
| `data/wiki_articles_zh_communist.jsonl` | CC BY-SA 4.0 (<https://creativecommons.org/licenses/by-sa/4.0/>). Text of pages of the Chinese Wikipedia with the wiki markup removed. Attribution etc.: data/README.en.md §2 |
| `data/J_senate_pm_speech.csv` | Terms of the National Diet Library and Article 40(1) of the Japanese Copyright Act. Included by the authors' decision (data/README.en.md §1) |
| `data/K_presidential_speech_analysis.csv` | Copyright policy of the Presidential Archives and Articles 24 and 24-2 of the Korean Copyright Act. Included by the authors' decision (data/README.en.md §3) |
| `data/K_presidential_speech_excluded.csv`, `data/K_presidential_speech_link.csv` | The list (data.go.kr) has no restriction on the scope of use (data/README.en.md §4, §5) |
| `data/C_word_intrusion_responses.csv` | CC BY 4.0 (<https://creativecommons.org/licenses/by/4.0/>). Collected by the authors; the respondents agreed to the publication of their responses (data/README.en.md §6) |

## Citation

Paper:

> Mikiya, Yuki, Yu, Haichun, Lim, Jaehwan and Ito, Asei, "Quantitative Text Analysis in Japanese, Chinese, and Korean: Applications and Practices in Area Studies" (「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」), *Ajia Kenkyu* (*Asian Studies*), forthcoming.

The year, volume, issue, pages and DOI will be added once the paper is published (TODO (authors)).

This package: Mikiya, Yuki, Yu, Haichun, Lim, Jaehwan and Ito, Asei, "Replication package for 「日中韓言語を対象とした量的テキスト分析――地域研究への応用と実践」", GitHub, <https://github.com/Mikiya-Yuki/TextAnalysis_Tutorial_JCK_replication>. The version (tag) will be added when the package is published (TODO (authors)).

## References

### Data

- National Diet Library. 「国会会議録検索システム 検索用API」 (Diet Record Search System API). <https://kokkai.ndl.go.jp/api.html> (retrieved 12 September 2025).
- Wikimedia Foundation. "zhwiki dump 20250901" (pages-articles-multistream.xml.bz2, page.sql.gz, categorylinks.sql.gz). <https://dumps.wikimedia.org/zhwiki/latest/> (retrieved 19 September 2025). Copy: <https://archive.org/details/wikipedia-20250901-zh-pages-articles>.
- 행정안전부 대통령기록관 (Presidential Archives, Ministry of the Interior and Safety). 「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」. 공공데이터포털 (Public Data Portal). <https://www.data.go.kr/data/15084167/fileData.do> (retrieved 1 November 2024).
- 행정안전부 대통령기록관. 「대통령연설기록」 (presidential speech records). <https://www.pa.go.kr/research/contents/speech/index.jsp> (no record of the date on which the PDFs were downloaded).
- Prime Minister's Office of Japan. 「歴代内閣」 (list of cabinets). <https://www.kantei.go.jp/jp/rekidainaikaku/index.html> (source of `jp/pm_terms.csv`).

### Methods (from the references of the paper)

- Blei, David M., Ng, Andrew Y. and Jordan, Michael I. (2003), "Latent Dirichlet Allocation," *Journal of Machine Learning Research*, 3, pp. 993–1022.
- Chang, Jonathan, Boyd-Graber, Jordan, Gerrish, Sean, Wang, Chong and Blei, David M. (2009), "Reading tea leaves: How humans interpret topic models," in *Advances in Neural Information Processing Systems 22*, pp. 288-296.
- Kudo, Taku, Yamamoto, Kaoru and Matsumoto, Yuji (2004), "Applying Conditional Random Fields to Japanese Morphological Analysis," in *Proceedings of the 2004 Conference on Empirical Methods in Natural Language Processing*, pp. 230–237.
- Mikolov, Tomas, Ilya Sutskever, Kai Chen, Greg S. Corrado and Jeff Dean (2013), "Distributed representations of words and phrases and their compositionality," *Advances in Neural Information Processing Systems 26*.
- Park, Eunjeong L. and Cho, Sungzoon (2014), "KoNLPy: Korean natural language processing in Python," in *Proceedings of the 26th Annual Conference on Human & Cognitive Language Technology*, pp. 133-136.
- Watanabe, Kohei (2021), "Latent Semantic Scaling: A Semisupervised Text Analysis Technique for New Domains and Languages," *Communication Methods and Measures*, 15(2), pp. 81-102.

### Structure of this README

- Vilhuber, Lars, Marie Connolly, Miklós Koren, Joan Llull and Peter Morrow (2022), "A template README for social science replication packages" (v1.1), Zenodo, <https://doi.org/10.5281/zenodo.7293838>.

## Acknowledgements

The structure of this README follows the template README of the Social Science Data Editors (<https://social-science-data-editors.github.io/template_README/>, consulted on 2026-10-19).
