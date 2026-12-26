#!/usr/bin/env python3
"""Korean analysis (Word2Vec + SVM): Section II.3, Figure 3(b) and Appendix 3.

Input: ``data/K_presidential_speech_analysis.csv``, the 4,223 speeches whose
text was obtained (made by build/kr_05_make_analysis_data.py from the 5,635
speeches of categ 1/2).  The removed speeches are listed in
``data/K_presidential_speech_excluded.csv``; their number by president and
year, before and after the removal, is written to
``output/kr/speech_counts_by_president_year.*``.

* All results go to ``output/kr/`` (existing files there are overwritten).
* Figure 3(a) is a conceptual diagram and is not drawn here; the plot of
  Figure 3(b) is drawn by ``save_bootstrap_plot``.
* The font used for Figure 3(b) is checked before the computation starts and
  recorded in ``environment.json``.
* ``environment.json`` records the JVM that JPype (KoNLPy) actually loads
  (it follows ``JAVA_HOME``), not the output of ``java -version``, which can
  be a different Java installation.
* Every Korean number reported in the paper is written, unrounded, to
  ``output/kr/key_values.csv`` (key definitions: ``checks/expected_kr.csv``).

The script fixes all random seeds, uses a single Word2Vec worker, records the
software environment, saves the trained model and intermediate data, and
repeats Word2Vec training once to verify exact vector equality.

Run from the package root after ``source env.sh``::

    .venv/bin/python kr/run_kr.py
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import platform
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import gensim
import jpype
import konlpy
import matplotlib
import numpy as np
import pandas as pd
import scipy
import sklearn
from gensim.models import Word2Vec
from konlpy.tag import Okt
from scipy.stats import spearmanr
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC

matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_DIR / "data" / "K_presidential_speech_analysis.csv"
EXCLUDED_PATH = PROJECT_DIR / "data" / "K_presidential_speech_excluded.csv"
OUTPUT_DIR = PROJECT_DIR / "output" / "kr"
FIGURE_FONT_FAMILY = "Noto Sans CJK JP"

RANDOM_SEED = 42
WORD2VEC_PARAMS = {
    "vector_size": 100,
    "alpha": 0.025,
    "window": 5,
    "min_count": 5,
    "sample": 0.001,
    "seed": RANDOM_SEED,
    "workers": 1,
    "min_alpha": 0.0001,
    "sg": 0,
    "hs": 0,
    "negative": 5,
    "ns_exponent": 0.75,
    "cbow_mean": 1,
    "epochs": 5,
    "sorted_vocab": 1,
    "batch_words": 10000,
    "shrink_windows": True,
}
COUNT_THRESHOLD = 10
RATIO_THRESHOLDS = [2, 3, 4, 5]
BASE_RATIO_THRESHOLD = 3
ENTROPY_THRESHOLDS = [0.3, 0.5, 0.7]
BASE_ENTROPY_THRESHOLD = 0.5
MIN_DECADE_SPAN = 2
N_BOOTSTRAP = 1000
REQUIRED_ENVIRONMENT = {
    "PYTHONHASHSEED": "0",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
}

PRESIDENT_ORDER = [
    "노태우",
    "김영삼",
    "김대중",
    "노무현",
    "이명박",
    "박근혜",
    "문재인",
]
PRESIDENT_JA = {
    "노태우": "盧泰愚",
    "김영삼": "金泳三",
    "김대중": "金大中",
    "노무현": "盧武鉉",
    "이명박": "李明博",
    "박근혜": "朴槿恵",
    "문재인": "文在寅",
}
START_YEARS = {
    "노태우": 1988,
    "김영삼": 1993,
    "김대중": 1998,
    "노무현": 2003,
    "이명박": 2008,
    "박근혜": 2013,
    "문재인": 2017,
}
CATEGORIES = {
    "노태우": "保守",
    "김영삼": "保守",
    "김대중": "進歩",
    "노무현": "進歩",
    "이명박": "保守",
    "박근혜": "保守",
    "문재인": "進歩",
}
# Used only to name the keys of output/kr/key_values.csv.
PRESIDENT_KEY = {
    "노태우": "roh_tae_woo",
    "김영삼": "kim_young_sam",
    "김대중": "kim_dae_jung",
    "노무현": "roh_moo_hyun",
    "이명박": "lee_myung_bak",
    "박근혜": "park_geun_hye",
    "문재인": "moon_jae_in",
}
# Word pairs whose cosine similarity is quoted in Section II.3.
SIMILARITY_KEYS = [
    ("kr.sim_economy_recovery", "경제", "회복"),
    ("kr.sim_economy_recession", "경제", "침체"),
    ("kr.sim_economy_economic_policy", "경제", "경제정책"),
    ("kr.sim_security_posture", "안보", "태세"),
    ("kr.sim_security_defense_capability", "안보", "국방력"),
    ("kr.sim_security_defense", "안보", "방위"),
    ("kr.sim_unification_peaceful_unification", "통일", "평화통일"),
    ("kr.sim_unification_inter_korean_unification", "통일", "남북통일"),
]
# Time-specific words quoted as examples in Section II.3.
TIME_WORD_EXAMPLES = ["방역", "백신", "소련", "마스크", "바이든"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def normalize_year(value):
    try:
        year = int(value)
        if year > 2025:
            return int(str(year)[:4])
        return year
    except (TypeError, ValueError):
        return np.nan


def normalized_entropy(counts_by_year: Counter) -> float:
    values = np.array(list(counts_by_year.values()), dtype=float)
    if len(values) <= 1 or values.sum() == 0:
        return 0.0
    probabilities = values / values.sum()
    return float(
        -(probabilities * np.log(probabilities)).sum() / np.log(len(values))
    )


def build_word2vec(sentences: list[list[str]]) -> Word2Vec:
    return Word2Vec(sentences=sentences, **WORD2VEC_PARAMS)


def time_filter(word_stats: pd.DataFrame, threshold: float) -> set[str]:
    selected = word_stats[
        (word_stats["entropy"] < threshold)
        | (word_stats["n_decades"] < MIN_DECADE_SPAN)
    ]
    return set(selected["word"])


def select_labeled_words(
    vocabulary: list[str],
    conservative_counts: Counter,
    progressive_counts: Counter,
    excluded_words: set[str],
    ratio_threshold: float,
) -> list[tuple[str, int, int, int, float]]:
    labeled = []
    for word in vocabulary:
        if word in excluded_words:
            continue
        conservative = conservative_counts.get(word, 0)
        progressive = progressive_counts.get(word, 0)
        if (
            conservative > COUNT_THRESHOLD
            and progressive > 0
            and conservative / progressive > ratio_threshold
        ):
            labeled.append(
                (word, 1, conservative, progressive, conservative / progressive)
            )
        elif (
            progressive > COUNT_THRESHOLD
            and conservative > 0
            and progressive / conservative > ratio_threshold
        ):
            labeled.append(
                (word, 2, conservative, progressive, progressive / conservative)
            )
    return labeled


def labeled_arrays(
    model: Word2Vec, labeled: list[tuple[str, int, int, int, float]]
) -> tuple[np.ndarray, np.ndarray]:
    x = np.array([model.wv[word] for word, *_ in labeled])
    y = np.array([label for _, label, *_ in labeled])
    return x, y


def fit_svm(x: np.ndarray, y: np.ndarray) -> SVC:
    classifier = SVC(kernel="linear", C=1.0, random_state=RANDOM_SEED)
    classifier.fit(x, y)
    return classifier


def president_scores(
    classifier: SVC,
    model: Word2Vec,
    president_counts: dict[str, Counter],
    excluded_words: set[str],
) -> dict[str, float]:
    decision_values = classifier.decision_function(model.wv.vectors)
    decision_by_word = dict(zip(model.wv.index_to_key, decision_values))
    output = {}
    for president in PRESIDENT_ORDER:
        numerator = 0.0
        denominator = 0.0
        for word, count in president_counts[president].items():
            if word in excluded_words or word not in decision_by_word:
                continue
            weight = float(np.log1p(count))
            numerator += weight * float(decision_by_word[word])
            denominator += weight
        output[president] = numerator / denominator
    return output


def analyze_condition(
    model: Word2Vec,
    vocabulary: list[str],
    conservative_counts: Counter,
    progressive_counts: Counter,
    president_counts: dict[str, Counter],
    excluded_words: set[str],
    ratio_threshold: float,
):
    labeled = select_labeled_words(
        vocabulary,
        conservative_counts,
        progressive_counts,
        excluded_words,
        ratio_threshold,
    )
    x, y = labeled_arrays(model, labeled)
    classifier = fit_svm(x, y)
    scores = president_scores(classifier, model, president_counts, excluded_words)
    return labeled, x, y, classifier, scores


def save_labeled_words(
    path: Path, labeled: list[tuple[str, int, int, int, float]]
) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["word", "label", "conservative_count", "progressive_count", "ratio"]
        )
        for word, label, conservative, progressive, ratio in labeled:
            writer.writerow(
                [
                    word,
                    "conservative" if label == 1 else "progressive",
                    conservative,
                    progressive,
                    f"{ratio:.12f}",
                ]
            )


def pairwise_spearman(
    condition_scores: dict[str, dict[str, float]],
) -> pd.DataFrame:
    rows = []
    names = list(condition_scores)
    for index, first in enumerate(names):
        for second in names[index + 1 :]:
            first_values = [condition_scores[first][p] for p in PRESIDENT_ORDER]
            second_values = [condition_scores[second][p] for p in PRESIDENT_ORDER]
            rho, p_value = spearmanr(first_values, second_values)
            rows.append(
                {
                    "condition_1": first,
                    "condition_2": second,
                    "spearman_rho": float(rho),
                    "p_value": float(p_value),
                }
            )
    return pd.DataFrame(rows)


EXCLUSION_REASON_ORDER = ["ocr_error", "no_link", "http_error", "empty_body"]


def save_speech_count_tables(frame: pd.DataFrame, excluded: pd.DataFrame) -> None:
    """Speeches by president and year before and after removing failed texts."""
    excluded = excluded.copy()
    excluded["year_norm"] = excluded["연설연도"].map(normalize_year)
    reasons = [r for r in EXCLUSION_REASON_ORDER if r in set(excluded["exclusion_reason"])]
    reasons += sorted(set(excluded["exclusion_reason"]) - set(reasons))
    after = frame.groupby(["대통령", "year_norm"]).size()
    removed = excluded.groupby(["대통령", "year_norm", "exclusion_reason"]).size()
    rows = []
    for president in PRESIDENT_ORDER:
        years = sorted(
            set(frame.loc[frame["대통령"] == president, "year_norm"])
            | set(excluded.loc[excluded["대통령"] == president, "year_norm"])
        )
        for year in years:
            n_after = int(after.get((president, year), 0))
            by_reason = {
                reason: int(removed.get((president, year, reason), 0)) for reason in reasons
            }
            n_excluded = sum(by_reason.values())
            rows.append(
                {
                    "president": president,
                    "president_ja": PRESIDENT_JA[president],
                    "category": CATEGORIES[president],
                    "year": int(year),
                    "n_before": n_after + n_excluded,
                    "n_excluded": n_excluded,
                    **{f"n_excluded_{reason}": count for reason, count in by_reason.items()},
                    "n_after": n_after,
                }
            )
    table = pd.DataFrame(rows)
    table.to_csv(
        OUTPUT_DIR / "speech_counts_by_president_year.csv", index=False, encoding="utf-8"
    )
    totals = (
        table.groupby(["president", "president_ja", "category"], sort=False)[
            ["n_before", "n_excluded", *[f"n_excluded_{r}" for r in reasons], "n_after"]
        ]
        .sum()
        .reset_index()
    )
    totals["share_retained"] = totals["n_after"] / totals["n_before"]
    totals["years_without_speeches_after"] = [
        ";".join(
            str(year)
            for year in table.loc[
                (table["president"] == president) & (table["n_after"] == 0), "year"
            ]
        )
        for president in totals["president"]
    ]
    totals.to_csv(OUTPUT_DIR / "speech_counts_by_president.csv", index=False, encoding="utf-8")

    years = sorted(table["year"].unique())
    lines = [
        "# Speeches by president and year: after / before removing failed texts",
        "",
        "Each cell is `after / before` (number of speeches in the analysis data / "
        "number of categ 1-2 speeches before removing the speeches whose text "
        "could not be obtained). Blank: no speech in the source list.",
        "",
        "| Year | " + " | ".join(PRESIDENT_JA[p] for p in PRESIDENT_ORDER) + " |",
        "|---:|" + "---:|" * len(PRESIDENT_ORDER),
    ]
    cells = table.set_index(["president", "year"])
    for year in years:
        row = []
        for president in PRESIDENT_ORDER:
            if (president, year) in cells.index:
                cell = cells.loc[(president, year)]
                row.append(f"{int(cell['n_after'])} / {int(cell['n_before'])}")
            else:
                row.append("")
        lines.append(f"| {year} | " + " | ".join(row) + " |")
    total_row = []
    for president in PRESIDENT_ORDER:
        cell = totals.loc[totals["president"] == president].iloc[0]
        total_row.append(f"**{int(cell['n_after'])} / {int(cell['n_before'])}**")
    lines.append("| **Total** | " + " | ".join(total_row) + " |")
    lines += [
        "",
        f"Total: {int(table['n_after'].sum()):,} / {int(table['n_before'].sum()):,} "
        f"(removed {int(table['n_excluded'].sum()):,}: "
        + ", ".join(
            f"{reason} {int(table[f'n_excluded_{reason}'].sum()):,}" for reason in reasons
        )
        + ").",
    ]
    (OUTPUT_DIR / "speech_counts_by_president_year.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def jvm_record() -> dict:
    """The JVM that JPype started for KoNLPy (call after ``Okt()``).

    KoNLPy starts the JVM given by ``jpype.getDefaultJVMPath()``, which follows
    ``JAVA_HOME``; this can differ from the ``java`` found on ``PATH``.
    """
    system = jpype.JClass("java.lang.System")
    return {
        "JAVA_HOME": os.environ.get("JAVA_HOME"),
        "jpype_default_jvm_path": jpype.getDefaultJVMPath(),
        "jvm_started": bool(jpype.isJVMStarted()),
        "java.version": str(system.getProperty("java.version")),
        "java.vm.name": str(system.getProperty("java.vm.name")),
        "java.vm.version": str(system.getProperty("java.vm.version")),
        "java.vendor": str(system.getProperty("java.vendor")),
        "java.home": str(system.getProperty("java.home")),
    }


def font_properties():
    path = fm.findfont("Noto Sans CJK JP")
    return fm.FontProperties(fname=path), fm.FontProperties(fname=path, weight="bold")


def figure_font_record() -> dict:
    """Fail early if the Figure 3(b) font is missing; return what is used."""
    try:
        path = fm.findfont(FIGURE_FONT_FAMILY, fallback_to_default=False)
    except ValueError as error:
        raise RuntimeError(
            f"Font '{FIGURE_FONT_FAMILY}' (needed for Figure 3(b)) was not found "
            "by matplotlib. On Ubuntu install it with `sudo apt install "
            "fonts-noto-cjk` and remove the matplotlib font cache."
        ) from error
    return {
        "requested_family": FIGURE_FONT_FAMILY,
        "resolved_name": fm.FontProperties(fname=path).get_name(),
        "resolved_path": path,
        "sha256": sha256_file(Path(path)),
    }


def save_bootstrap_plot(summary: pd.DataFrame, output_path: Path) -> None:
    font, _ = font_properties()
    figure, axis = plt.subplots(figsize=(14, 6))
    x_positions = np.arange(len(PRESIDENT_ORDER))
    for index, president in enumerate(PRESIDENT_ORDER):
        row = summary.loc[summary["president"] == president].iloc[0]
        mean = row["bootstrap_mean"]
        lower = row["lower_2_5"]
        upper = row["upper_97_5"]
        marker = "s" if CATEGORIES[president] == "保守" else "o"
        face = "black" if CATEGORIES[president] == "保守" else "white"
        axis.errorbar(
            index,
            mean,
            yerr=[[mean - lower], [upper - mean]],
            fmt="none",
            ecolor="black",
            capsize=4,
            capthick=1.5,
            elinewidth=1.5,
            zorder=4,
        )
        axis.scatter(
            index,
            mean,
            marker=marker,
            facecolors=face,
            edgecolors="black",
            s=180,
            zorder=5,
            linewidth=1.5,
        )
    axis.scatter([], [], marker="s", facecolors="black", edgecolors="black", s=180, label="保守勢力")
    axis.scatter([], [], marker="o", facecolors="white", edgecolors="black", s=180, label="進歩勢力")
    axis.axhline(0, color="gray", linestyle="--", linewidth=1, alpha=0.7)
    labels = [f"{PRESIDENT_JA[p]}\n({START_YEARS[p]})" for p in PRESIDENT_ORDER]
    axis.set_xticks(x_positions)
    axis.set_xticklabels(labels, fontproperties=font, fontsize=11)
    axis.set_xlabel("大統領（就任年）", fontproperties=font, fontsize=13)
    axis.set_ylabel(
        "演説語彙スコア\n← 保守ラベル側　　　進歩ラベル側 →",
        fontproperties=font,
        fontsize=12,
    )
    axis.legend(prop=font, fontsize=12)
    for label in axis.get_yticklabels():
        label.set_fontproperties(font)
    figure.tight_layout()
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def collect_key_values(
    *,
    frame: pd.DataFrame,
    vocabulary: list[str],
    model: Word2Vec,
    determinism: dict,
    base_filter: set[str],
    frequency_frame: pd.DataFrame,
    frequency_rho: pd.DataFrame,
    frequency_scores: dict[str, dict[str, float]],
    entropy_rho: pd.DataFrame,
    classifier_base: SVC,
    splitter: StratifiedKFold,
    y_base: np.ndarray,
    cv_summary: dict,
    bootstrap_frame: pd.DataFrame,
    bootstrap_summary: pd.DataFrame,
    similarity_rows: list[dict],
) -> list[tuple[str, object]]:
    """Every Korean number reported in the paper, unrounded (see checks/expected_kr.csv)."""
    rows: list[tuple[str, object]] = []

    def add(key: str, value) -> None:
        rows.append((key, value))

    # Data (Section II.3, Figure 3(a)).
    add("kr.n_speeches_conservative", int((frame["categ"] == 1).sum()))
    add("kr.n_speeches_progressive", int((frame["categ"] == 2).sum()))
    add("kr.n_speeches_total", int(len(frame)))
    add(
        "kr.min_noun_length",
        int(min(len(token) for tokens in frame["tokens"] for token in tokens)),
    )

    # Word2Vec (Section II.3).
    add("kr.vocab_size", int(len(vocabulary)))
    for name in ["vector_size", "window", "min_count", "seed", "workers", "sg"]:
        add(f"kr.w2v_{name}", int(model_parameter(model, name)))
    add(
        "kr.w2v_repeat_identical",
        "一致"
        if determinism["vocabulary_identical"] and determinism["vectors_array_equal"]
        else "不一致",
    )
    listed = {
        (row["target"], row["neighbor"]): float(row["similarity"])
        for row in similarity_rows
    }
    for key, target, neighbor in SIMILARITY_KEYS:
        value = listed.get((target, neighbor))
        if value is None:
            value = (
                float(model.wv.similarity(target, neighbor))
                if neighbor in model.wv.key_to_index
                else "NA"
            )
        add(key, value)

    # Time words (Section II.3, Figure 3).
    add("kr.entropy_threshold_base", float(BASE_ENTROPY_THRESHOLD))
    add("kr.n_time_words", int(len(base_filter)))
    add("kr.time_words_pct", 100.0 * len(base_filter) / len(vocabulary))
    add(
        "kr.time_word_examples",
        ";".join(word for word in TIME_WORD_EXAMPLES if word in base_filter),
    )

    # Weak labels (Section II.3, Appendix 3).
    base_row = frequency_frame.loc[
        frequency_frame["ratio_threshold"] == BASE_RATIO_THRESHOLD
    ].iloc[0]
    add("kr.label_min_count", int(COUNT_THRESHOLD + 1))
    add("kr.label_ratio_base", int(BASE_RATIO_THRESHOLD))
    add("kr.n_labeled", int(base_row["n_labeled"]))
    add("kr.n_labeled_conservative", int(base_row["n_conservative"]))
    add("kr.n_labeled_progressive", int(base_row["n_progressive"]))

    # SVM and cross-validation (Section II.3, Appendix 3).
    add("kr.svm_c", float(classifier_base.C))
    add("kr.cv_n_splits", int(splitter.n_splits))
    add("kr.cv_random_state", int(splitter.random_state))
    add("kr.cv_accuracy_mean", float(cv_summary["accuracy_mean"]))
    add("kr.cv_accuracy_sd", float(cv_summary["accuracy_std_population"]))
    add("kr.cv_weighted_f1_mean", float(cv_summary["weighted_f1_mean"]))
    add("kr.cv_weighted_f1_sd", float(cv_summary["weighted_f1_std_population"]))
    add("kr.majority_accuracy", float(cv_summary["majority_accuracy"]))
    add("kr.random_baseline_accuracy", 1.0 / len(np.unique(y_base)))
    add("kr.cv_misclassified_pct", 100.0 * (1.0 - cv_summary["accuracy_mean"]))

    # President scores and training-vocabulary resampling intervals
    # (Section II.3, Figure 3(b)).
    add("kr.n_bootstrap", int(len(bootstrap_frame)))
    summary = bootstrap_summary.set_index("president")
    means = summary["bootstrap_mean"].to_dict()
    lowers = summary["lower_2_5"].to_dict()
    uppers = summary["upper_97_5"].to_dict()
    add("kr.highest_mean_score", PRESIDENT_JA[max(means, key=means.get)])
    add("kr.lowest_mean_score", PRESIDENT_JA[min(means, key=means.get)])
    add(
        "kr.n_presidents_negative_mean",
        int(sum(1 for president in PRESIDENT_ORDER if means[president] < 0)),
    )
    crossing = [
        PRESIDENT_JA[president]
        for president in PRESIDENT_ORDER
        if lowers[president] <= 0 <= uppers[president]
    ]
    add("kr.intervals_crossing_zero", ";".join(crossing) if crossing else "なし")
    overlap = max(lowers["문재인"], lowers["김대중"]) <= min(
        uppers["문재인"], uppers["김대중"]
    )
    add("kr.moon_kdj_intervals_overlap", "重なった" if overlap else "重ならなかった")
    for president in PRESIDENT_ORDER:
        name = PRESIDENT_KEY[president]
        add(f"kr.fig3b_mean_{name}", float(means[president]))
        add(f"kr.fig3b_lower_{name}", float(lowers[president]))
        add(f"kr.fig3b_upper_{name}", float(uppers[president]))

    # Sensitivity analyses (Section II.3, Appendix 3).
    for threshold in RATIO_THRESHOLDS:
        row = frequency_frame.loc[frequency_frame["ratio_threshold"] == threshold].iloc[0]
        add(f"kr.n_labeled_ratio_{threshold}", int(row["n_labeled"]))
    add("kr.ratio_rho_min", float(frequency_rho["spearman_rho"].min()))
    add("kr.ratio_rho_max", float(frequency_rho["spearman_rho"].max()))
    highest = {max(scores, key=scores.get) for scores in frequency_scores.values()}
    lowest = {min(scores, key=scores.get) for scores in frequency_scores.values()}
    add(
        "kr.ratio_highest_all_conditions",
        PRESIDENT_JA[next(iter(highest))] if len(highest) == 1 else "不一致",
    )
    add(
        "kr.ratio_lowest_all_conditions",
        PRESIDENT_JA[next(iter(lowest))] if len(lowest) == 1 else "不一致",
    )
    add("kr.entropy_rho_min", float(entropy_rho["spearman_rho"].min()))
    add("kr.entropy_rho_max", float(entropy_rho["spearman_rho"].max()))
    return rows


def exclusion_key_values(
    frame: pd.DataFrame, excluded: pd.DataFrame
) -> list[tuple[str, object]]:
    """Numbers on the speeches removed because their text could not be obtained."""
    years_after = frame["year_norm"]
    years_excluded = excluded["연설연도"].map(normalize_year)
    rows: list[tuple[str, object]] = [
        ("kr.n_speeches_before_exclusion", int(len(frame) + len(excluded))),
        ("kr.n_speeches_excluded", int(len(excluded))),
    ]
    for reason in EXCLUSION_REASON_ORDER:
        rows.append(
            (f"kr.n_excluded_{reason}", int((excluded["exclusion_reason"] == reason).sum()))
        )

    def count(president, years=None, include_excluded=False):
        mask = frame["대통령"] == president
        if years is not None:
            mask &= years_after.isin(years)
        n = int(mask.sum())
        if include_excluded:
            mask_excluded = excluded["대통령"] == president
            if years is not None:
                mask_excluded &= years_excluded.isin(years)
            n += int(mask_excluded.sum())
        return n

    for president, label in [("김대중", "kim_dae_jung"), ("이명박", "lee_myung_bak")]:
        rows.append((f"kr.n_speeches_{label}_before", count(president, include_excluded=True)))
        rows.append((f"kr.n_speeches_{label}", count(president)))
    rows.append(("kr.n_speeches_kim_dae_jung_2002", count("김대중", [2002])))
    rows.append(("kr.n_speeches_kim_dae_jung_1998_1999", count("김대중", [1998, 1999])))
    rows.append(
        (
            "kr.n_speeches_kim_dae_jung_1998_1999_before",
            count("김대중", [1998, 1999], include_excluded=True),
        )
    )
    rows.append(("kr.n_speeches_lee_myung_bak_2008", count("이명박", [2008])))
    rows.append(("kr.n_speeches_roh_tae_woo_1992", count("노태우", [1992])))
    rows.append(
        ("kr.n_speeches_roh_tae_woo_1992_before", count("노태우", [1992], include_excluded=True))
    )
    return rows


def text_key_values(
    bootstrap_summary: pd.DataFrame, entropy_scores: dict[str, dict[str, float]]
) -> list[tuple[str, object]]:
    """Numbers quoted in the text: 朴槿恵's upper limit and the entropy-threshold rank swap."""
    upper = bootstrap_summary.set_index("president")["upper_97_5"]
    ranks = [
        {
            president: position
            for position, president in enumerate(
                sorted(PRESIDENT_ORDER, key=scores.get, reverse=True)
            )
        }
        for scores in entropy_scores.values()
    ]
    swapped = [
        PRESIDENT_JA[president]
        for president in PRESIDENT_ORDER
        if len({rank[president] for rank in ranks}) > 1
    ]
    if not swapped:
        swapped_text = "なし"
    elif len(swapped) == 1:
        swapped_text = swapped[0]
    else:
        swapped_text = "、".join(swapped[:-1]) + "と" + swapped[-1]
    return [
        # Same value as kr.fig3b_upper_park_geun_hye; the text prints 4 decimals.
        ("kr.text_upper_park_geun_hye", float(upper["박근혜"])),
        # Presidents whose rank differs among the entropy thresholds 0.3/0.5/0.7.
        ("kr.entropy_rank_swapped_presidents", swapped_text),
    ]


