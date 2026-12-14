"""Export every number and figure the paper site quotes.

Writes ``results/numbers.json`` (camelCase keys; ``text``, ``value``, ``desc``, the format the
paper and site builds read) and ``results/figures/*.png``.

Numbers come from the estimate CSVs in ``data/generated/`` that also feed ``tex/tables/``. Every
number that appears in a paper table is checked against the committed ``.tex`` cell, so the site
cannot drift from the paper. Student-level shares
come from ``figure_sample.csv`` and ``weekly_video_panel.csv``, the samples Stata exports for the
paper's figures. Figures are rasterized from the paper's own PDFs in ``tex/plots/``.

Usage::

    uv run python scripts/export_results.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "data" / "generated"
TABLES = ROOT / "tex" / "tables"
PLOTS = ROOT / "tex" / "plots"
RES = ROOT / "results"
FIG = RES / "figures"
CHARTS = RES / "charts"

sys.path.insert(0, str(ROOT / "analysis" / "python"))
from modules import figures as F  # noqa: E402  (figure helpers only, as make_figures.py)

Z = 1.959964
MINUS = "\u2212"
NUM: dict[str, dict] = {}
MISMATCH: list[str] = []


# ---------------------------------------------------------------------------
# Formatting and registration
# ---------------------------------------------------------------------------


def fmt(x: float, d: int) -> str:
    s = f"{x:,.{d}f}"
    if s.startswith("-"):
        s = s[1:] if float(s[1:].replace(",", "")) == 0 else MINUS + s[1:]
    return s


def put(key: str, value: float, d: int, desc: str) -> None:
    assert re.fullmatch(r"[a-z][A-Za-z]*", key), key
    assert key not in NUM, f"duplicate key {key}"
    NUM[key] = {"text": fmt(value, d), "value": float(value), "desc": desc}


def put_est(key: str, b: float, se: float, d: int, desc: str) -> None:
    """Point estimate plus 95% CI (b +/- 1.96 se) as key, keyLo, keyHi."""
    put(key, b, d, desc)
    put(key + "Lo", b - Z * se, d, desc + " (95% CI low)")
    put(key + "Hi", b + Z * se, d, desc + " (95% CI high)")


def put_range(key: str, vals, d: int, desc: str) -> None:
    put(key + "Min", min(vals), d, desc + ", smallest of the four models")
    put(key + "Max", max(vals), d, desc + ", largest of the four models")


# ---------------------------------------------------------------------------
# Checks against the committed LaTeX tables
# ---------------------------------------------------------------------------


def tex_rows(name: str) -> list[list[str]]:
    rows = []
    for line in (TABLES / f"{name}.tex").read_text().splitlines():
        if "&" not in line or line.lstrip().startswith("%"):
            continue
        line = line.split("\\\\")[0]
        cells = [re.sub(r"\\sym\{[^}]*\}", "", c) for c in line.split("&")]
        cells = [re.sub(r"\\customlinespace|\\indentrow\{([^}]*)\}", r"\1", c).strip() for c in cells]
        rows.append(cells)
    return rows


def tex_cell(name: str, label: str, col: int, nth: int = 0, se: bool = False) -> str:
    """Cell `col` (0 = label) of the nth row whose label is `label`; se=True takes the row below."""
    rows = tex_rows(name)
    hits = [i for i, r in enumerate(rows) if r[0] == label]
    assert len(hits) > nth, f"{name}: row {label!r} #{nth} not found"
    i = hits[nth] + (1 if se else 0)
    return rows[i][col].strip("()")


def check(name: str, label: str, col: int, value: float, d: int, nth: int = 0, se: bool = False) -> float:
    """The paper's number for this cell: `value` at full precision if it rounds to the printed
    cell, otherwise the printed cell itself (and the mismatch is reported)."""
    got = tex_cell(name, label, col, nth, se)
    if float(got) == float(f"{value:.{d}f}"):
        return float(value)
    MISMATCH.append(f"{name} [{label} #{nth}, col {col}, se={se}]: tex {got} vs data {value:.{d}f}")
    return float(got)


def resolve(name: str, label: str, est: list[tuple[float, float]], d: int, nth: int = 0, col0: int = 1):
    """check() each (beta, se) of models (1)-(4) against columns col0+1 ... of a table row."""
    return [
        (check(name, label, col0 + j, b, d, nth), check(name, label, col0 + j, se, d, nth, se=True))
        for j, (b, se) in enumerate(est, start=1)
    ]


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

itt = pd.read_csv(GEN / "itt_coeffs.csv")
pds = pd.read_csv(GEN / "pds_coeffs.csv")
lates = pd.read_csv(GEN / "lates_coeffs.csv")
pdsiv = pd.read_csv(GEN / "pds_iv_coeffs.csv")
het = pd.read_csv(GEN / "het_coeffs.csv")
attr = pd.read_csv(GEN / "attrition_by_year.csv")
ipw = pd.read_csv(GEN / "ipw_100b.csv").set_index("depvar")
sem = pd.read_csv(GEN / "semenova_bounds_100b.csv").set_index("depvar")
took_year = pd.read_csv(GEN / "microb_took_by_year.csv")
weak = pd.read_csv(GEN / "weak_iv.csv").set_index(["exam", "endog"])
credit2 = pd.read_csv(GEN / "credit_secondstage_coeffs.csv")


def four(depvar: str) -> list[tuple[float, float]]:
    """(beta, se) for models (1)-(4): OLS, Neyman, PDS, PDS + pair FE."""
    r = []
    for frame, model in ((itt, "itt"), (itt, "Neyman"), (pds, "noFEs"), (pds, "FEs")):
        row = frame[(frame.depvar == depvar) & (frame.model == model)]
        assert len(row) == 1, (depvar, model)
        r.append((row.treatbeta.iloc[0], row.stderr.iloc[0]))
    return r


def ctrl_mean(depvar: str) -> float:
    return itt[(itt.depvar == depvar) & (itt.model == "itt")].meanctrl.iloc[0]


def late4(exam: str, unit: str) -> list[tuple[float, float]]:
    dv = f"{exam}scorestd"
    r = []
    for frame, model in (
        (lates, f"late_{unit}"),
        (lates, f"N_late_{unit}"),
        (pdsiv, f"PDS_IV_{unit}"),
        (pdsiv, f"PDS_IVFE_{unit}"),
    ):
        row = frame[(frame.depvar == dv) & (frame.model == model)]
        assert len(row) == 1, (dv, model)
        r.append((row.treatbeta.iloc[0], row.stderr.iloc[0]))
    return r


# ---------------------------------------------------------------------------
# Design and sample
# ---------------------------------------------------------------------------

put("incentivePct", 4, 0, "grade weight moved from midterm 1 to the video requirement (%)")
put("thresholdVideos", 40, 0, "videos required for the incentive")
put("eligibleVideos", 48, 0, "incentive-eligible videos")
put("handbookVideos", 220, 0, "videos in the IMVH")

pooled = attr[attr["sample"] == "pooled"].set_index("arm")
consented = pooled.loc[["0", "1", "2"], "consented"].astype(float)
put("nSample", consented.sum(), 0, "students in the analysis sample (both years)")
put("nBelow", consented[["1", "2"]].sum(), 0, "below-median students randomized (Control + Incentive)")
put("nArm", consented["1"], 0, "students per arm after consent")
assert consented["1"] == consented["2"]
for col, key, desc in (
    ("took_mid2", "nMidTwo", "Control and Incentive students who took midterm 2"),
    ("took_final", "nFinal", "Control and Incentive students who took the final"),
    ("took_100b", "nMicroB", "Control and Incentive students who took Micro B"),
):
    put(key, pooled.loc[["1", "2"], col].astype(float).sum(), 0, desc)
for col, key, desc in (
    ("took_mid2", "pAttrMidTwo", "p-value, equal attrition before midterm 2"),
    ("took_final", "pAttrFinal", "p-value, equal attrition before the final"),
    ("took_100b", "pAttrMicroB", "p-value, equal Micro B enrollment"),
):
    put(key, float(pooled.loc["pvalue", col]), 2, desc)
rate = pooled.loc[["1", "2"], "took_100b"].astype(float) / pooled.loc[["1", "2"], "observed_status"].astype(float)
put("microBRateCtrl", 100 * rate["1"], 0, "Micro B enrollment, Control (% of those who saw assignment)")
put("microBRateTreat", 100 * rate["2"], 0, "Micro B enrollment, Incentive (% of those who saw assignment)")

# ---------------------------------------------------------------------------
# First stage (Table 4)
# ---------------------------------------------------------------------------

fs_rows = {"videos": "Videos", "videos_u": "Unique videos", "duration": "Hours of videos",
           "duration_u": "Hours of unique videos"}
FS: dict[tuple[str, str], list[tuple[float, float]]] = {}
for exam, nth in (("mid2", 0), ("final", 1)):
    for var, label in fs_rows.items():
        dv = f"{var.split('_')[0]}_{exam}" + ("_u" if var.endswith("_u") else "")
        FS[exam, var] = resolve("firststage", label, four(dv), 2, nth)
        check("firststage", label, 1, ctrl_mean(dv), 2, nth)

E = {"mid2": "MidTwo", "final": "Final"}
for exam in ("mid2", "final"):
    m = FS[exam, "videos_u"]
    put_est(f"fsUniq{E[exam]}", *m[0], 0, f"extra unique videos by {exam}, model (1)")
    put_range(f"fsUniq{E[exam]}", [b for b, _ in m], 0, f"extra unique videos by {exam}")
    put(f"ctrlUniq{E[exam]}", ctrl_mean(f"videos_{exam}_u"), 0, f"unique videos by {exam}, Control mean")
    h = FS[exam, "duration_u"]
    put_est(f"fsHours{E[exam]}", *h[0], 1, f"extra hours of unique videos by {exam}, model (1)")
    put(f"ctrlHours{E[exam]}", ctrl_mean(f"duration_{exam}_u"), 1, f"hours of unique videos by {exam}, Control mean")
    put(f"effF{E[exam]}", weak.loc[(exam, "videos"), "f_eff"], 1,
        f"Montiel Olea-Pflueger effective F, first stage for unique videos, {exam}")
    lo, hi = (float(x) for x in weak.loc[(exam, "duration"), "ar_cset"].strip("[] ").split(","))
    put(f"arHour{E[exam]}Lo", lo, 2, f"Anderson-Rubin 95% set, low, LATE per hour, {exam}")
    put(f"arHour{E[exam]}Hi", hi, 2, f"Anderson-Rubin 95% set, high, LATE per hour, {exam}")
    label = "Midterm 2 score" if exam == "mid2" else "Final exam score"
    tex = [r for r in tex_rows("arci_table") if r[0] == label and r[1] == "1 hour videos"][0][2]
    assert tex.strip("[]").split(", ") == [f"{lo:.3f}".replace("-0.000", "0.000"), f"{hi:.3f}"], (tex, lo, hi)
put(
    "fsUniqFinalPct",
    100 * NUM["fsUniqFinal"]["value"] / NUM["ctrlUniqFinal"]["value"],
    0,
    "extra unique videos by the final as % of the Control mean",
)
for _end in ("Lo", "Hi"):
    put(
        f"fsUniqFinalPct{_end}",
        100 * NUM[f"fsUniqFinal{_end}"]["value"] / NUM["ctrlUniqFinal"]["value"],
        0,
        f"95% CI {_end.lower()} of fsUniqFinalPct (Control mean treated as fixed)",
    )

# ---------------------------------------------------------------------------
# Exam scores (Table 5)
# ---------------------------------------------------------------------------

for exam, nth in (("mid2", 0), ("final", 1)):
    rf = resolve("secondstage", "RF: Incentive", four(f"{exam}scorestd"), 3, nth, col0=0)
    lv = resolve("secondstage", "2SLS: 10 unique videos", late4(exam, "v"), 3, nth, col0=0)
    lh = resolve("secondstage", "2SLS: 1 hour of unique videos", late4(exam, "d"), 3, nth, col0=0)
    put_est(f"rf{E[exam]}", *rf[0], 2, f"ITT on {exam} score (SD), model (1)")
    put_range(f"rf{E[exam]}", [b for b, _ in rf], 2, f"ITT on {exam} score (SD)")
    put_est(f"lateHour{E[exam]}", *lh[0], 2, f"LATE per hour of unique video on {exam} (SD), model (1)")
    put_range(f"lateHour{E[exam]}", [b for b, _ in lh], 2, f"LATE per hour of unique video on {exam} (SD)")
    put_est(f"lateTen{E[exam]}", *lv[0], 2, f"LATE per 10 unique videos on {exam} (SD), model (1)")
    put_range(f"lateTen{E[exam]}", [b for b, _ in lv], 2, f"LATE per 10 unique videos on {exam} (SD)")

# Credit-eligible video counts (Appendix Tables A8-A9)
for exam in ("mid2", "final"):
    r = credit2[(credit2.exam == exam) & (credit2.row == "2SLS_hours")]
    for j, b in enumerate(r.sort_values("model").beta, start=1):
        check("secondstage_credit", "2SLS: 1 hour of unique videos", j, b, 3, nth=0 if exam == "mid2" else 1)
    put_range(f"creditHour{E[exam]}", r.beta, 2, f"LATE per credit-eligible hour on {exam} (SD)")

# ---------------------------------------------------------------------------
# Spillovers (Tables 6-7)
# ---------------------------------------------------------------------------

grade_rows = [
    ("gpa_letter", "All classes", "GpaAll", "term GPA, all classes"),
    ("gpa_letter_sans100a", "Excluding Micro A", "GpaExA", "term GPA excluding Micro A"),
    ("nclass_p", "Num. classes passed", "Passed", "classes passed this term"),
]
grade_dec = {"GpaAll": 2, "GpaExA": 2, "Passed": 1}  # site decimals: last digit ~ SE/10
for dv, label, key, desc in grade_rows:
    m = resolve("spillover_grades", label, four(dv), 2)
    if dv == "gpa_letter_sans100a":
        lows = [b - Z * se for b, se in m]
    put_est(f"sp{key}", *m[0], grade_dec[key], f"ITT on {desc}, model (1)")
    put(f"ctrl{key}", ctrl_mean(dv), grade_dec[key], f"{desc}, Control mean")
put("spGpaExAWorstLo", min(lows), 2, "lowest 95% CI bound across models, term GPA excluding Micro A")
put(
    "spGpaExAWorstLoPct",
    100 * abs(min(lows)) / ctrl_mean("gpa_letter_sans100a"),
    0,
    "that bound as % of the Control mean",
)

study_rows = [
    ("attendance", "Attendance checks", "Attend", "attendance checks"),
    ("piazza_views", "Discussion board views", "Views", "discussion board views"),
    ("piazza_questions", "Discussion board questions asked", "Questions", "discussion board questions"),
    ("pset_post", "Tutoring visits", "Tutor", "tutoring visits"),
]
study_dec = {"Attend": 1, "Views": 0, "Questions": 1, "Tutor": 1}  # last digit ~ SE/10
for dv, label, key, desc in study_rows:
    m = resolve("spillover_studying", label, four(dv), 2)
    put_est(f"st{key}", *m[0], study_dec[key], f"ITT on {desc}, model (1)")
    put(f"ctrl{key}", ctrl_mean(dv), study_dec[key], f"{desc}, Control mean")

# ---------------------------------------------------------------------------
# Micro B (Tables 8-9, A10-A11)
# ---------------------------------------------------------------------------

m = resolve("spillover_100b", "Took Micro B", four("took100b"), 2)
put_est("tookB", 100 * m[0][0], 100 * m[0][1], 0, "ITT on taking Micro B next quarter (pp), model (1)")
put_range("tookB", [100 * b for b, _ in m], 0, "ITT on taking Micro B (pp)")
put("ctrlTookB", 100 * ctrl_mean("took100b"), 0, "Micro B enrollment, Control mean (%)")
put("tookBDropMin", -NUM["tookBMax"]["value"], 0, "drop in Micro B enrollment (pp), smallest of the four models")
put("tookBDropMax", -NUM["tookBMin"]["value"], 0, "drop in Micro B enrollment (pp), largest of the four models")

for yr, key in ((2019, "Nineteen"), (2018, "Eighteen")):
    r = took_year[(took_year["sample"] == str(yr)) & (took_year.model == 1)].iloc[0]
    nth = {2018: 0, 2019: 1}[yr]
    put(f"tookB{key}", 100 * check("microb_took_by_year", "Took Micro B", 1, r.beta, 3, nth), 0,
        f"ITT on taking Micro B, {yr} (pp), model (1)")
    put(f"tookB{key}Se", 100 * check("microb_took_by_year", "Took Micro B", 1, r.se, 3, nth, se=True), 0,
        f"its standard error, {yr} (pp)")
    put(f"tookB{key}Lo", NUM[f"tookB{key}"]["value"] - Z * NUM[f"tookB{key}Se"]["value"], 0,
        f"ITT on taking Micro B, {yr} (pp), model (1) (95% CI low)")
    put(f"tookB{key}Hi", NUM[f"tookB{key}"]["value"] + Z * NUM[f"tookB{key}Se"]["value"], 0,
        f"ITT on taking Micro B, {yr} (pp), model (1) (95% CI high)")
# Micro B unique videos by cohort (PDS, as Table 9 col 2). Site only: not in a paper table.
vid_year = pd.read_csv(GEN / "microb_videos_by_year.csv")
for yr, key in (("2018", "Eighteen"), ("2019", "Nineteen")):
    r = vid_year[(vid_year.depvar == "videos_b_u") & (vid_year.model == "pds") & (vid_year["sample"] == yr)].iloc[0]
    put_est(f"pdsBUniq{key}", r.beta, r.se, 0, f"PDS effect on unique videos in Micro B, {yr}")
dp = took_year[took_year["sample"] == "diff"].pvalue
put("tookBDiffPMin", dp.min(), 2, "p-value, 2019 vs 2018 difference in the Micro B enrollment effect, smallest across models")
put("tookBDiffPMax", dp.max(), 2, "p-value, 2019 vs 2018 difference in the Micro B enrollment effect, largest across models")
allobs = took_year[(took_year["sample"] == "pooled") & (took_year.model == 5)].iloc[0]
b = check("microb_took_by_year", "Took Micro B", 5, allobs.beta, 3, 2)
se = check("microb_took_by_year", "Took Micro B", 5, allobs.se, 3, 2, se=True)
put_est("tookBAll", 100 * b, 100 * se, 0, "ITT on taking Micro B, all students who observed assignment (pp)")
put("microBRawGap", NUM["microBRateCtrl"]["value"] - NUM["microBRateTreat"]["value"], 0,
    "raw gap in Micro B enrollment, Control minus Incentive, among those who saw assignment (pp)")

t9 = [
    ("videos_b_u", "videos_b_u", "Num. unique videos", "BUniq", "unique videos in Micro B", 0),
    ("duration_b_u", "duration_b_u", "Hours unique videos", "BHours", "hours of unique videos in Micro B", 1),
    ("finalbscorestd", "final_100bstd", "Final exam score", "BFinal", "Micro B final exam score (SD)", 2),
]
pdsB = pds[pds.model == "noFEs"].set_index("depvar")
for dv, alt, label, key, desc, d in t9:
    b = check("table9_microb", label, 2, pdsB.loc[dv, "treatbeta"], 2)
    se = check("table9_microb", label, 2, pdsB.loc[dv, "stderr"], 2, se=True)
    check("table9_microb", label, 4, ipw.loc[alt, "treatbeta"], 2)
    bounds = tex_cell("table9_microb", label, 3).strip("[]").split(",")
    cis = tex_cell("table9_microb", label, 3, se=True).replace("\\{", "").replace("\\}", "").split(",")
    for got, want in zip(bounds + cis, sem.loc[alt, ["lower_bound", "upper_bound", "ci_lower", "ci_upper"]]):
        assert float(got) == float(f"{want:.2f}"), (label, got, want)
    # site decimals (last digit ~ SE/10): videos 0, hours 1, SD 2
    put_est(f"pds{key}", b, se, d, f"PDS effect on {desc}")
    put(f"ctrl{key}", pdsB.loc[dv, "meanctrl"], d, f"{desc}, Control mean")
    put_est(f"ipw{key}", ipw.loc[alt, "treatbeta"], ipw.loc[alt, "stderr"], d, f"IPW effect on {desc}")
    put(f"lee{key}Lo", sem.loc[alt, "lower_bound"], d, f"generalized Lee bound, lower, {desc}")
    put(f"lee{key}Hi", sem.loc[alt, "upper_bound"], d, f"generalized Lee bound, upper, {desc}")
    put(f"lee{key}CiLo", sem.loc[alt, "ci_lower"], d, f"generalized Lee bound 95% CI low, {desc}")
    put(f"lee{key}CiHi", sem.loc[alt, "ci_upper"], d, f"generalized Lee bound 95% CI high, {desc}")


# ---------------------------------------------------------------------------
# Heterogeneity (Table 10)
# ---------------------------------------------------------------------------

het_rows = [
    ("mid1scorestd", "Midterm 1 score", "HMidOne", "midterm 1 score (SD)"),
    ("videos_mid1_u", "Pretreatment videos, unique", "HPreUniq", "pretreatment unique videos"),
    ("transfer", "Transfer", "HTransfer", "transfer student"),
    ("female", "Female", "HFemale", "female"),
    ("asian", "Asian", "HAsian", "Asian"),
    ("white", "White", "HWhite", "White"),
]
for iv, label, key, desc in het_rows:
    for exam, col in (("mid2", 1), ("final", 2)):
        r = het[(het.interactvar == iv) & (het.depvar == f"{exam}scorestd")].iloc[0]
        b = check("het_table", label, col, r.interactbeta, 3)
        se = check("het_table", label, col, r.stderr, 3, se=True)
        put_est(f"het{key[1:]}{E[exam]}", b, se, 2, f"interaction, Incentive x {desc}, {exam} (SD)")

# ---------------------------------------------------------------------------
# Bunching and binge-watching (Figures A1, A6)
# ---------------------------------------------------------------------------

df = pd.read_csv(GEN / "figure_sample.csv", dtype={"id": str})
fin = df[df.finalscore.notnull() & df.arm.isin([1, 2])]
v = fin.loc[fin.arm == 2, "videos_incent_counts_u"]
vc = fin.loc[fin.arm == 1, "videos_incent_counts_u"]
put("shareMetTreat", 100 * (v >= 40).mean(), 0, "Incentive final-takers with 40+ eligible videos (%)")
put("shareMetCtrl", 100 * (vc >= 40).mean(), 0, "Control final-takers with 40+ eligible videos (%)")
put("shareFortyFive", 100 * (v >= 45).mean(), 0, "Incentive final-takers with 45+ eligible videos (%)")
put("shareAllEligible", 100 * (v >= 48).mean(), 0, "Incentive final-takers who watched all 48 eligible videos (%)")
put("shareAtThreshold", 100 * (v.between(40, 41)).mean(), 0, "Incentive final-takers at 40-41 eligible videos (%)")
put("shareAbove", 100 * (v > 40).mean(), 0, "Incentive final-takers with more than 40 eligible videos (%)")
put("nAllEligible", (v >= 48).sum(), 0, "Incentive final-takers who watched all 48 eligible videos")
put("nIncentFinal", len(v), 0, "Incentive final-takers")

wk = pd.read_csv(GEN / "weekly_video_panel.csv", dtype={"id": str})
wk = wk[wk.finalscore.notnull() & wk.arm.isin([1, 2])]
mx = wk.groupby(["id", "year", "arm"])["videosu"].max().reset_index()
for arm, key in ((1, "Ctrl"), (2, "Treat")):
    s = mx[mx.arm == arm].videosu
    put(f"binge{key}", 100 * (s >= 20).mean(), 0, f"{key}: share who watched 20+ unique videos in one week (%)")
    put(f"bingeForty{key}", 100 * (s >= 40).mean(), 0, f"{key}: share who watched 40+ unique videos in one week (%)")

# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

# Per-video watch rates (Appendix Figures A3-A5): means across videos, final-exam takers
_vr = pd.read_csv(GEN / "video_watch_rates.csv")
_inc, _non = _vr[_vr.incent == 1], _vr[_vr.incent == 0]
put("vidRateIncTreat", 100 * _inc.incentive.mean(), 0, "incentivized videos: mean % of Incentive arm watching each (%)")
put("vidRateIncCtrl", 100 * _inc.control.mean(), 0, "incentivized videos: mean % of Control arm watching each (%)")
put("vidGapNonInc", 100 * (_non.incentive - _non.control).mean(), 0,
    "non-incentivized videos: mean Incentive minus Control watch rate (pp)")
put("nVidInc", len(_inc), 0, "incentivized videos")
put("nVidNonInc", len(_non), 0, "non-incentivized videos in the watch-rate figure")

if MISMATCH:
    # data/generated has moved on since tex/tables was built; the site follows the paper.
    print(f"{len(MISMATCH)} cells differ from data/generated; used the printed tex/tables value:")
    print("  " + "\n  ".join(MISMATCH))

RES.mkdir(exist_ok=True)
(RES / "numbers.json").write_text(json.dumps(NUM, indent=1, ensure_ascii=False) + "\n")
print(f"wrote {len(NUM)} numbers to results/numbers.json")

FIG.mkdir(parents=True, exist_ok=True)
for name in ("combo_cdf", "tscombo", "hist_v_incent", "hist_maxweek", "lpolymid2", "bar_uviews"):
    subprocess.run(
        ["pdftoppm", "-png", "-r", "220", "-singlefile", str(PLOTS / f"{name}.pdf"), str(FIG / name)],
        check=True,
    )
print(f"wrote figures to {FIG.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# Interactive charts: aggregates behind each site figure (never student rows)
# ---------------------------------------------------------------------------
#
# Spec read by the site builder: {series: {key: label}, cols, panels: [{title, xlabel,
# ylabel, x: [min, max], y: [min, max], xticks, xticklabels, ydec, xdec, ysuf, vlines, spans,
# hline, layers}]}, or views: [{label, colw, panels}] for an x-axis switcher in place of panels.
# Layers: line {s, x, y}; band {s, x, lo, hi} (shown with the line of the same s);
# bars {s, x (bin left edges), w, y}; dumbbell {s0, s1, x, y0, y1, labels, info}.


def r4(a):
    return [None if pd.isna(v) else round(float(v), 4) for v in a]


ARMS = {"incent": "Incentive", "ctrl": "Control", "above": "Above median", "diff": "Effect"}
CHARTS.mkdir(parents=True, exist_ok=True)


def write_chart(name, spec):
    (CHARTS / f"{name}.json").write_text(json.dumps(spec, separators=(",", ":")) + "\n")


fs = pd.read_csv(GEN / "figure_sample.csv", dtype={"id": str})

# combo_cdf
panels = []
for col, (title, var, xmax, exam) in enumerate([
    ("A. Before midterm 2", "videos_mid2_u", 70, "mid2score"),
    ("B. Before final exam", "videos_final_u", 75, "finalscore"),
]):
    r = F.survival_effects(fs.loc[fs[exam].notnull()], var, xmax)
    x = r4(r.x)
    panels.append(dict(
        title=title, row=0, col=col, xlabel="Unique videos", ylabel="% watching ≥X unique videos",
        x=[0, xmax], y=[0, 100], ydec=0, xdec=0, ysuf="%",
        layers=[dict(type="line", s="incent", x=x, y=r4(100 * r.incentive)),
                dict(type="line", s="ctrl", x=x, y=r4(100 * r.control)),
                # the paper's bottom-row difference panel, shown on the site only in the tooltip
                dict(type="band", s="diff", x=x, lo=r4(100 * r.lo), hi=r4(100 * r.hi), hidden=True),
                dict(type="line", s="diff", x=x, y=r4(100 * r.effect), hidden=True, dec=1, suf=" pp")]))
write_chart("combo_cdf", dict(series={k: ARMS[k] for k in ("incent", "ctrl", "diff")}, cols=2, panels=panels))

# tscombo
wk = pd.read_csv(GEN / "weekly_video_panel.csv", dtype={"id": str})
d = wk.loc[wk.finalscore.notnull()].copy()
d["hours"] = d["duration"] / 3600
m = d.groupby(["arm", "weekoy"])[["videos", "videosu", "hours"]].mean().reset_index()
key = {2: "incent", 1: "ctrl", 0: "above"}
vl = [dict(x=w, label=lab) for w, lab in F.EXAMS.items()]
panels = []
for i, (title, var, ylab, dec) in enumerate([
    ("A. Videos watched per week", "videos", "Videos", 1),
    ("B. Unique videos watched per week", "videosu", "Unique videos", 1),
    ("C. Time spent watching per week", "hours", "Hours", 2),
]):
    panels.append(dict(
        title=title, row=i, col=0, xlabel="Weeks since experiment began", ylabel=ylab,
        x=[-4, 7], y=[0, None], ydec=dec, xdec=0, vlines=vl, xticks=list(range(-4, 8)),
        layers=[dict(type="line", s=key[a], x=r4(g.weekoy), y=r4(g[var]))
                for a in (2, 1, 0) for g in [m[m.arm == a]]]))
write_chart("tscombo", dict(series={k: ARMS[k] for k in ("incent", "ctrl", "above")}, cols=1, panels=panels))

# hist_v_incent
fin = fs.loc[fs.finalscore.notnull() & fs.arm.isin([1, 2])]
panels = []
for i, arm in enumerate((1, 2)):
    c = fin.loc[fin.arm == arm, "videos_incent_counts_u"].value_counts().reindex(range(49), fill_value=0)
    panels.append(dict(
        title=f"{'AB'[i]}. {F.ARM_NAME[arm]}", row=i, col=0, xlabel="Incentive-eligible unique videos watched",
        ylabel="Students", x=[-0.5, 48.5], y=[0, None], ydec=0, xdec=0, xticks=[0, 10, 20, 30, 40, 48],
        vlines=[dict(x=39.5, label="")],
        layers=[dict(type="bars", s=key[arm], x=r4(np.arange(49) - 0.5), w=1, y=r4(c.values))]))
write_chart("hist_v_incent", dict(series={k: ARMS[k] for k in ("ctrl", "incent")}, cols=1, panels=panels))

# hist_maxweek
dd = wk.loc[wk.finalscore.notnull() & wk.arm.isin([1, 2])]
ks = ["id", "year", "arm"]
panels = []
for i, (title, s_) in enumerate([
    ("A. Videos, any week", dd.groupby(ks)["videos"].max()),
    ("B. Unique videos, any week", dd.groupby(ks)["videosu"].max()),
    ("C. Videos, before midterm 2", dd[dd.weekoy.between(0, 3)].groupby(ks)["videos"].max()),
    ("D. Videos, after midterm 2", dd[dd.weekoy >= 4].groupby(ks)["videos"].max()),
]):
    s_ = s_.reset_index()
    v = s_.iloc[:, -1]
    edges = np.arange(0, v.max() + 3, 2)
    layers = []
    for arm in (1, 2):
        cnt, _ = np.histogram(v[s_.arm == arm], bins=edges)
        layers.append(dict(type="bars", s=key[arm], x=r4(edges[:-1]), w=2, y=r4(cnt)))
    panels.append(dict(
        title=title, row=i // 2, col=i % 2, xlabel="Most videos watched in one week", ylabel="Students",
        x=[0, float(edges[-1])], y=[0, None], ydec=0, xdec=0, layers=layers))
write_chart("hist_maxweek", dict(series={k: ARMS[k] for k in ("ctrl", "incent")}, cols=2, panels=panels))

# lpolymid2
d = fs.loc[fs.mid2scorestd.notnull() & fs.mid1scorestd.between(-3, 2)].copy()
d["arm2"] = np.where(d.arm == 2, 2, 1)
panels = []
for j, (name, s_) in enumerate([
    ("All students", d),
    ("Matched pairs", d[(d.bothpairs_mid2 == 1) | (d.mid1scorestd > 0)]),
]):
    for i, (yvar, ylab, yr, dec) in enumerate([
        ("videos_mid2_u", "Unique videos", [0, 65], 1),
        ("mid2scorestd", "Midterm 2 score", [-2, 3], 2),
    ]):
        layers = []
        for arm in (2, 1):
            g = s_[s_.arm2 == arm]
            grid = np.linspace(g.mid1scorestd.min(), g.mid1scorestd.max(), 80)
            f, lo, hi = F.local_linear(g.mid1scorestd, g[yvar], grid, 0.9)
            layers += [dict(type="band", s=key[arm], x=r4(grid), lo=r4(lo), hi=r4(hi)),
                       dict(type="line", s=key[arm], x=r4(grid), y=r4(f))]
        panels.append(dict(
            title=f"{'AB'[j]}. {name}" if i == 0 else "", row=i, col=j, xlabel="Midterm 1 score",
            ylabel=ylab, x=[-3, 2], y=yr, ydec=dec, xdec=2, vlines=[dict(x=0, label="")],
            xticks=list(range(-3, 3)), layers=layers))
write_chart("lpolymid2", dict(series={"incent": "Incentive", "ctrl": "Control"},
                              cols=2, panels=panels))

# lpolyscores (site only): exam scores along midterm 1 score, all students, midterm 2 and final
# side by side. Same local-linear fits as the score rows of the paper's lpolymid2 / lpolyfinal.
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

panels = []
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for j, (title, yvar) in enumerate([("A. Midterm 2", "mid2scorestd"), ("B. Final exam", "finalscorestd")]):
    s_ = fs.loc[fs[yvar].notnull() & fs.mid1scorestd.between(-3, 2)].copy()
    s_["arm2"] = np.where(s_.arm == 2, 2, 1)
    layers = []
    for arm in (2, 1):
        g = s_[s_.arm2 == arm]
        grid = np.linspace(g.mid1scorestd.min(), g.mid1scorestd.max(), 80)
        f, lo, hi = F.local_linear(g.mid1scorestd, g[yvar], grid, 0.9)
        layers += [dict(type="band", s=key[arm], x=r4(grid), lo=r4(lo), hi=r4(hi)),
                   dict(type="line", s=key[arm], x=r4(grid), y=r4(f))]
        ax = axes[j]
        ax.fill_between(grid, lo, hi, alpha=0.15, color="C0" if arm == 2 else "C1", lw=0)
        ax.plot(grid, f, color="C0" if arm == 2 else "C1", ls="-" if arm == 2 else "--",
                label="Incentive" if arm == 2 else "Control")
    panels.append(dict(
        title=title, row=0, col=j, xlabel="Midterm 1 score", ylabel="Exam score (SD)",
        x=[-3, 2], y=[-2, 3], ydec=2, xdec=2, vlines=[dict(x=0, label="")],
        xticks=list(range(-3, 3)), layers=layers))
    axes[j].set(title=title, xlabel="Midterm 1 score", xlim=(-3, 2), ylim=(-2, 3))
    axes[j].axvline(0, color="grey", lw=0.8)
axes[0].set_ylabel("Exam score (SD)")
axes[0].legend(frameon=False)
fig.tight_layout()
fig.savefig(FIG / "lpolyscores.png", dpi=200)
plt.close(fig)
write_chart("lpolyscores", dict(series={"incent": "Incentive", "ctrl": "Control"}, cols=2, panels=panels))

# bar_uviews (Appendix Figures A3-A5): per-video watch rates by arm, one view per x-axis.
# Panels split incentivized from non-incentivized videos; dumbbell layer per video.
vids = pd.read_csv(GEN / "video_watch_rates.csv")
vids["title"] = vids["title"].str.replace(r"\s+", " ", regex=True).str.strip()
GROUPS = [(0, "A. Not incentivized"), (1, "B. Incentivized")]


def dumbbell(s, x):
    return dict(
        type="dumbbell", s0="ctrl", s1="incent", x=r4(x),
        y0=r4(100 * s.control), y1=r4(100 * s.incentive),
        labels=s.title.tolist(),
        info=[f"Week {w} · {d:.1f} min" for w, d in zip(s.week, s.duration_min)],
    )


def rate_panel(col, title, xlabel, x, layer, **kw):
    return dict(title=title, row=0, col=col, xlabel=xlabel, ylabel="Students who watched video",
                x=x, y=[0, 100], ydec=0, ysuf="%", layers=[layer], **kw)


by_rate, by_week, by_runtime, w_rate, w_week = [], [], [], [], []
for col, (g, title) in enumerate(GROUPS):
    s = vids[vids.incent == g].sort_values("control").reset_index(drop=True)
    x = np.arange(1, len(s) + 1)
    by_rate.append(rate_panel(col, title, "Videos, by Control watch rate", [0, len(s) + 1],
                              dumbbell(s, x), xticks=[]))
    w_rate.append(len(s) + 1)

    s = vids[vids.incent == g].sort_values(["week", "control"]).reset_index(drop=True)
    gap, pos, xs, ticks, spans = 1.5, 0.0, [], [], []
    for k, (wk, gw) in enumerate(s.groupby("week", sort=True)):
        idx = np.arange(len(gw)) + pos + 1
        xs.extend(idx)
        ticks.append((float(idx.mean()), str(wk)))
        if k % 2 == 1:
            spans.append(dict(x0=float(idx[0] - gap / 2), x1=float(idx[-1] + gap / 2)))
        pos = idx[-1] + gap
    lo, hi = 1 - gap / 2, pos - gap / 2
    by_week.append(rate_panel(col, title, "Week of quarter (syllabus)", [lo, hi], dumbbell(s, xs),
                              xticks=[t for t, _ in ticks], xticklabels=[l for _, l in ticks],
                              spans=spans))
    w_week.append(hi - lo)

    s = vids[vids.incent == g].sort_values("duration_min").reset_index(drop=True)
    by_runtime.append(rate_panel(col, title, "Video runtime (minutes)", [0, 30],
                                 dumbbell(s, s.duration_min), xdec=1))

write_chart("bar_uviews", dict(
    series={"incent": "Incentive", "ctrl": "Control"}, cols=2,
    views=[
        dict(label="Control watch rate", colw=w_rate, panels=by_rate),
        dict(label="Week of quarter", colw=w_week, panels=by_week),
        dict(label="Video runtime", panels=by_runtime),
    ],
))

print(f"wrote charts to {CHARTS.relative_to(ROOT)}")

