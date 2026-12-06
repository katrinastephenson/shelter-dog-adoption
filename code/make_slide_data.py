"""Build the data block for slides/index.html from the analysis file and the SAS results."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "shelter_dogs.csv"
DEFAULT_PAGE = ROOT / "index.html" if (ROOT / "index.html").exists() else ROOT / "slides" / "index.html"
PAGE = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PAGE
MAX_DAY = 180

d = pd.read_csv(CSV)


def km_curve(g):
    """Cumulative probability of adoption at days 0..MAX_DAY and the median day."""
    t = g.groupby("time").adopted.agg(["sum", "size"])
    at_risk = len(g) - t["size"].cumsum().shift(fill_value=0)
    surv = (1 - t["sum"] / at_risk).cumprod()
    days = np.arange(0, MAX_DAY + 1)
    s = surv.reindex(surv.index.union(days)).ffill().fillna(1.0).reindex(days)
    below = surv[surv < 0.5]
    median = float(below.index.min()) if len(below) else None
    return [round(1 - v, 4) for v in s], median


def km_block(col, levels, labels=None):
    out = []
    for i, lv in enumerate(levels):
        g = d[d[col] == lv]
        curve, med = km_curve(g)
        out.append({"label": (labels or levels)[i], "n": int(len(g)),
                    "events": int(g.adopted.sum()), "median": med, "f": curve})
    return out


n = len(d)
outcome_groups = [
    ("Adoption", ["Adoption"]), ("Return to owner", ["Return to Owner"]),
    ("Transfer", ["Transfer"]), ("Euthanasia, died, or other", ["Euthanasia", "Died/Other"]),
    ("Still in shelter", ["Still in shelter"])]
outcomes = [{"label": lab, "n": int(d.outcome.isin(keys).sum()),
             "pct": round(float(d.outcome.isin(keys).mean() * 100), 1)} for lab, keys in outcome_groups]

size_rows = []
for s in ["Small", "Medium", "Large"]:
    g = d[d["size"] == s]
    size_rows.append({"label": s, "n": int(len(g)),
                      "adopted": round(float((g.outcome == "Adoption").mean() * 100), 1),
                      "transfer": round(float((g.outcome == "Transfer").mean() * 100), 1),
                      "returned": round(float((g.outcome == "Return to Owner").mean() * 100), 1),
                      "median": km_curve(g)[1]})

breed_rows = []
for s, lab in [("Pit bull type", "Pit bull type"), ("Labrador retriever", "Labrador"), ("Chihuahua", "Chihuahua"),
               ("German shepherd", "German shepherd"), ("Other", "Other breeds")]:
    g = d[d["breed_group"] == s]
    breed_rows.append({"label": lab, "n": int(len(g)),
                       "adopted": round(float((g.outcome == "Adoption").mean() * 100), 1),
                       "transfer": round(float((g.outcome == "Transfer").mean() * 100), 1),
                       "returned": round(float((g.outcome == "Return to Owner").mean() * 100), 1),
                       "median": km_curve(g)[1]})

all_curve, all_median = km_curve(d)


def daily_hazard(g, days=30):
    """Life-table conditional probability of adoption in [day, day+1), actuarial method."""
    out = []
    for day in range(days):
        at_start = int((g.time >= day).sum())
        in_day = g[(g.time >= day) & (g.time < day + 1)]
        events = int(in_day.adopted.sum())
        censored = len(in_day) - events
        out.append(round(events / (at_start - censored / 2), 5))
    return out


hazard_type = [{"label": lab, "n": int((d.intake_type == key).sum()),
                "q": daily_hazard(d[d.intake_type == key])}
               for key, lab in [("Stray", "Stray"), ("Owner Surrender", "Owner surrender"),
                                ("Public Assist", "Public assist")]]
early = d[(d.adopted == 1) & (d.time < 4)]

data = {
    "n": n,
    "events": int(d.adopted.sum()),
    "median_all": all_median,
    "outcomes": outcomes,
    "size": size_rows,
    "breed_rows": breed_rows,
    # Computed from the analysis file (not in the SAS output): daily hazard by intake type.
    "hazard_type": hazard_type,
    "early_adoptions": {"total": int(len(early)), "owner": int((early.intake_type == "Owner Surrender").sum())},
    "km": {
        "age": km_block("age_group", ["<1 year", "1-2 years", "3-7 years", "8+ years"],
                        ["Under 1 year", "1–2 years", "3–7 years", "8+ years"]),
        "condition": km_block("intake_condition", ["Normal", "Sick", "Injured", "Other"]),
        "size": km_block("size", ["Small", "Large", "Medium"]),
        "breed": km_block("breed_group", ["Chihuahua", "German shepherd", "Other", "Labrador retriever", "Pit bull type"],
                          ["Chihuahua", "German shepherd", "Other breeds", "Labrador retriever", "Pit bull type"]),
    },
    # The values below are copied from the SAS results (STA7719_Project-results.html).
    "logrank": {"age": [4370.8, 3], "condition": [1170.4, 3], "size": [2547.1, 2]},
    # PROC LIFETEST METHOD=LT: conditional probability of adoption in [day, day+1).
    "hazard": [0.00155, 0.00881, 0.0134, 0.0131, 0.1099, 0.0846, 0.0709, 0.0599, 0.0495, 0.0418,
               0.0377, 0.0352, 0.0311, 0.0305, 0.0278, 0.0267, 0.0230, 0.0244, 0.0227, 0.0222,
               0.0217, 0.0223, 0.0246, 0.0183, 0.0187, 0.0175, 0.0197, 0.0179, 0.0198, 0.0197],
    "parametric": [["Lognormal", 155504.9], ["Log-logistic", 158018.4], ["Weibull", 168529.3], ["Exponential", 173266.9]],
    # PROC CORR: Schoenfeld residuals vs ranked adoption time, breed model.
    "schoenfeld": [
        ["Owner surrender", -0.153, "strata"], ["Intake period 2022–2025", 0.139, "strata"],
        ["Public assist", 0.126, "strata"], ["Injured", 0.097, "split"], ["Other condition", 0.093, "split"],
        ["Pit bull type", 0.081, "keep"], ["Chihuahua", -0.056, "keep"], ["Age under 1 year", -0.053, "keep"],
        ["Mixed breed", -0.051, "keep"], ["Sick", 0.050, "split"], ["German shepherd", 0.045, "keep"],
        ["Spayed or neutered", -0.041, "keep"], ["Intake period 2020–2021", 0.021, "strata"],
        ["Labrador retriever", 0.015, "keep"], ["Age 3–7 years", 0.011, "keep"],
        ["Male sex", 0.007, "keep"], ["Age 8+ years", 0.003, "keep"]],
    "aic": [["Age group", 791053.56], ["+ intake condition", 789145.16],
            ["+ intake type, intake period, breed group, sex", 783276.58],
            ["+ spay/neuter status, mixed breed", 783162.50]],
    "aic_size": 783474.70,
    # PROC PHREG final models: hazard ratio, lower and upper 95% limits.
    "hr": {
        "breed": [
            ["h", "Age at intake (vs 1–2 years)"],
            ["Under 1 year", 1.648, 1.610, 1.686], ["3–7 years", 0.749, 0.726, 0.773], ["8+ years", 0.607, 0.574, 0.641],
            ["h", "Breed group (vs other breeds)"],
            ["Chihuahua", 1.291, 1.251, 1.333], ["German shepherd", 0.984, 0.949, 1.021],
            ["Labrador retriever", 0.816, 0.793, 0.840], ["Pit bull type", 0.514, 0.499, 0.530],
            ["h", "Other characteristics"],
            ["Male (vs female)", 0.909, 0.891, 0.927], ["Spayed or neutered", 0.980, 0.950, 1.010],
            ["Mixed breed", 0.864, 0.842, 0.887]],
        "size": [
            ["h", "Age at intake (vs 1–2 years)"],
            ["Under 1 year", 1.746, 1.706, 1.786], ["3–7 years", 0.744, 0.721, 0.768], ["8+ years", 0.587, 0.555, 0.620],
            ["h", "Size (vs large)"],
            ["Small", 1.675, 1.633, 1.718], ["Medium", 0.836, 0.817, 0.856],
            ["h", "Other characteristics"],
            ["Male (vs female)", 0.908, 0.891, 0.927], ["Spayed or neutered", 1.021, 0.990, 1.052],
            ["Mixed breed", 0.895, 0.872, 0.919]],
    },
    "condition": [
        {"label": "Injured", "early": [0.278, 0.253, 0.305], "late": [0.696, 0.657, 0.738]},
        {"label": "Sick", "early": [0.493, 0.445, 0.546], "late": [0.871, 0.800, 0.948]},
        {"label": "Other", "early": [0.129, 0.109, 0.153], "late": [0.654, 0.607, 0.706]}],
}

page = PAGE.read_text(encoding="utf-8")
block = "/*DATA-START*/" + json.dumps(data, separators=(",", ":")) + "/*DATA-END*/"
page, count = re.subn(r"/\*DATA-START\*/.*?/\*DATA-END\*/", lambda _: block, page, flags=re.S)
assert count == 1, "data markers not found"
PAGE.write_text(page, encoding="utf-8")
print(f"wrote data block: {len(block):,} characters; {n:,} dogs; overall median {all_median}")
