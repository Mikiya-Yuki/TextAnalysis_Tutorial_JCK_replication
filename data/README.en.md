# Data in data/

[日本語版](README.md)

This folder holds the data used in the analyses. For each file we give its content, number of records, main columns, source, retrieval date, terms of use and SHA-256. The SHA-256 values are listed in `SHA256SUMS`; run `sha256sum -c SHA256SUMS` in this folder to check them. We checked the terms of use on each page on 2026-10-19. Points that need a legal judgement and could not be confirmed are marked "not confirmed".

The raw data (the Chinese Wikipedia dump and the PDFs of the Korean presidential speeches) are not included. Their sources, retrieval dates and the scripts that rebuild the data (`build/`) are given under "How to rebuild" in each section. Rebuilt data never replace the shipped data automatically.

## Overview

| File | Content | Records | Source | Terms of use (details in each section) |
|---|---|---:|---|---|
| `J_senate_pm_speech.csv` | Speeches in the Budget Committee of the House of Councillors (API query: speaker title 内閣総理大臣, Prime Minister) | 53,146 | National Diet Library, Diet Record Search System API | Copyright in each speech belongs to the speaker; included on the basis of Article 40(1) of the Copyright Act (§1) |
| `wiki_articles_zh_communist.jsonl` | Pages of the Chinese Wikipedia | 1,482 | zhwiki dump 20250901 | CC BY-SA 4.0 (§2) |
| `K_presidential_speech_analysis.csv` | Korean presidential speeches (7 presidents after democratization; speeches whose text was obtained) | 4,223 | Presidential Archives, Ministry of the Interior and Safety (Korea) | Included on the basis of Articles 24 and 24-2 of the Korean Copyright Act (§3) |
| `K_presidential_speech_excluded.csv` | List of the speeches removed because their text could not be obtained (no text) | 1,412 | Same | The list is "no restriction on the scope of use" (§4) |
| `K_presidential_speech_link.csv` | List of speeches (with PDF URLs; no text) | 8,565 | Same (Public Data Portal) | "No restriction on the scope of use" (§5) |
| `C_word_intrusion_responses.csv` | Responses to the Word Intrusion Test used in the analysis | 7 | Collected by the authors with Google Forms | CC BY 4.0 (§6) |

## 1. `J_senate_pm_speech.csv` (Japanese)

**Content**　Speeches in the Budget Committee (予算委員会) of the House of Councillors (参議院), obtained through the search API of the National Diet Library's Diet Record Search System (国会会議録検索システム; speech-level output, `https://kokkai.ndl.go.jp/api/speech`). One row is one speech; the columns are the API's output fields as they are (21 columns). CSV, UTF-8, CRLF line endings.

- Records: 53,146 (CSV records; because speeches contain line breaks, this differs from the number of text lines, 91,185)
- Meeting dates: 1947-08-22 to 2024-12-17 (minimum and maximum of `date`)
- SHA-256: `c4ebd19ee2380bb2c4dc100c782c4c8b99d25dbff537d45e7abb2847bc07700c`

**Query**　`nameOfHouse=参議院`, `nameOfMeeting=予算委員会`, `speakerPosition=内閣総理大臣`, `from=1947-01-01`, `until=2024-12-31`; 100 records per request (`maximumRecords=100`) in JSON, with 3 seconds between requests. Script: `build/jp_01_fetch_kokkai.py`.

**Speeches included because of partial matching**　According to the API specification, the speaker title (`speakerPosition`) and the meeting name (`nameOfMeeting`) are matched partially. The file therefore also contains:

- 2,158 speeches that are not by the Prime Minister: acting Prime Ministers (内閣総理大臣臨時代理, another minister acting for the PM), former secretaries to the PM (元・前内閣総理大臣秘書官), staff of the Prime Minister's Office (内閣総理大臣官房), special advisers (内閣総理大臣補佐官), "内閣参事官兼内閣総理大臣" (a Cabinet councillor), and others.
- 379 speeches in the subcommittees of the Budget Committee (予算委員会第一〜第五分科会). None of them is by the Prime Minister.

