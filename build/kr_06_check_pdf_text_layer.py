"""Optional check: did the shipped Korean texts come from the PDF text layer?

The shipped Korean data were built without OCR: build/kr_02_data_generation.py
tries OCR only when a PDF has no text layer, and it ran in an environment
without Tesseract, so no OCR took place (such speeches have the reason
``ocr_error``).  The texts in the analysis data should therefore come from the
text embedded in the PDFs (the text layer) read by PyPDF2.  This script checks
that on a small sample:

* one retained speech per president (random, seed 42) and one speech that was
  excluded because no text was obtained from its PDF (reason ``ocr_error``);
* each PDF is downloaded from the ``원문보기`` URL (one request every few
  seconds) into ``--pdf-dir`` (outside the package; the PDFs are not shipped);
  a PDF already in ``--pdf-dir`` is read from there instead;
* the number of fonts in the PDF is recorded: a PDF without fonts has no text
  layer (e.g. a page made of scanned images) and needs OCR;
* the text layer is read with PyPDF2 exactly as in kr_02, the body is cut out
  and hanja are removed exactly as in kr_02/kr_03, and the result is compared
  with ``body_clean`` in the shipped data.

Needs network access.  Run from the package root after ``source env.sh``::

    .venv/bin/python build/kr_06_check_pdf_text_layer.py --pdf-dir /path/outside/package

Output: output/kr/pdf_check/pdf_text_layer_check.csv
"""

from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import io
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import PyPDF2
import requests

PROJECT_DIR = Path(__file__).resolve().parents[1]
ANALYSIS_PATH = PROJECT_DIR / "data" / "K_presidential_speech_analysis.csv"
EXCLUDED_PATH = PROJECT_DIR / "data" / "K_presidential_speech_excluded.csv"
OUTPUT_PATH = PROJECT_DIR / "output" / "kr" / "pdf_check" / "pdf_text_layer_check.csv"
PRESIDENT_ORDER = ["노태우", "김영삼", "김대중", "노무현", "이명박", "박근혜", "문재인"]
HANJA_REGEX_PATTERN = r"[\u4e00-\u9fff]+"  # same as build/kr_03_preprocessing.py
HEADERS = {  # same as build/kr_02_data_generation.py
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}


def text_layer(pdf_bytes: bytes) -> tuple[str, int, dict]:
    """PyPDF2 extraction exactly as in kr_02 (pages without text are skipped)."""
    with io.BytesIO(pdf_bytes) as handle:
        reader = PyPDF2.PdfReader(handle)
        if reader.is_encrypted:
            reader.decrypt("")
        pages_text = [page.extract_text() for page in reader.pages if page.extract_text()]
        metadata = {
            key: str(value)
            for key, value in (reader.metadata or {}).items()
            if key in ("/Producer", "/Creator")
        }
        fonts = set()
        for page in reader.pages:
            resources = page.get("/Resources") or {}
            font_dict = resources.get_object().get("/Font") if resources else None
            if font_dict:
                fonts.update(str(name) for name in font_dict.get_object().keys())
        metadata["n_fonts"] = len(fonts)
        return "\n".join(pages_text).strip(), len(reader.pages), metadata


