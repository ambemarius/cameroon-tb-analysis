"""Tests for analysis.py.

The script is run once, end to end, in a temporary copy of the project, so the
committed results are never overwritten. The tests then check that it produced
every output, that the figures are internally consistent, and that the headline
numbers still match the published write-up.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ["1_detection_gap", "2_treatment_coverage", "3_treatment_success", "4_confirmation_and_hiv"]


@pytest.fixture(scope="session")
def run(tmp_path_factory):
    """Copy the script and data to a temporary folder and run the analysis there."""
    work = tmp_path_factory.mktemp("project")
    shutil.copy(ROOT / "analysis.py", work / "analysis.py")
    shutil.copytree(ROOT / "data", work / "data")
    result = subprocess.run([sys.executable, "analysis.py"], cwd=work, capture_output=True, text=True,
                            env={**__import__("os").environ, "MPLBACKEND": "Agg"})
    assert result.returncode == 0, f"analysis.py failed:\n{result.stderr}"
    key = json.loads((work / "results" / "key_figures.json").read_text())
    ind = pd.read_csv(work / "results" / "cameroon_indicators.csv", index_col="year")
    return work, key, ind


# ---------------------------------------------------------------- outputs exist
@pytest.mark.parametrize("name", FIGURES)
@pytest.mark.parametrize("ext", ["png", "svg"])
def test_every_figure_is_written(run, name, ext):
    path = run[0] / "figures" / f"{name}.{ext}"
    assert path.exists() and path.stat().st_size > 1000, f"missing or empty: {path.name}"


def test_indicator_table_has_expected_columns(run):
    _, _, ind = run
    expected = {"notified_100k", "incidence_100k", "treatment_coverage", "bact_confirmed_pct",
                "treatment_success_pct", "died_pct", "lost_pct", "hiv_tested_pct", "hiv_pos_pct",
                "children_pct"}
    assert expected <= set(ind.columns)
    assert ind.index.min() == 2000 and ind.index.is_monotonic_increasing


# ---------------------------------------------------------------- internal consistency
def test_missed_cases_equal_estimated_minus_notified(run):
    key = run[1]
    assert key["estimated_missed_cases"] == key["estimated_cases"] - key["notified_cases"]
    lo, hi = key["estimated_missed_cases_range"]
    assert 0 <= lo <= key["estimated_missed_cases"] <= hi


def test_estimates_sit_inside_their_uncertainty_ranges(run):
    key = run[1]
    lo, hi = key["estimated_incidence_100k_range"]
    assert lo <= key["estimated_incidence_100k"] <= hi
    lo, hi = key["treatment_coverage_range"]
    assert lo <= key["treatment_coverage_pct"] <= hi


def test_percentages_are_between_0_and_100(run):
    _, key, ind = run
    pct_keys = [k for k, v in key.items() if k.endswith("_pct") and isinstance(v, (int, float))
                and k != "incidence_change_since_2015_pct"]
    for k in pct_keys:
        assert 0 <= key[k] <= 100, f"{k} = {key[k]}"
    for col in ["bact_confirmed_pct", "treatment_success_pct", "died_pct", "lost_pct", "hiv_pos_pct",
                "children_pct"]:
        values = ind[col].dropna()
        assert values.between(0, 100).all(), f"{col} has values outside 0-100"


def test_outcome_shares_do_not_exceed_the_cohort(run):
    ind = run[2]
    total = ind[["treatment_success_pct", "died_pct", "lost_pct"]].dropna().sum(axis=1)
    assert (total <= 100.5).all()


def test_outcome_cohort_follows_notification_year(run):
    key = run[1]
    assert key["outcome_cohort_year"] == key["latest_year"] - 1


def test_incomplete_cohorts_are_flagged(run):
    checks = run[1]["data_quality_checks"]
    ratios = {int(y): r for y, r in checks["outcome_cohort_vs_notified"].items()}
    flagged = sorted(y for y, r in ratios.items() if r < 0.8)
    assert checks["incomplete_cohort_years"] == flagged
    assert checks["missing_years_notifications"] == []


# ---------------------------------------------------------------- headline numbers in the write-up
PUBLISHED = {
    "latest_year": 2024,
    "estimated_cases": 38000,
    "notified_cases": 26551,
    "estimated_missed_cases": 11449,
    "estimated_incidence_100k": 132.0,
    "incidence_change_since_2015_pct": -38.3,
    "treatment_coverage_pct": 69.0,
    "treatment_coverage_pct_2015": 54.0,
    "afr_treatment_coverage_pct": 73.7,
    "bact_confirmed_pct": 80.8,
    "afr_bact_confirmed_pct": 69.8,
    "treatment_success_pct": 89.1,
    "afr_treatment_success_pct": 89.3,
    "died_pct": 5.0,
    "lost_pct": 4.1,
    "hiv_pos_among_tested_pct": 15.4,
    "hiv_pos_among_tested_pct_2015": 35.8,
    "children_pct": 6.6,
}


@pytest.mark.parametrize("name,expected", PUBLISHED.items())
def test_headline_number_matches_write_up(run, name, expected):
    assert run[1][name] == pytest.approx(expected, abs=0.05), (
        f"{name} changed: the README and website quote {expected}. "
        "If the data were updated on purpose, update the write-up and this test together.")


def test_committed_results_match_a_fresh_run(run):
    """The results committed to the repository must be what the script produces."""
    fresh = run[1]
    committed = json.loads((ROOT / "results" / "key_figures.json").read_text())
    assert committed == fresh, "results/key_figures.json is out of date: run python analysis.py and commit"
