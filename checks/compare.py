#!/usr/bin/env python3
"""Compare the numbers reproduced by this package with the numbers printed in the paper.

Inputs
  checks/expected_jp.csv, expected_cn.csv, expected_kr.csv
      One row per number. Columns: key, label, paper_location, paper (value
      printed in the paper; empty for reference values that the paper does not
      print), decimals (digits after the decimal point printed in the paper;
      empty for text), and optionally match_rule ("contains_all": every
      "|"-separated item printed in the paper must be among the reproduced
      items; otherwise the values must be equal).
  output/{jp,cn,kr}/key_values.csv
      Written by the analysis scripts. Columns: key, value (unrounded).

Output
  output/checks/comparison.csv and a summary on stdout.

Usage
  python checks/compare.py
"""
import csv
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("jp", "cn", "kr")


def parse_number(text):
    """Number printed in the paper ('53,146', '約0.167', '0.940', '−0.319'), or None for text."""
    cleaned = text.strip().replace(",", "").replace("−", "-").removeprefix("約")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def round_both_ways(value, decimals):
    """Value rounded half-up and half-even, since R and Python may round a tie differently."""
    exponent = Decimal(1).scaleb(-decimals)
    number = Decimal(repr(float(value)))
    return sorted({number.quantize(exponent, rounding=mode) for mode in (ROUND_HALF_UP, ROUND_HALF_EVEN)})


def compare(paper, reproduced, decimals, rule=""):
    """Return (reproduced value as the paper would print it, TRUE/FALSE/MISSING/NA)."""
    if reproduced is None:
        return "", "MISSING"
    if not paper.strip():
        return reproduced, "NA"
    if rule == "contains_all":
        missing = set(paper.split("|")) - set(reproduced.split("|"))
        return reproduced, "FALSE" if missing else "TRUE"
    target = parse_number(paper)
    if decimals.strip() and target is not None:
        try:
            candidates = round_both_ways(reproduced, int(decimals))
        except (InvalidOperation, ValueError):
            return reproduced, "FALSE"
        shown = f"{candidates[0]:,}" if int(decimals) == 0 else str(candidates[0])
        return shown, "TRUE" if target in candidates else "FALSE"
    return reproduced, "TRUE" if reproduced.strip() == paper.strip() else "FALSE"


def main():
    rows = []
    for lang in LANGUAGES:
        expected_path = ROOT / "checks" / f"expected_{lang}.csv"
        values_path = ROOT / "output" / lang / "key_values.csv"
        if not expected_path.exists():
            print(f"skip {lang}: {expected_path.relative_to(ROOT)} not found")
            continue
        values = {}
        if values_path.exists():
            with values_path.open(encoding="utf-8") as handle:
                values = {r["key"]: r["value"] for r in csv.DictReader(handle)}
        else:
            print(f"warning: {values_path.relative_to(ROOT)} not found (run the {lang} analysis first)")
        with expected_path.open(encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                shown, match = compare(r.get("paper") or "", values.get(r["key"]),
                                       r.get("decimals") or "", r.get("match_rule") or "")
                rows.append({
                    "key": r["key"],
                    "label": r["label"],
                    "paper_location": r["paper_location"],
                    "paper": r.get("paper", ""),
                    "reproduced": shown,
                    "reproduced_unrounded": values.get(r["key"], ""),
                    "match": match,
                })

    out_dir = ROOT / "output" / "checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "comparison.csv"
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["key"])
        writer.writeheader()
        writer.writerows(rows)

    checked = [r for r in rows if r["match"] != "NA"]
    failed = [r for r in checked if r["match"] != "TRUE"]
    print(f"{len(checked) - len(failed)}/{len(checked)} numbers match the paper "
          f"({out_path.relative_to(ROOT)})")
    for r in failed:
        print(f"  {r['match']:7s} {r['key']}: paper {r['paper']!r}, reproduced {r['reproduced']!r} "
              f"[{r['paper_location']}]")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