def body_as_built(text: str) -> str | None:
    """Body column as kr_02 builds it, then hanja removal as kr_03."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) >= 3:
        body = "\n".join(lines[2:-1])
    elif lines:
        body = ""
    else:
        return None
    return re.sub(HANJA_REGEX_PATTERN, "", body)


def select_sample(analysis: pd.DataFrame, excluded: pd.DataFrame, seed: int) -> pd.DataFrame:
    random_state = np.random.RandomState(seed)
    picks = []
    for president in PRESIDENT_ORDER:
        rows = analysis[(analysis["대통령"] == president) & analysis["원문보기"].notna()]
        picks.append(rows.iloc[[random_state.randint(len(rows))]].assign(sample="retained"))
    ocr_failed = excluded[excluded["exclusion_reason"] == "ocr_error"]
    picks.append(
        ocr_failed.iloc[[random_state.randint(len(ocr_failed))]].assign(sample="excluded_ocr_error")
    )
    return pd.concat(picks, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf-dir", type=Path, required=True, help="where to save the PDFs (outside the package)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--sleep", type=float, default=5.0, help="seconds between requests")
    args = parser.parse_args()
    pdf_dir = args.pdf_dir.resolve()
    if PROJECT_DIR in pdf_dir.parents or pdf_dir == PROJECT_DIR:
        raise SystemExit("--pdf-dir must be outside the package (the PDFs are not shipped)")
    pdf_dir.mkdir(parents=True, exist_ok=True)

    analysis = pd.read_csv(ANALYSIS_PATH, encoding="utf-8")
    excluded = pd.read_csv(EXCLUDED_PATH, encoding="utf-8")
    sample = select_sample(analysis, excluded, args.seed)
    body_by_id = dict(zip(analysis["구분번호"], analysis["body_clean"]))

    rows = []
    downloads = 0
    for _, row in sample.iterrows():
        speech_id = int(row["구분번호"])
        if not (pdf_dir / f"{speech_id}.pdf").exists():
            if downloads:
                time.sleep(args.sleep)
            downloads += 1
        url = row["원문보기"]
        record = {
            "sample": row["sample"],
            "speech_id": speech_id,
            "president": row["대통령"],
            "year": row["연설연도"],
            "title": row["글제목"],
            "url": url,
        }
        pdf_path = pdf_dir / f"{speech_id}.pdf"
        if pdf_path.exists():
            pdf_bytes = pdf_path.read_bytes()
            record["downloaded"] = False
        else:
            try:
                response = requests.get(url, headers=HEADERS, timeout=60)
                record["http_status"] = response.status_code
                response.raise_for_status()
            except requests.RequestException as error:
                record["error"] = str(error)
                rows.append(record)
                print(f"{speech_id}: download failed ({error})", flush=True)
                continue
            pdf_bytes = response.content
            pdf_path.write_bytes(pdf_bytes)
            record["downloaded"] = True
        text, n_pages, metadata = text_layer(pdf_bytes)
        record.update(
            {
                "pdf_bytes": len(pdf_bytes),
                "pdf_sha256": hashlib.sha256(pdf_bytes).hexdigest(),
                "n_pages": n_pages,
                "n_fonts": metadata.get("n_fonts"),
                "producer": metadata.get("/Producer", ""),
                "creator": metadata.get("/Creator", ""),
                "text_layer_chars": len(text),
            }
        )
        rebuilt = body_as_built(text)
        shipped = body_by_id.get(speech_id)
        if rebuilt is not None and isinstance(shipped, str):
            record["rebuilt_body_chars"] = len(rebuilt)
            record["shipped_body_chars"] = len(shipped)
            record["identical_to_shipped_body_clean"] = rebuilt == shipped
            record["similarity_ratio"] = round(
                difflib.SequenceMatcher(None, rebuilt, shipped, autojunk=False).ratio(), 6
            )
        rows.append(record)
        print(
            f"{speech_id} {row['대통령']} {row['연설연도']} [{row['sample']}]: "
            f"pages={n_pages} fonts={metadata.get('n_fonts')} text_layer_chars={len(text)} "
            f"identical={record.get('identical_to_shipped_body_clean', 'n/a')}",
            flush=True,
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample", "speech_id", "president", "year", "title", "url", "downloaded",
        "http_status", "pdf_bytes", "pdf_sha256", "n_pages", "n_fonts", "producer", "creator",
        "text_layer_chars", "rebuilt_body_chars", "shipped_body_chars",
        "identical_to_shipped_body_clean", "similarity_ratio", "error",
    ]
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Output: {OUTPUT_PATH.relative_to(PROJECT_DIR)}", flush=True)


if __name__ == "__main__":
    main()