**Rows used in the analysis**　Rows in which one of the parts of `speakerPosition` separated by 「・」 is exactly 「内閣総理大臣」 (50,988 rows). This keeps the speeches the PM made while also holding another post (2,008 rows) and drops acting PMs, secretaries, special advisers, staff of the PM's Office and "内閣参事官兼内閣総理大臣" (3 rows). The condition is written in one place, `jp/config.R`. `jp/01_preprocess.R` checks with `jp/pm_terms.csv` (from 「歴代内閣」, the list of cabinets of the Prime Minister's Office) that every speaker analysed is a Prime Minister and that every speech falls within his term of office.

| `speakerPosition` of the rows used | Rows |
|---|---:|
| 内閣総理大臣 (Prime Minister) | 48,980 |
| 内閣総理大臣・外務大臣 (PM and Minister for Foreign Affairs) | 1,611 |
| 内閣総理大臣・外務大臣臨時代理 (PM and acting Minister for Foreign Affairs) | 259 |
| 内閣総理大臣・外務大臣臨時代理・経済企画庁長官事務取扱 | 67 |
| 内閣総理大臣・大蔵大臣 (PM and Minister of Finance) | 59 |
| 内閣総理大臣・農林大臣臨時代理 (PM and acting Minister of Agriculture and Forestry) | 12 |
| Total | 50,988 |

Records from before 1955 use old character forms and write the small kana of geminate consonants in full size (such as 「よつて」): of the 1,742 PM speeches analysed from before 1955, 13.9% contain 「よつて」, and none after 1955 does. For the effect on the analysis, see README, "Known limitations", 2.

**Main columns** (descriptions follow the field names in the API specification)

| Column | Description |
|---|---|
| `speechID` | Speech ID |
| `issueID` | Record (issue) ID |
| `session` | Diet session number |
| `nameOfHouse` | House (always 参議院) |
| `nameOfMeeting` | Meeting name |
| `issue` | Issue number |
| `date` | Meeting date |
| `closing` | Flag for meetings held while the Diet is not in session |
| `speechOrder` | Speech number |
| `speaker` | Speaker name |
| `speakerYomi` | Reading of the speaker name |
| `speakerGroup` | Speaker's parliamentary group |
| `speakerPosition` | Speaker's title |
| `speakerRole` | Speaker's role |
| `speech` | Speech text |
| `startPage` | First page on which the speech is printed |
| `speechURL` | URL of the speech |
| `meetingURL` | URL of the text view of the record |
| `pdfURL` | URL of the PDF view of the record (only when it exists) |
| `imageKind` | Image type |
| `searchObject` | Part searched |

**Retrieval date**　2025-09-12. Footnote 5 of the paper also gives 12 September 2025.

**Terms of use** (checked 2026-10-19)

