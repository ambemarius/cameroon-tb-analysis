"""
How well is Cameroon finding and treating tuberculosis?
A trend analysis of WHO Global TB Programme data, 2000-2024,
comparing Cameroon with the WHO African Region.

Run:  python analysis.py
Input: data/TB_estimates.csv, data/TB_notifications.csv, data/TB_outcomes.csv
       (downloaded from https://www.who.int/teams/global-programme-on-tuberculosis-and-lung-health/data)
Output: figures/*.png, figures/*.svg, results/key_figures.json, results/cameroon_indicators.csv
"""
from pathlib import Path
import json

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA, FIGS, RES = ROOT / "data", ROOT / "figures", ROOT / "results"
FIGS.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

COUNTRY, REGION = "CMR", "AFR"
NAVY, BURGUNDY, GREY, SILVER = "#1E2238", "#5B1F35", "#9DA1AB", "#C8C6CC"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GREY, "axes.labelcolor": NAVY,
    "xtick.color": NAVY, "ytick.color": NAVY,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": NAVY,
    "axes.titlelocation": "left", "figure.dpi": 110,
})

# ---------------------------------------------------------------- load
est = pd.read_csv(DATA / "TB_estimates.csv")
notif = pd.read_csv(DATA / "TB_notifications.csv", low_memory=False)
outc = pd.read_csv(DATA / "TB_outcomes.csv", low_memory=False)


def safe_sum(df, cols):
    """Row-wise sum that stays missing when every input is missing."""
    return df[cols].sum(axis=1, min_count=1)


# ---------------------------------------------------------------- indicators
# Notifications: new and relapse cases, and the share of pulmonary cases
# that were bacteriologically confirmed.
notif = notif[notif.year >= 2000].copy()
notif["pulm_labconf"] = safe_sum(notif, ["new_labconf", "ret_rel_labconf"])
notif["pulm_clindx"] = safe_sum(notif, ["new_clindx", "ret_rel_clindx"])
notif["c_newinc_014"] = safe_sum(notif, ["newrel_m014", "newrel_f014", "newrel_sexunk014"])  # children 0-14

# Treatment outcomes for the new and relapse cohort (reported this way from 2012).
outc = outc[outc.year >= 2012].copy()

keep_est = ["iso3", "g_whoregion", "year", "e_pop_num", "e_inc_num",
            "e_inc_num_lo", "e_inc_num_hi", "e_inc_100k", "e_inc_100k_lo",
            "e_inc_100k_hi", "c_cdr", "c_cdr_lo", "c_cdr_hi", "e_tbhiv_prct"]
keep_not = ["iso3", "year", "c_newinc", "pulm_labconf", "pulm_clindx",
            "newrel_hivtest", "newrel_hivpos", "c_newinc_014"]
keep_out = ["iso3", "year", "newrel_coh", "newrel_succ", "newrel_died",
            "newrel_lost", "newrel_fail"]

df = (est[keep_est]
      .merge(notif[keep_not], on=["iso3", "year"], how="left")
      .merge(outc[keep_out], on=["iso3", "year"], how="left"))


def indicators(g):
    """Compute rates from summed counts, so regional figures are case-weighted."""
    s = g.sum(numeric_only=True, min_count=1)
    return pd.Series({
        "notified_100k": s.c_newinc / s.e_pop_num * 1e5,
        "incidence_100k": s.e_inc_num / s.e_pop_num * 1e5,
        "treatment_coverage": s.c_newinc / s.e_inc_num * 100,
        "bact_confirmed_pct": s.pulm_labconf / (s.pulm_labconf + s.pulm_clindx) * 100,
        "treatment_success_pct": s.newrel_succ / s.newrel_coh * 100,
        "died_pct": s.newrel_died / s.newrel_coh * 100,
        "lost_pct": s.newrel_lost / s.newrel_coh * 100,
        "hiv_tested_pct": s.newrel_hivtest / s.c_newinc * 100,
        "hiv_pos_pct": s.newrel_hivpos / s.newrel_hivtest * 100,
        "children_pct": s.c_newinc_014 / s.c_newinc * 100,
    })


cmr_raw = df[df.iso3 == COUNTRY].set_index("year").sort_index()
cmr = df[df.iso3 == COUNTRY].groupby("year").apply(indicators, include_groups=False)
afr = df[df.g_whoregion == REGION].groupby("year").apply(indicators, include_groups=False)

# Regional rates use only countries that reported the numerator and denominator
# in that year; for outcomes, restrict to countries with a reported cohort.
afr_out = (df[(df.g_whoregion == REGION) & df.newrel_coh.gt(0) & df.newrel_succ.notna()]
           .groupby("year").apply(indicators, include_groups=False))
