"""Korean data, step 4 of 4: make the analysis data from the cleaned speech file.

Keeps the speeches of the post-democratization presidents (categ 1 =
conservative, 2 = progressive) and removes, as missing, those whose text
could not be obtained, using ``split_failed_extractions`` from
build/kr_03_preprocessing.py.  For the shipped data this removes 1,412 of
5,635 speeches: PDFs that store the text as images, from which no text was
obtained (1,392; reason ``ocr_error``), no link (16), HTTP error (1) and
empty body (3).  The English speech of
박근혜 (2014) is kept: its text was obtained, it only yields no Korean nouns.

The script writes exactly two files, both in ``--output-dir``
(default ``build/output/kr/``), and never writes into ``data/``:

    <output-dir>/K_presidential_speech_analysis.csv  retained speeches, columns
                                                     unchanged
    <output-dir>/K_presidential_speech_excluded.csv  removed speeches: 구분번호,
                                                     대통령, 글제목, 연설연도,
                                                     원문보기, exclusion_reason

It prints the SHA-256 of each file and whether it is identical to the file of
the same name shipped in ``data/``.  To use rebuilt files in the analysis,
copy them into ``data/`` by hand (see README.md).

Input (``--input``): the cleaned speech file with ``categ``; by default
``build/output/kr/K_presidential_speech_cleaned.csv`` made by kr_02 -> kr_03
-> kr_04.  The shipped ``data/K_presidential_speech_analysis.csv`` and
``data/K_presidential_speech_excluded.csv`` were made by this step from a
``K_presidential_speech_cleaned.csv`` made by kr_02 -> kr_03 -> kr_04 (SHA-256
e00e17af5f506050d1b2ef2994dd6d5a1b072d68056076a9ca438b3d3ab4468c; not
shipped).

Run from the package root after ``source env.sh``::

    .venv/bin/python build/kr_05_make_analysis_data.py \\
        [--input build/output/kr/K_presidential_speech_cleaned.csv] \\
        [--output-dir build/output/kr]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

BUILD_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # keep build/ free of __pycache__
sys.path.insert(0, str(BUILD_DIR))
from kr_03_preprocessing import (  # noqa: E402
    EXCLUSION_REASON_COLUMN,
    NEW_COLUMN,
    split_failed_extractions,
)

PROJECT_DIR = BUILD_DIR.parent
DATA_DIR = PROJECT_DIR / "data"
DEFAULT_INPUT = PROJECT_DIR / "build" / "output" / "kr" / "K_presidential_speech_cleaned.csv"
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "build" / "output" / "kr"
ANALYSIS_NAME = "K_presidential_speech_analysis.csv"
EXCLUDED_NAME = "K_presidential_speech_excluded.csv"
ANALYSIS_CATEGORIES = [1, 2]
EXCLUDED_COLUMNS = ["구분번호", "대통령", "글제목", "연설연도", "원문보기", EXCLUSION_REASON_COLUMN]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def shown(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_DIR))
    except ValueError:
        return str(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"cleaned speech file with categ (default: {shown(DEFAULT_INPUT)})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"directory for the two output files (default: {shown(DEFAULT_OUTPUT_DIR)}); "
        "data/ is not allowed",
    )
    args = parser.parse_args()
    input_path = args.input.resolve()
    output_dir = args.output_dir.resolve()
    if output_dir == DATA_DIR or DATA_DIR in output_dir.parents:
        raise SystemExit(
            "Refusing to write into data/: write the files elsewhere and copy them "
            "into data/ by hand if they should replace the shipped data (see README.md)."
        )
    if not input_path.exists():
        raise SystemExit(
            f"{shown(input_path)} not found. Rebuild it with build/kr_02_data_generation.py, "
            "kr_03_preprocessing.py and kr_04_label.py, or pass --input (see README.md)."
        )
    analysis_path = output_dir / ANALYSIS_NAME
    excluded_path = output_dir / EXCLUDED_NAME
    print(f"Input : {shown(input_path)}")
    print(f"Output: {shown(analysis_path)}")
    print(f"        {shown(excluded_path)}")

    frame = pd.read_csv(input_path, encoding="utf-8")
    target = frame[frame["categ"].isin(ANALYSIS_CATEGORIES)]
    kept, excluded = split_failed_extractions(target, column=NEW_COLUMN)
    if len(kept) + len(excluded) != len(target):
        raise RuntimeError("retained + excluded rows do not add up to the analysis target")

    output_dir.mkdir(parents=True, exist_ok=True)
    kept.to_csv(analysis_path, index=False, encoding="utf-8-sig")
    excluded[EXCLUDED_COLUMNS].to_csv(excluded_path, index=False, encoding="utf-8-sig")

    # The written file must give back exactly the retained rows.
    reread = pd.read_csv(analysis_path, encoding="utf-8")
    if not reread.equals(kept.reset_index(drop=True)):
        raise RuntimeError(f"{analysis_path.name} does not round-trip exactly")

    print(f"Analysis target (categ 1/2): {len(target):,}")
    print(f"Retained: {len(kept):,}  {kept['categ'].value_counts().sort_index().to_dict()}")
    print(f"Excluded: {len(excluded):,}  {excluded[EXCLUSION_REASON_COLUMN].value_counts().to_dict()}")
    for path in (analysis_path, excluded_path):
        digest = sha256_file(path)
        shipped = DATA_DIR / path.name
        same = shipped.exists() and sha256_file(shipped) == digest
        print(f"{digest}  {shown(path)}  (identical to data/{path.name}: {'yes' if same else 'no'})")


if __name__ == "__main__":
    main()