- Section 4 (利用条件・免責事項, terms of use and disclaimer) of the API specification (<https://kokkai.ndl.go.jp/api.html>) states:
  - Use follows the National Diet Library's terms of use for its website content (国立国会図書館ウェブサイトのコンテンツ利用規約).
  - Copyright in speeches by NDL staff and in the database itself belongs to the National Diet Library.
  - Copyright in all other speeches belongs to the individual speakers, and their use in principle requires the permission of the copyright holder. Permission is not needed where the term of protection has expired, or where a limitation in the Copyright Act applies (reproduction for private use, quotation, use of parts that are political speeches or statements, news reporting, information analysis by computer, etc.), under the conditions set by the Act. Users must check for themselves whether permission is needed and under what conditions use without permission is allowed.
  - Avoid use that loads the system; for machine access, avoid parallel requests and wait a few seconds after each response. No registration is needed to use the API.
  - Users are responsible for any copyright issue arising from their use of the system.
- The NDL's terms of use for its website content (<https://www.ndl.go.jp/jp/sitepolicy/terms.html>) allow the content to be used under terms based on the Public Data License version 1.0 (PDL1.0, <https://www.digital.go.jp/resources/open_data/public_data_license_v1.0>), except for content whose copyright belongs to third parties and some other content. PDL1.0 requires the source to be stated and, when the content is edited or processed, a statement that it was edited and by whom.
- Article 40(1) of the Japanese Copyright Act (heading: 公開の演説等の利用, use of public speeches, etc.; e-Gov <https://laws.e-gov.go.jp/law/345AC0000000048>): "公開して行われた政治上の演説又は陳述……は、同一の著作者のものを編集して利用する場合を除き、いずれの方法によるかを問わず、利用することができる" (political speeches or statements made in public ... may be used by any means, except where works of the same author are compiled; our translation). Use under this article requires the source to be indicated (Article 48(1)(ii)).
- **Redistribution**: the authors decided to include and publish this file on the basis of Article 40(1) of the Copyright Act (2026-10-20). Two points have not been confirmed legally:
  1. Whether the speeches that are not by the PM (2,158 rows, such as answers by secretaries or staff of the PM's Office; not used in the analysis) are "political speeches or statements".
  2. Whether distributing this file, which contains many speeches of each PM, falls under the exception in Article 40(1), "where works of the same author are compiled".
- Example source statement (following the example in PDL1.0): 「出典：国立国会図書館『国会会議録検索システム 検索用API』（<https://kokkai.ndl.go.jp/api.html>）、PDL1.0（<https://www.digital.go.jp/resources/open_data/public_data_license_v1.0>）。API の応答（JSON）を本パッケージの著者が CSV に変換して作成。」 (Source: National Diet Library, Diet Record Search System API; PDL1.0. Converted from the API's JSON responses to CSV by the authors of this package.)

**How to rebuild**　After `uv sync --frozen --group build` and `source env.sh`, run `.venv/bin/python build/jp_01_fetch_kokkai.py`. The default output is `output/jp/build/J_senate_pm_speech.csv`; the shipped file is not overwritten (the output can be changed with `--output`). An internet connection is needed. About 530 requests are sent 3 seconds apart, so the download should take 30 to 40 minutes (not timed). We have not checked whether a new download is identical to the shipped file.

## 2. `wiki_articles_zh_communist.jsonl` (Chinese)

**Content**　1,482 pages extracted from the dump of the Chinese Wikipedia (zhwiki) of 1 September 2025 (20250901). JSON Lines with one page per line, UTF-8, with two keys: `title` (page title) and `text` (page text). The text is plain text from which the wiki markup was removed with `strip_code()` of mwparserfromhell.

- Records: 1,482 (1,482 lines)
- SHA-256: `8d49360f6e0b030d1cc99e599243fb5625ac107001723a2bff151231bef31dc9`
- Extracted on: 2025-09-19
- 189 of the 1,482 pages are redirects, whose text is a single line such as 「重定向 中央军事委员会」 or 「REDIRECT …」. The other 1,293 are articles.

**Selection**　Pages in the main namespace (0), including redirects, that belong to at least one category and have, for one of their categories, a sort key (`cl_sortkey`) in the `categorylinks` table that contains 「共产」. The counts below were checked with `build/cn_audit_dump_selection.py` (a check run with the dump in `data/wiki/`; output in `output/cn/build_audit/`).

- The `categorylinks` table of the 2025 dumps has no column with the category name (`cl_to`). Its columns are `cl_from`, `cl_sortkey`, `cl_timestamp`, `cl_sortkey_prefix`, `cl_type`, `cl_collation_id` and `cl_target_id`. The extraction script reads the second value of each row, which is `cl_sortkey`.
- The sort key is the page title, or the sort-key prefix (`cl_sortkey_prefix`, set with DEFAULTSORT and the like) and the title joined by a line break, with Latin letters in upper case (checked in the dump). As a result, the selected pages are, with few exceptions, pages whose title contains 「共产」.
- The sort key selected 4,246 page IDs; 1,738 of them are pages in the main namespace (235 of these redirects), and the text of 1,482 was extracted. The 256 pages that were not extracted (210 articles and 46 redirects) are pages whose title contains a space (`page.sql.gz` writes spaces in titles as 「_」, while the XML keeps the spaces, so the titles do not match).
- 1,479 of the 1,482 titles contain 「共产」. The other three were selected because one of their categories has a sort-key prefix containing 「共产」: 「共产主义国家」 for 「共產主義國家」, 「共产主义」 for 「共產主義史」 (two categories) and 「中国共产党党员」 for 「甲央」.
- Of the 110 articles whose title contains the traditional form 「共產」, only the two above are included (the sort keys of the other 108 do not contain 「共产」).
- The Chinese Wikipedia does not keep separate articles for simplified and traditional characters. The system stores the source text as the editors typed it and converts the script when a page is displayed (<https://zh.wikipedia.org/wiki/Help:中文维基百科的繁简、地区词处理>). The dump contains this source text, so simplified and traditional characters are mixed. The analysis converts the text to simplified characters with OpenCC (`t2s`) (`cn/lda_topics.py`; `cn/coherence.py` uses the same preprocessing).

**Dump** (not included)

| File | Bytes | SHA-1 |
|---|---:|---|
| `zhwiki-20250901-pages-articles-multistream.xml.bz2` | 3,343,017,040 | `da1c4502d930ec3b478fa804d8e5f4cf4e903d60` |
| `zhwiki-20250901-page.sql.gz` | 269,446,173 | `76ef84c1775d6f36115d9cdd853544f5f5565bf9` |
| `zhwiki-20250901-categorylinks.sql.gz` | 235,497,997 | `98b66323515f8516f3b9443d97a4d87841a4edfd` |

- 3,847,961,210 bytes in total (about 3.8 GB). Downloaded on 2025-09-19 from <https://dumps.wikimedia.org/zhwiki/latest/> under the names `zhwiki-latest-*`. The SHA-1 of the three files match the checksum list published by Wikimedia for the 20250901 dump (`zhwiki-20250901-sha1sums.txt`; checked on 2026-10-19 against the copy kept by the Internet Archive). The SQL files end with "Dump completed on 2025-09-02".
- The 20250901 dump is no longer on dumps.wikimedia.org (checked 2026-10-19; the oldest dump there is 20260301). `pages-articles-multistream.xml.bz2` is available from the Internet Archive at <https://archive.org/details/wikipedia-20250901-zh-pages-articles> (MD5 and SHA-1 match). We found no public copy of the 20250901 `page.sql.gz` and `categorylinks.sql.gz` (not confirmed).

**How to rebuild**　Put the three dump files in `data/wiki/`. The script reads files named `zhwiki-latest-*`, so rename files obtained as `zhwiki-20250901-*` (for example from the Internet Archive) to `zhwiki-latest-*`. After `uv sync --frozen --group build` and `source env.sh`, run `.venv/bin/python build/cn_05_01_data_generation_C.py`. The default output is `output/cn/build/wiki_articles_zh_communist.jsonl`; the shipped file is not overwritten. This should take tens of minutes (not timed). The check of the selection (`build/cn_audit_dump_selection.py`) does not read the XML and takes 2 to 3 minutes (peak memory about 0.8 GB).

**Terms of use** (checked 2026-10-19)

- Wikipedia text is available under two licenses: CC BY-SA 4.0 (<https://creativecommons.org/licenses/by-sa/4.0/>) and the GNU Free Documentation License (GFDL; unversioned, with no invariant sections, front-cover texts or back-cover texts). Some text is available only under CC BY-SA or a license compatible with it. Sources: "Wikipedia:版权信息" on the Chinese Wikipedia (<https://zh.wikipedia.org/wiki/Wikipedia:版权信息>), section 7 of the Wikimedia Foundation Terms of Use (<https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use>), and the license information for the dumps (<https://dumps.wikimedia.org/legal.html>).
- Conditions for redistribution (section 7 of the Terms of Use and "Wikipedia:版权信息"):
  1. Attribution: give a hyperlink or URL to the pages reused (the history page of each page lists its authors), or a link to a stable copy that conforms with the license, or a list of all authors.
  2. Indication of changes: indicate that the original text was modified.
  3. License notice: with each copy distributed, state that the work is released under CC BY-SA and give a link to the license text.
  4. ShareAlike: release modified or added content under CC BY-SA 4.0 or a later version.
- The license information for the dumps states that the dumps may contain copyright infringements that have not yet been found, and that their use is at the user's own risk.
- **This file**: distributed under CC BY-SA 4.0.
  - Attribution: the URL of each page is `https://zh.wikipedia.org/wiki/` followed by its title (`title`); the history page of the page lists its authors. The text is the version in the dump of 1 September 2025.
  - Changes: the wiki markup was removed and the text converted to plain text (`strip_code()` of mwparserfromhell).
  - License: CC BY-SA 4.0, <https://creativecommons.org/licenses/by-sa/4.0/>

## 3. `K_presidential_speech_analysis.csv` (Korean)

**Content**　Of the presidential speech records published by the Presidential Archives (대통령기록관, Ministry of the Interior and Safety, Korea), the 4,223 speeches of the seven presidents after democratization (Roh Tae-woo, Kim Young-sam, Kim Dae-jung, Roh Moo-hyun, Lee Myung-bak, Park Geun-hye, Moon Jae-in) whose text was obtained (1,936 conservative, 2,287 progressive). CSV, UTF-8 with BOM, 11 columns.

- Records: 4,223 (CSV records; the texts contain line breaks)
- SHA-256: `3d06c6642aefaccb3c70c2f3b0b4f93d6c8d592ad7962fc8740a6d5db8d8d58f`

**How the file was made** (`build/kr_02` → `kr_03` → `kr_04` → `kr_05`)

1. The list of speeches (`K_presidential_speech_link.csv`, §5) was downloaded from the Public Data Portal (data.go.kr) dataset 「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」 (<https://www.data.go.kr/data/15084167/fileData.do>).
2. The PDF of each speech was downloaded from the URL in column `원문보기` (dams.pa.go.kr), and the text was taken from the text embedded in the PDF (its text layer) with PyPDF2 (`build/kr_02_data_generation.py`). No text could be obtained from PDFs that store the text as images (PDFs without a text layer).
3. Chinese characters (hanja, U+4E00 to U+9FFF) were removed from the text (`body` → `body_clean`; `build/kr_03_preprocessing.py`).
4. The camp of each president was added (`categ`: 0 = before democratization, 1 = conservative, 2 = progressive; `build/kr_04_label.py`).
5. Of the 5,635 speeches with `categ` 1 or 2, the 1,412 whose text could not be obtained were removed as missing (`build/kr_05_make_analysis_data.py`). The shipped file was made by applying this step to the `K_presidential_speech_cleaned.csv` made in steps 2 to 4 (SHA-256 `e00e17af5f506050d1b2ef2994dd6d5a1b072d68056076a9ca438b3d3ab4468c`; not shipped).

**PDFs that store the text as images**　`build/kr_02_data_generation.py` includes a step that tries OCR with Tesseract on PDFs without a text layer. The shipped data were built in an environment without Tesseract, so no OCR took place. The speeches whose PDF has no text layer (2,010 in the whole file, 1,392 in the analysis target) therefore have no text, and their reason for removal is recorded as `ocr_error`. The 4,223 remaining texts thus come from the text embedded in the PDFs. A check on a sample (`build/kr_06_check_pdf_text_layer.py`; `output/kr/pdf_check/pdf_text_layer_check.csv`): for seven speeches chosen at random, one per president, the text rebuilt from the PDF text layer was identical to the shipped `body_clean`; the PDF of one speech whose text could not be obtained has no fonts and no text layer. Rebuilding the data from the PDFs with Tesseract and its Korean language data would recover the text of more speeches and change the results.

**Removed speeches**　1,412 speeches, listed in `K_presidential_speech_excluded.csv`: PDFs that store the text as images, from which no text was obtained, 1,392, no link 16, HTTP error (404) 1, empty text 3. Removing them does not remove the concentration of the missing speeches in particular presidents and years (counts by president and year: README, "Known limitations", 1).

| President | Before | After | Removed |
|---|---:|---:|---:|
| Roh Tae-woo (노태우) | 601 | 501 | 100 |
| Kim Young-sam (김영삼) | 728 | 728 | 0 |
| Kim Dae-jung (김대중) | 822 | 171 | 651 |
| Roh Moo-hyun (노무현) | 780 | 762 | 18 |
| Lee Myung-bak (이명박) | 819 | 214 | 605 |
| Park Geun-hye (박근혜) | 493 | 493 | 0 |
| Moon Jae-in (문재인) | 1,392 | 1,354 | 38 |
| Total | 5,635 | 4,223 | 1,412 |

One speech in English (Park Geun-hye, 2014, 구분번호 1400120) is kept because its text was obtained correctly. No Korean noun is extracted from it.

**Main columns**

| Column | Description |
|---|---|
| `구분번호` | Number in the list; the same as the number of the speech page on the Presidential Archives website (`artid`; checked for 6 speeches) |
| `대통령` | President |
| `글제목` | Title of the speech |
| `연설연도` | Year of the speech (one value is an 8-digit date: 20220330) |
| `원문보기` | URL of the original PDF |
| `연설장소` | Domestic or abroad (국내, 국외, 국제, 해외; one value, " 국내", has a leading space) |
| `title`, `date`, `end` | First, second and last lines of the text taken from the PDF; not necessarily a title or a date. Not used in the analysis |
| `body_clean` | Lines 3 to second-to-last of the text, with hanja removed. The text used in the analysis |
| `categ` | Camp (1 = conservative, 2 = progressive) |

**Retrieval dates**　List: 2024-11-01 (as stated in the footnote of the paper). PDFs (texts): there is no record of the download date.

**Terms of use** (checked 2026-10-19)

- List (data.go.kr): the dataset page gives the scope of use (이용허락범위) as 「이용허락범위 제한 없음」 (no restriction), free of charge. The Public Data Portal's use policy (<https://www.data.go.kr/ugs/selectPortalPolicyView.do>) says that public data containing copyrighted works are provided with a Korea Open Government License (공공누리, KOGL) type that shows the scope of use.
- Texts: the copyright policy of the Presidential Archives portal (<https://www.pa.go.kr/portal/siteInfo/siteInfo04.do>) states:
  - Under Article 24-2 of the Copyright Act (free use of public works), works for which the Presidential Archives holds all economic rights, or has the consent of the right holder, carry a KOGL mark and may be used freely without further permission.
  - The portal also provides material for which it does not hold all economic rights. Apart from simple viewing, modifying, reproducing, distributing or adapting such material without the permission of the copyright holder is prohibited.
  - Under every KOGL type, the source (year of publication, the name of the Presidential Archives and the portal URL, and the name of the author where it is shown) must be indicated.
- Speech pages: the individual pages of the speech records (<https://www.pa.go.kr/research/contents/speech/index.jsp>; 6 pages checked on 2026-10-19) show no KOGL mark for the speech. The footer of the pages shows, for the whole site, the mark of KOGL type 3 (attribution, no derivatives). The 「출처」 (source) field of each page names a collection of speeches, such as 『김대중대통령연설문집 제1권』 (Office of the President).
- Korean Copyright Act (National Law Information Center, <https://www.law.go.kr/법령/저작권법>; Act No. 21336, version in force from 2026-08-11):
  - Article 24 (use of political speeches, etc.): 「공개적으로 행한 정치적 연설 및 법정ㆍ국회 또는 지방의회에서 공개적으로 행한 진술은 어떠한 방법으로도 이용할 수 있다. 다만, 동일한 저작자의 연설이나 진술을 편집하여 이용하는 경우에는 그러하지 아니하다.」 (Political speeches made in public and statements made in public in court, the National Assembly or local councils may be used by any means; this does not apply where speeches or statements of the same author are compiled. Our translation.)
  - Article 37(1): whoever uses a work under the provisions of the same subsection, including Article 24, must indicate its source.
  - Article 24-2(1): works made in the course of duty and made public by the State or a local government, and works whose economic rights they hold in full by contract, may be used without permission (except, for example, where they contain information related to national security).
- **Redistribution**: the authors decided to include and publish this file on the basis of Articles 24 and 24-2 of the Korean Copyright Act (2026-10-20). The following points have not been confirmed legally:
  1. Whether the speech texts carry a KOGL mark, and which type (type 3 prohibits modification; whether processing such as removing hanja counts as modification is also not confirmed). This needs an inquiry to the Presidential Archives (기록서비스과).
  2. Whether distributing this file, which contains many speeches of each president, falls under the proviso of Article 24 (compiling speeches of the same author).
  3. Whether Article 24-2 applies (whether the author of the speeches is the State or the president personally).
- Example source statement: 「출처: 행정안전부 대통령기록관, 대통령연설기록（<https://www.pa.go.kr/research/contents/speech/index.jsp>）; 공공데이터포털「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」（<https://www.data.go.kr/data/15084167/fileData.do>）」. The copyright policy of the Presidential Archives also asks for the year of publication; we have not checked the year of publication of each speech.

**How to rebuild**　After `uv sync --frozen --group build` and `source env.sh`, run `build/kr_02_data_generation.py`, `kr_03_preprocessing.py`, `kr_04_label.py` and `kr_05_make_analysis_data.py` in this order (input: the shipped `data/K_presidential_speech_link.csv`).

- All output goes to `build/output/kr/`; nothing is written into `data/` (`kr_05` stops if asked to write into `data/`). `kr_05` prints the SHA-256 of the two files it writes and whether they are identical to the shipped files. To use rebuilt data in the analysis, replace the files of the same names in `data/` by hand.
- About 8,500 PDFs (8,528 of the 8,565 speeches in the list have a link); an internet connection and time (expected to be a few hours; not timed) are needed.
- To obtain the same result as the shipped data, run without Tesseract (as when the shipped data were built, no OCR then takes place and no text is obtained from the PDFs that store the text as images). With Tesseract, its Korean language data (`tesseract-ocr`, `tesseract-ocr-kor`) and Poppler (`poppler-utils`), OCR works, the text of more speeches is recovered and the results change.
- We have not checked whether the PDFs have changed since they were downloaded.
- For reference: the speech pages of the Presidential Archives website show the text of the speech as HTML text (checked for 6 speeches on 2026-10-19, including speeches whose text could not be obtained in the shipped data, such as Kim Dae-jung's inaugural address, 구분번호 1308525). This package does not use them.

## 4. `K_presidential_speech_excluded.csv` (Korean)

**Content**　The list of the 1,412 speeches removed when `K_presidential_speech_analysis.csv` was made. It contains no speech text. CSV, UTF-8 with BOM, 6 columns.

- Records: 1,412
- SHA-256: `ceed123568a3581b199ac2b82d414eb29ef8e429102d4ec420395230108f411f`
- Columns: `구분번호`, `대통령`, `글제목`, `연설연도`, `원문보기` (values from the list) and `exclusion_reason` (`ocr_error`, a PDF that stores the text as images and from which no text was obtained, 1,392; `no_link` 16; `http_error` 1; `empty_body` 3)
- Terms of use: the file consists only of fields of the list (data.go.kr), so the terms of the list apply (이용허락범위 제한 없음; §5).

## 5. `K_presidential_speech_link.csv` (Korean)

**Content**　The list of speeches downloaded from the Public Data Portal (data.go.kr) dataset 「행정안전부 대통령기록관_대통령연설기록(연설문)_20230912」 (<https://www.data.go.kr/data/15084167/fileData.do>), as downloaded. It contains 8,565 speeches, from the first president Syngman Rhee to the 19th president Moon Jae-in, and no speech text. CSV, CP949 with CRLF line endings (both as downloaded), 6 columns. It is the input for rebuilding the Korean data (`build/kr_02_data_generation.py` only reads it).

- Records: 8,565
- SHA-256: `5be9c52c500aa51771cc6004fa3718a9d7c4ceb9c0a53457fb5b339cccfe4de1`
- Columns: `구분번호` (number in the list), `대통령` (president), `글제목` (title of the speech), `연설연도` (year of the speech), `원문보기` (URL of the original PDF; empty for 37 speeches), `연설장소` (domestic or abroad). The column names and the number of records match the description on the dataset page.
- Dataset page: registered 2023-08-29, modified 2025-05-09, provided as CSV (checked 2026-10-19). We have not checked whether the current version is the same as the one downloaded on 2024-11-01.
- Retrieval date: 2024-11-01 (as stated in the footnote of the paper)
- Terms of use: the dataset page gives the scope of use (이용허락범위) as 「이용허락범위 제한 없음」 (no restriction), free of charge (checked 2026-10-19).

## 6. `C_word_intrusion_responses.csv` (Chinese, Appendix 2)

**Content**　The responses of the seven respondents used in the Word Intrusion Test of Appendix 2; one row per respondent. The file holds the rows used in the analysis, taken from the export of the responses the authors collected with Google Forms (original file name 「词语入侵测试（Word Intrusion Test）（回答） .csv」). The columns, the character encoding and the line endings (CRLF) are those of the original export. CSV, UTF-8, 8 columns.

- Records: 7 (7 rows)
- SHA-256: `e01b359e7471ce6abe0c79f4a9665b6da0731b25bd0f24c01d9eea5c2bb21614`
- Task: We presented one question for each of the eight topics in Table 1. Each question combined five words from one topic with one word from another topic (the intruder). Respondents chose the word that did not belong with the other five.
- Word ranks: We matched each question to the topic with the same number in Table 1 and checked the probability ranks of the non-intruder words selected by respondents (`cn/wit_key_consistency.py`). Three words fell outside the top five described in Appendix 2. In Q4, 设置 ranked 18th. In Q6, 印度 ranked 10th and 马列 ranked 15th. The file records only the words respondents selected, so it cannot establish the ranks of options that no one chose.
- Columns

| Column | Description |
|---|---|
| `Q1. 请选出与其他5个词语不合群的词：` to `Q8. 请选出与其他5个词语不合群的词：` | The word the respondent chose in each question. The column names are the question text ("choose the word that does not belong with the other five words") |

- Personal information: there is no column with names, e-mail addresses or response times, and the file contains no information that identifies a respondent (checked 2026-10-19).
- Answer key: in `cn/word_intrusion.py`. The authors checked it against the questions of the form (2026-10-20).
- Collected: the responses used in the analysis were obtained with Google Forms on 9 and 10 April 2026.
- Terms of use: data collected by the authors, published under CC BY 4.0 (<https://creativecommons.org/licenses/by/4.0/>). The respondents agreed to the publication of their responses.

## Raw data and intermediate files not included

| Item | Size | Where to get it | Note |
|---|---|---|---|
| zhwiki dump 20250901 (three files) | about 3.8 GB | §2 | Input of `build/cn_05_01_data_generation_C.py` and `build/cn_audit_dump_selection.py`; put in `data/wiki/` |
| PDFs of the Korean presidential speeches | about 8,500 files | URLs in column `원문보기` of the list (dams.pa.go.kr) | Downloaded by `build/kr_02_data_generation.py` |
| `K_presidential_speech.csv`, `K_presidential_speech_cleaned.csv` | — | Made by `build/kr_02` to `kr_04` in `build/output/kr/` | Intermediate files of the rebuild |

## Summary of the terms of use

| File | Original terms | Redistribution | Basis (checked 2026-10-19) |
|---|---|---|---|
| `J_senate_pm_speech.csv` | Copyright in each speech belongs to the speaker; the database belongs to the NDL (terms based on PDL1.0); Article 40(1) of the Copyright Act, etc. | Included and published (authors' decision; §1) | <https://kokkai.ndl.go.jp/api.html>, <https://www.ndl.go.jp/jp/sitepolicy/terms.html>, <https://laws.e-gov.go.jp/law/345AC0000000048> |
| `wiki_articles_zh_communist.jsonl` | CC BY-SA 4.0 (most text also GFDL) | Yes, under CC BY-SA 4.0 with attribution, indication of changes and a license notice | <https://zh.wikipedia.org/wiki/Wikipedia:版权信息>, <https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use>, <https://dumps.wikimedia.org/legal.html> |
| `K_presidential_speech_analysis.csv` | List: no restriction. Texts: no KOGL mark could be confirmed. Korean Copyright Act, Articles 24 and 24-2 | Included and published (authors' decision; §3) | <https://www.data.go.kr/data/15084167/fileData.do>, <https://www.pa.go.kr/portal/siteInfo/siteInfo04.do>, <https://www.law.go.kr/법령/저작권법> |
| `K_presidential_speech_excluded.csv` | List: no restriction | Yes | <https://www.data.go.kr/data/15084167/fileData.do> |
| `K_presidential_speech_link.csv` | No restriction | Yes | <https://www.data.go.kr/data/15084167/fileData.do> |
| `C_word_intrusion_responses.csv` | Authors' data | Yes, under CC BY 4.0 (the respondents consented) | <https://creativecommons.org/licenses/by/4.0/> |