afr["treatment_success_pct"] = afr_out["treatment_success_pct"]
afr_bc = (df[(df.g_whoregion == REGION) & df.pulm_labconf.notna() & df.pulm_clindx.notna()]
          .groupby("year").apply(indicators, include_groups=False))
afr["bact_confirmed_pct"] = afr_bc["bact_confirmed_pct"]

# ---------------------------------------------------------------- data quality checks
checks = {}
coh = cmr_raw["newrel_coh"].dropna()
notified_prev = cmr_raw["c_newinc"]
# A cohort far smaller than the cases notified that year suggests incomplete outcome reporting.
ratio = (coh / notified_prev.reindex(coh.index)).round(2)
checks["outcome_cohort_vs_notified"] = {int(y): float(r) for y, r in ratio.items()}
checks["incomplete_cohort_years"] = [int(y) for y, r in ratio.items() if r < 0.8]
checks["missing_years_notifications"] = [int(y) for y in range(2000, int(cmr_raw.index.max()) + 1)
                                         if pd.isna(cmr_raw["c_newinc"].get(y))]

# ---------------------------------------------------------------- key figures
last = int(cmr_raw["c_newinc"].last_valid_index())
last_out = int(cmr_raw["newrel_coh"].last_valid_index())
r = cmr_raw.loc[last]
key = {
    "latest_year": last,
    "estimated_incidence_100k": float(r.e_inc_100k),
    "estimated_incidence_100k_range": [float(r.e_inc_100k_lo), float(r.e_inc_100k_hi)],
    "incidence_100k_2000": float(cmr_raw.loc[2000, "e_inc_100k"]),
    "incidence_change_since_2015_pct": round((r.e_inc_100k / cmr_raw.loc[2015, "e_inc_100k"] - 1) * 100, 1),
    "estimated_cases": int(r.e_inc_num),
    "notified_cases": int(r.c_newinc),
    "estimated_missed_cases": int(r.e_inc_num - r.c_newinc),
    "estimated_missed_cases_range": [max(0, int(r.e_inc_num_lo - r.c_newinc)), int(r.e_inc_num_hi - r.c_newinc)],
    "treatment_coverage_pct": float(r.c_cdr),
    "treatment_coverage_range": [float(r.c_cdr_lo), float(r.c_cdr_hi)],
    "treatment_coverage_pct_2015": float(cmr_raw.loc[2015, "c_cdr"]),
    "afr_treatment_coverage_pct": round(float(afr.loc[last, "treatment_coverage"]), 1),
    "bact_confirmed_pct": round(float(cmr.loc[last, "bact_confirmed_pct"]), 1),
    "afr_bact_confirmed_pct": round(float(afr.loc[last, "bact_confirmed_pct"]), 1),
    "outcome_cohort_year": last_out,
    "treatment_success_pct": round(float(cmr.loc[last_out, "treatment_success_pct"]), 1),
    "afr_treatment_success_pct": round(float(afr.loc[last_out, "treatment_success_pct"]), 1),
    "died_pct": round(float(cmr.loc[last_out, "died_pct"]), 1),
    "lost_pct": round(float(cmr.loc[last_out, "lost_pct"]), 1),
    "hiv_pos_among_tested_pct": round(float(cmr.loc[last, "hiv_pos_pct"]), 1),
    "hiv_pos_among_tested_pct_2015": round(float(cmr.loc[2015, "hiv_pos_pct"]), 1),
    "children_pct": round(float(cmr.loc[last, "children_pct"]), 1),
    "data_quality_checks": checks,
}
(RES / "key_figures.json").write_text(json.dumps(key, indent=2))
cmr.round(2).to_csv(RES / "cameroon_indicators.csv")


# ---------------------------------------------------------------- figures
def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIGS / f"{name}.{ext}", bbox_inches="tight", dpi=160 if ext == "png" else None)
    plt.close(fig)


def label_end(ax, x, y, text, color):
    ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points",
                va="center", color=color, fontsize=10, fontweight="bold")


# 1. The detection gap: estimated incidence vs notified cases
fig, ax = plt.subplots(figsize=(8, 4.4))
yrs = cmr_raw.index
ax.fill_between(yrs, cmr_raw.e_inc_100k_lo, cmr_raw.e_inc_100k_hi, color=SILVER, alpha=.55, lw=0,
                label="Uncertainty range")