def model_parameter(model: Word2Vec, name: str):
    values = {
        "vector_size": model.vector_size,
        "window": model.window,
        "min_count": model.min_count,
        "seed": model.seed,
        "workers": model.workers,
        "sg": model.sg,
    }
    return values[name]


def write_key_values(path: Path, rows: list[tuple[str, object]]) -> None:
    keys = [key for key, _ in rows]
    duplicated = sorted({key for key in keys if keys.count(key) > 1})
    if duplicated:
        raise RuntimeError(f"Duplicated key-value keys: {duplicated}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["key", "value"])
        for key, value in rows:
            if isinstance(value, (float, np.floating)):
                value = repr(float(value))
            elif isinstance(value, (int, np.integer)):
                value = str(int(value))
            writer.writerow([key, value])


def main() -> None:
    unexpected_environment = {
        name: os.environ.get(name)
        for name, expected in REQUIRED_ENVIRONMENT.items()
        if os.environ.get(name) != expected
    }
    if unexpected_environment:
        raise RuntimeError(
            "Deterministic environment variables are not fixed as required: "
            f"{unexpected_environment}; expected {REQUIRED_ENVIRONMENT}"
        )
    figure_font = figure_font_record()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)

    print("[1/12] Recording environment and loading data", flush=True)
    environment = {
        "run_started": datetime.now().astimezone().isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "omp_num_threads": os.environ.get("OMP_NUM_THREADS"),
        "openblas_num_threads": os.environ.get("OPENBLAS_NUM_THREADS"),
        "mkl_num_threads": os.environ.get("MKL_NUM_THREADS"),
        "numexpr_num_threads": os.environ.get("NUMEXPR_NUM_THREADS"),
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "gensim": gensim.__version__,
        "scikit_learn": sklearn.__version__,
        "konlpy": konlpy.__version__,
        "jpype": jpype.__version__,
        "data_path": str(DATA_PATH.relative_to(PROJECT_DIR)),
        "data_sha256": sha256_file(DATA_PATH),
        "excluded_data_path": str(EXCLUDED_PATH.relative_to(PROJECT_DIR)),
        "excluded_data_sha256": sha256_file(EXCLUDED_PATH),
        "script_path": str(Path(__file__).resolve().relative_to(PROJECT_DIR)),
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "word2vec_parameters": WORD2VEC_PARAMS,
        "svm_parameters": {"kernel": "linear", "C": 1.0, "random_state": 42},
        "figure_font": figure_font,
    }
    (OUTPUT_DIR / "environment.json").write_text(
        json.dumps(environment, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    frame = pd.read_csv(DATA_PATH, encoding="utf-8")
    frame = frame[frame["categ"].isin([1, 2])].copy()
    frame["year_norm"] = frame["연설연도"].map(normalize_year)
    frame["source_row"] = frame.index
    excluded_speeches = pd.read_csv(EXCLUDED_PATH, encoding="utf-8")
    save_speech_count_tables(frame, excluded_speeches)

    print(f"[2/12] Tokenizing {len(frame):,} speeches with Okt", flush=True)
    okt = Okt()
    environment["java"] = jvm_record()
    (OUTPUT_DIR / "environment.json").write_text(
        json.dumps(environment, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    frame["tokens"] = frame["body_clean"].astype(str).map(
        lambda text: [token for token in okt.nouns(text) if len(token) > 1]
    )
    with gzip.open(OUTPUT_DIR / "tokenized_speeches.jsonl.gz", "wt", encoding="utf-8") as handle:
        for _, row in frame.iterrows():
            handle.write(
                json.dumps(
                    {
                        "source_row": int(row["source_row"]),
                        "president": row["대통령"],
                        "category": int(row["categ"]),
                        "year": None if pd.isna(row["year_norm"]) else int(row["year_norm"]),
                        "tokens": row["tokens"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    conservative_sentences = frame.loc[frame["categ"] == 1, "tokens"].tolist()
    progressive_sentences = frame.loc[frame["categ"] == 2, "tokens"].tolist()
    sentences = conservative_sentences + progressive_sentences
    conservative_counts = Counter(token for sentence in conservative_sentences for token in sentence)
    progressive_counts = Counter(token for sentence in progressive_sentences for token in sentence)
    president_counts = {
        president: Counter(
            token
            for sentence in frame.loc[frame["대통령"] == president, "tokens"]
            for token in sentence
        )
        for president in PRESIDENT_ORDER
    }

    print("[3/12] Training deterministic Word2Vec model (workers=1)", flush=True)
    model = build_word2vec(sentences)
    vocabulary = model.wv.index_to_key
    model.save(str(OUTPUT_DIR / "word2vec_workers1_seed42.model"))
    vector_hash = sha256_bytes(model.wv.vectors.tobytes(order="C"))
    vocabulary_hash = sha256_bytes("\n".join(vocabulary).encode("utf-8"))

    print("[4/12] Repeating Word2Vec training for exact determinism check", flush=True)
    repeated_model = build_word2vec(sentences)
    repeated_vector_hash = sha256_bytes(repeated_model.wv.vectors.tobytes(order="C"))
    determinism = {
        "vocabulary_identical": vocabulary == repeated_model.wv.index_to_key,
        "vectors_array_equal": bool(np.array_equal(model.wv.vectors, repeated_model.wv.vectors)),
        "maximum_absolute_vector_difference": float(
            np.max(np.abs(model.wv.vectors - repeated_model.wv.vectors))
        ),
        "primary_vector_sha256": vector_hash,
        "repeat_vector_sha256": repeated_vector_hash,
        "vocabulary_sha256": vocabulary_hash,
    }
    (OUTPUT_DIR / "determinism_check.json").write_text(
        json.dumps(determinism, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not determinism["vocabulary_identical"] or not determinism["vectors_array_equal"]:
        raise RuntimeError("workers=1 determinism check failed; refusing to continue")
    del repeated_model

    print("[5/12] Computing time-word statistics", flush=True)
    vocabulary_set = set(vocabulary)
    word_year_counts = defaultdict(Counter)
    for _, row in frame.iterrows():
        if pd.isna(row["year_norm"]):
            continue
        year = int(row["year_norm"])
        for token in row["tokens"]:
            if token in vocabulary_set:
                word_year_counts[token][year] += 1
    word_stat_rows = []
    for word in vocabulary:
        counts = word_year_counts.get(word, Counter())
        years = sorted(counts)
        decades = {(year // 10) * 10 for year in years}
        word_stat_rows.append(
            {
                "word": word,
                "total_count": int(sum(counts.values())),
                "n_years": len(years),
                "n_decades": len(decades),
                "entropy": normalized_entropy(counts),
                "first_year": min(years) if years else np.nan,
                "last_year": max(years) if years else np.nan,
            }
        )
    word_stats = pd.DataFrame(word_stat_rows)
    word_stats.to_csv(OUTPUT_DIR / "time_word_statistics.csv", index=False, encoding="utf-8")

    print("[6/12] Running frequency-ratio sensitivity analysis", flush=True)
    base_filter = time_filter(word_stats, BASE_ENTROPY_THRESHOLD)
    frequency_scores = {}
    frequency_rows = []
    base_objects = None
    for threshold in RATIO_THRESHOLDS:
        labeled, x, y, classifier, scores = analyze_condition(
            model,
            vocabulary,
            conservative_counts,
            progressive_counts,
            president_counts,
            base_filter,
            threshold,
        )
        save_labeled_words(OUTPUT_DIR / f"labeled_words_ratio_{threshold}.csv", labeled)
        condition = f"ratio_{threshold}"
        frequency_scores[condition] = scores
        frequency_rows.append(
            {
                "condition": condition,
                "ratio_threshold": threshold,
                "n_labeled": len(labeled),
                "n_conservative": int((y == 1).sum()),
                "n_progressive": int((y == 2).sum()),
                **{PRESIDENT_JA[p]: scores[p] for p in PRESIDENT_ORDER},
            }
        )
        if threshold == BASE_RATIO_THRESHOLD:
            base_objects = (labeled, x, y, classifier, scores)
    frequency_frame = pd.DataFrame(frequency_rows)
    frequency_frame.to_csv(OUTPUT_DIR / "frequency_threshold_results.csv", index=False, encoding="utf-8")
    frequency_rho = pairwise_spearman(frequency_scores)
    frequency_rho.to_csv(OUTPUT_DIR / "frequency_threshold_spearman.csv", index=False, encoding="utf-8")

    print("[7/12] Running entropy-threshold sensitivity analysis", flush=True)
    entropy_scores = {}
    entropy_rows = []
    entropy_conditions = [
        (f"entropy_{threshold:.1f}", time_filter(word_stats, threshold))
        for threshold in ENTROPY_THRESHOLDS
    ]
    for condition, excluded in entropy_conditions:
        labeled, x, y, classifier, scores = analyze_condition(
            model,
            vocabulary,
            conservative_counts,
            progressive_counts,
            president_counts,
            excluded,
            BASE_RATIO_THRESHOLD,
        )
        entropy_scores[condition] = scores
        entropy_rows.append(
            {
                "condition": condition,
                "n_removed": len(excluded),
                "n_labeled": len(labeled),
                "n_conservative": int((y == 1).sum()),
                "n_progressive": int((y == 2).sum()),
                **{PRESIDENT_JA[p]: scores[p] for p in PRESIDENT_ORDER},
            }
        )
    entropy_frame = pd.DataFrame(entropy_rows)
    entropy_frame.to_csv(OUTPUT_DIR / "entropy_threshold_results.csv", index=False, encoding="utf-8")
    entropy_rho = pairwise_spearman(entropy_scores)
    entropy_rho.to_csv(OUTPUT_DIR / "entropy_threshold_spearman.csv", index=False, encoding="utf-8")

    print("[8/12] Computing stratified five-fold cross-validation", flush=True)
    labeled, x_base, y_base, classifier_base, full_scores = base_objects
    splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    fold_rows = []
    for fold, (train, test) in enumerate(splitter.split(x_base, y_base), start=1):
        classifier = fit_svm(x_base[train], y_base[train])
        prediction = classifier.predict(x_base[test])
        fold_rows.append(
            {
                "fold": fold,
                "n_train": len(train),
                "n_test": len(test),
                "accuracy": accuracy_score(y_base[test], prediction),
                "weighted_f1": f1_score(y_base[test], prediction, average="weighted"),
            }
        )
    fold_frame = pd.DataFrame(fold_rows)
    fold_frame.to_csv(OUTPUT_DIR / "cv_fold_metrics.csv", index=False, encoding="utf-8")
    majority_accuracy = float(max((y_base == 1).sum(), (y_base == 2).sum()) / len(y_base))
    cv_summary = {
        "accuracy_mean": float(fold_frame["accuracy"].mean()),
        "accuracy_std_population": float(fold_frame["accuracy"].std(ddof=0)),
        "weighted_f1_mean": float(fold_frame["weighted_f1"].mean()),
        "weighted_f1_std_population": float(fold_frame["weighted_f1"].std(ddof=0)),
        "majority_accuracy": majority_accuracy,
    }
    (OUTPUT_DIR / "cv_summary.json").write_text(
        json.dumps(cv_summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("[9/12] Computing 1,000 training-vocabulary bootstrap replicates", flush=True)
    random_state = np.random.RandomState(RANDOM_SEED)
    bootstrap_rows = []
    for iteration in range(1, N_BOOTSTRAP + 1):
        indices = random_state.choice(len(x_base), size=len(x_base), replace=True)
        classifier = fit_svm(x_base[indices], y_base[indices])
        scores = president_scores(classifier, model, president_counts, base_filter)
        bootstrap_rows.append(
            {"iteration": iteration, **{president: scores[president] for president in PRESIDENT_ORDER}}
        )
        if iteration % 100 == 0:
            print(f"  bootstrap {iteration}/{N_BOOTSTRAP}", flush=True)
    bootstrap_frame = pd.DataFrame(bootstrap_rows)
    bootstrap_frame.to_csv(
        OUTPUT_DIR / "bootstrap_president_scores.csv.gz",
        index=False,
        encoding="utf-8",
        compression="gzip",
    )
    bootstrap_summary_rows = []
    for president in PRESIDENT_ORDER:
        values = bootstrap_frame[president]
        bootstrap_summary_rows.append(
            {
                "president": president,
                "president_ja": PRESIDENT_JA[president],
                "start_year": START_YEARS[president],
                "category": CATEGORIES[president],
                "full_fit_score": full_scores[president],
                "bootstrap_mean": float(values.mean()),
                "lower_2_5": float(np.percentile(values, 2.5)),
                "upper_97_5": float(np.percentile(values, 97.5)),
            }
        )
    bootstrap_summary = pd.DataFrame(bootstrap_summary_rows)
    bootstrap_summary.to_csv(OUTPUT_DIR / "bootstrap_summary.csv", index=False, encoding="utf-8")

    print("[10/12] Saving Word2Vec similarity checks", flush=True)
    similarity_rows = []
    for target in ["경제", "안보", "통일"]:
        for rank, (neighbor, similarity) in enumerate(model.wv.most_similar(target, topn=10), start=1):
            similarity_rows.append(
                {
                    "target": target,
                    "rank": rank,
                    "neighbor": neighbor,
                    "similarity": similarity,
                }
            )
    pd.DataFrame(similarity_rows).to_csv(
        OUTPUT_DIR / "word_similarity_checks.csv", index=False, encoding="utf-8"
    )

    print("[11/12] Creating Figure 3(b)", flush=True)
    plot_path = OUTPUT_DIR / "president_scores_bootstrap_plot.png"
    save_bootstrap_plot(bootstrap_summary, plot_path)

    print("[12/12] Writing summary and checksums", flush=True)
    frequency_min = float(frequency_rho["spearman_rho"].min())
    frequency_max = float(frequency_rho["spearman_rho"].max())
    entropy_min = float(entropy_rho["spearman_rho"].min())
    entropy_max = float(entropy_rho["spearman_rho"].max())
    base_row = frequency_frame.loc[frequency_frame["condition"] == "ratio_3"].iloc[0]
    highest = max(full_scores, key=full_scores.get)
    lowest = min(full_scores, key=full_scores.get)
    bootstrap_means = dict(
        zip(bootstrap_summary["president"], bootstrap_summary["bootstrap_mean"])
    )
    bootstrap_highest = max(bootstrap_means, key=bootstrap_means.get)
    bootstrap_lowest = min(bootstrap_means, key=bootstrap_means.get)
    intervals_crossing_zero = bootstrap_summary.loc[
        (bootstrap_summary["lower_2_5"] <= 0)
        & (bootstrap_summary["upper_97_5"] >= 0),
        "president",
    ].tolist()
    summary_lines = [
        "# Deterministic Korean analysis summary",
        "",
        f"- Speeches: {len(frame):,} (after removing {len(excluded_speeches):,} "
        "speeches whose text could not be obtained)",
        f"- Word2Vec vocabulary: {len(vocabulary):,}",
        f"- Time words removed at entropy < 0.5 or one decade only: {len(base_filter):,}",
        f"- Ratio=3 labeled words: {int(base_row['n_labeled']):,} "
        f"(conservative {int(base_row['n_conservative']):,}; progressive {int(base_row['n_progressive']):,})",
        f"- Accuracy: {cv_summary['accuracy_mean']:.6f} "
        f"(SD {cv_summary['accuracy_std_population']:.6f})",
        f"- Weighted F1: {cv_summary['weighted_f1_mean']:.6f} "
        f"(SD {cv_summary['weighted_f1_std_population']:.6f})",
        f"- Majority baseline: {majority_accuracy:.6f}",
        f"- Frequency-threshold pairwise Spearman range: {frequency_min:.6f} to {frequency_max:.6f}",
        f"- Entropy-threshold pairwise Spearman range: {entropy_min:.6f} to {entropy_max:.6f}",
        f"- Highest full-fit score: {PRESIDENT_JA[highest]} ({full_scores[highest]:.6f})",
        f"- Lowest full-fit score: {PRESIDENT_JA[lowest]} ({full_scores[lowest]:.6f})",
        f"- Highest bootstrap mean: {PRESIDENT_JA[bootstrap_highest]} ({bootstrap_means[bootstrap_highest]:.6f})",
        f"- Lowest bootstrap mean: {PRESIDENT_JA[bootstrap_lowest]} ({bootstrap_means[bootstrap_lowest]:.6f})",
        "- Bootstrap intervals crossing zero: "
        + ", ".join(PRESIDENT_JA[p] for p in intervals_crossing_zero),
        f"- Exact repeated-training vector equality: {determinism['vectors_array_equal']}",
        "",
        "The trained model, tokenized speeches, fold-level metrics, labeled-word lists,",
        "sensitivity tables, bootstrap replicates, figures, environment record, and",
        "checksums are stored in this directory.",
    ]
    (OUTPUT_DIR / "SUMMARY.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    write_key_values(
        OUTPUT_DIR / "key_values.csv",
        collect_key_values(
            frame=frame,
            vocabulary=vocabulary,
            model=model,
            determinism=determinism,
            base_filter=base_filter,
            frequency_frame=frequency_frame,
            frequency_rho=frequency_rho,
            frequency_scores=frequency_scores,
            entropy_rho=entropy_rho,
            classifier_base=classifier_base,
            splitter=splitter,
            y_base=y_base,
            cv_summary=cv_summary,
            bootstrap_frame=bootstrap_frame,
            bootstrap_summary=bootstrap_summary,
            similarity_rows=similarity_rows,
        )
        + exclusion_key_values(frame, excluded_speeches)
        + text_key_values(bootstrap_summary, entropy_scores),
    )

    checksum_lines = []
    for path in sorted(OUTPUT_DIR.iterdir(), key=lambda item: item.name):
        if path.is_file() and path.name != "checksums.sha256":
            checksum_lines.append(f"{sha256_file(path)}  {path.name}")
    (OUTPUT_DIR / "checksums.sha256").write_text(
        "\n".join(checksum_lines) + "\n", encoding="utf-8"
    )
    print("\n".join(summary_lines), flush=True)
    print(f"Output: {OUTPUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