ax.plot(yrs, cmr_raw.e_inc_100k, color=NAVY, lw=2.4, label="Estimated new cases")
ax.plot(cmr.index, cmr.notified_100k, color=BURGUNDY, lw=2.4, label="Cases notified")
label_end(ax, last, cmr_raw.loc[last, "e_inc_100k"], f"{cmr_raw.loc[last, 'e_inc_100k']:.0f}", NAVY)
label_end(ax, last, cmr.loc[last, "notified_100k"], f"{cmr.loc[last, 'notified_100k']:.0f}", BURGUNDY)
ax.set_title("Cameroon: estimated TB cases and cases notified")
ax.set_ylabel("Per 100,000 people")
ax.set_ylim(0, None)
ax.set_xlim(2000, last + 2)
ax.legend(frameon=False, loc="upper right")
ax.text(0, -0.16, "Source: WHO Global TB Programme. New and relapse cases.", transform=ax.transAxes,
        fontsize=9, color=GREY)
save(fig, "1_detection_gap")

# 2. Treatment coverage: Cameroon vs African Region
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(cmr_raw.index, cmr_raw.c_cdr, color=BURGUNDY, lw=2.4, label="Cameroon")  # WHO published estimate
ax.plot(afr.index, afr.treatment_coverage, color=GREY, lw=2.2, ls="--", label="WHO African Region")
ax.axhline(90, color=NAVY, lw=1, ls=":")
ax.text(2000.3, 91.5, "End TB target: 90%", color=NAVY, fontsize=9)
label_end(ax, last, cmr_raw.loc[last, "c_cdr"], f"{cmr_raw.loc[last, 'c_cdr']:.0f}%", BURGUNDY)
label_end(ax, last, afr.loc[last, "treatment_coverage"], f"{afr.loc[last, 'treatment_coverage']:.0f}%", GREY)
ax.set_title("Share of estimated TB cases that were notified and treated")
ax.set_ylabel("Treatment coverage (%)")
ax.set_ylim(0, 100)
ax.set_xlim(2000, last + 2)
ax.legend(frameon=False, loc="lower right")
save(fig, "2_treatment_coverage")

# 3. Treatment outcomes: success rate vs region
fig, ax = plt.subplots(figsize=(8, 4.2))
c3 = cmr.treatment_success_pct.dropna()
c3 = c3[~c3.index.isin(checks["incomplete_cohort_years"])]
a3 = afr.treatment_success_pct.dropna()
ax.plot(c3.index, c3.values, color=BURGUNDY, lw=2.4, marker="o", ms=4, label="Cameroon")
ax.plot(a3.index, a3.values, color=GREY, lw=2.2, ls="--", label="WHO African Region")
ax.axhline(90, color=NAVY, lw=1, ls=":")
ax.text(2012.1, 90.6, "Target: 90%", color=NAVY, fontsize=9)
label_end(ax, last_out, c3.iloc[-1], f"{c3.iloc[-1]:.0f}%", BURGUNDY)
ax.set_title("Treatment success, new and relapse TB cohorts")
ax.set_ylabel("Treated successfully (%)")
ax.set_ylim(70, 95)
ax.set_xlim(2012, last_out + 1)
ax.legend(frameon=False, loc="lower right")
if checks["incomplete_cohort_years"]:
    ax.text(0, -0.16, "Cohort years with incomplete outcome reporting are left out: "
            + ", ".join(map(str, checks["incomplete_cohort_years"])) + ".",
            transform=ax.transAxes, fontsize=9, color=GREY)
save(fig, "3_treatment_success")

# 4. Lab confirmation and HIV
fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
a.plot(cmr.index, cmr.bact_confirmed_pct, color=BURGUNDY, lw=2.4, label="Cameroon")
a.plot(afr.index, afr.bact_confirmed_pct, color=GREY, lw=2.2, ls="--", label="African Region")
a.set_title("Pulmonary cases confirmed by a lab test")
a.set_ylabel("%")
a.set_ylim(0, 100)
a.set_xlim(2013, last)
a.legend(frameon=False, loc="lower left")
h = cmr.hiv_pos_pct.dropna()
b.bar(h.index, h.values, color=NAVY, width=.7)
b.set_title("TB patients tested who had HIV")
b.set_ylabel("%")
for x, y in h.items():
    if x in (h.index.min(), h.index.max()):
        b.text(x, y + .8, f"{y:.0f}%", ha="center", color=NAVY, fontsize=9, fontweight="bold")
save(fig, "4_confirmation_and_hiv")

print(json.dumps({k: v for k, v in key.items() if k != "data_quality_checks"}, indent=2))
print("checks:", checks["incomplete_cohort_years"], checks["missing_years_notifications"])
