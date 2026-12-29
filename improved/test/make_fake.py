"""Made-up files that look like the records the paper describes. None of these values is a value of the study.

    python3 test/make_fake.py <folder> [--n 300] [--seed 2479]

Writes survey_export.csv and sminfo_revenue.csv (raw, with blanks, hyphens and closed firms) and, for the tests only,
truth.csv (the analysis file under the default switches, built here from the generator's own values by separate code)
and truth_counts.tsv. The group sizes follow section 3.1 (300 answers, 211 created by 2015, 37 with a missing answer,
14 with no revenue). The effects of AI on growth are the generator's own numbers, not the paper's.
"""
import argparse
import os

import numpy as np
import pandas as pd

OWN_EFFECTS = {1: 0.0, 2: 0.04, 3: 0.08, 4: 0.15, 5: 0.30, 6: 0.45}   # ours, for test T4 only
PROVINCES = {"Seoul": .44, "Gyeonggi": .19, "Incheon": .03, "Daejeon": .08, "Chungbuk": .03, "Chungnam": .03,
             "Sejong": .01, "Busan": .04, "Daegu": .03, "Ulsan": .01, "Gyeongbuk": .03, "Gyeongnam": .02,
             "Gwangju": .02, "Jeonbuk": .02, "Jeonnam": .01, "Gangwon": .007, "Jeju": .003}
SYL = ["Han", "Bit", "Sol", "Dae", "Mi", "Rae", "Nu", "Ri", "Ga", "On", "Se", "Jin", "Hyun", "Bo", "Ra", "Da", "Woo"]
SUFFIX = ["Tech", "Soft", "Bio", "Lab", "Systems", "Networks", "Robotics", "Data", "Medical", "Mobility"]
SOURCES = ["angel", "accel", "vcdom", "vcfor"]


def make(n=300, seed=2479):
    rng = np.random.default_rng(seed)
    n_old = round(n * 211 / 300)
    n_miss = round(n * 37 / 300)
    n_closed = round(n * 14 / 300)
    ids = np.arange(1, n + 1)
    old = np.zeros(n, bool)
    old[rng.choice(n, n_old, replace=False)] = True
    est = np.where(old, rng.choice(np.arange(2000, 2016), n, p=np.linspace(1, 3, 16) / np.linspace(1, 3, 16).sum()),
                   rng.choice([2016, 2017, 2018, 2019], n))
    # names, some repeated across different firms; registration numbers never start with 0
    names = [rng.choice(SYL) + rng.choice(SYL).lower() + " " + rng.choice(SUFFIX) for _ in range(n)]
    brn = [f"{rng.integers(101, 700)}{rng.integers(10, 99)}{rng.integers(0, 100000):05d}" for _ in range(n)]
    assert len(set(brn)) == n
    level = rng.choice([1, 2, 3, 4, 5, 6], n, p=[.44, .08, .05, .12, .17, .14])
    items = np.zeros((n, 3), int)
    for i in range(n):
        top = rng.integers(0, 3)
        for j in range(3):
            items[i, j] = level[i] if j == top else rng.integers(1, level[i] + 1)
    prov = rng.choice(list(PROVINCES), n, p=np.array(list(PROVINCES.values())) / sum(PROVINCES.values()))
    ind = rng.choice(np.arange(1, 13), n, p=np.array([.17, .26, .10, .05, .05, .05, .06, .04, .04, .06, .04, .08]))
    db = np.where(rng.random(n) < 0.35 + 0.08 * level, rng.integers(3, 7, n), rng.integers(1, 3, n))
    cloud = np.where(rng.random(n) < 0.25 + 0.08 * level, rng.integers(3, 7, n), rng.integers(1, 3, n))
    erp = rng.integers(1, 7, n)
    emp_found = rng.integers(1, 60, n)
    emp14 = np.round(emp_found * np.exp(rng.normal(0.1, 0.3, n))).astype(int)
    emp15 = np.round(emp14 * np.exp(rng.normal(0.05, 0.2, n))).astype(int)
    sv = pd.DataFrame({
        "firm_id": ids, "biz_reg_no": [b[:3] + "-" + b[3:5] + "-" + b[5:] if rng.random() < .8 else b for b in brn],
        "firm_name": names, "est_year": est, "province": prov, "industry": ind,
        "ai_nlp": items[:, 0], "ai_cv": items[:, 1], "ai_ml": items[:, 2],
        "adopt_db": db, "adopt_cloud": cloud, "adopt_erp": erp, "rd_strategy": rng.integers(1, 8, n),
        "biz_model": rng.choice([1, 2, 3, 4], n, p=[.40, .50, .07, .03]),
        "biz_stage": rng.choice([1, 2, 3, 4, 5], n, p=[.12, .33, .45, .08, .02]),
        "valuation": rng.choice([1, 2, 3, 4, 5, 6], n, p=[.05, .12, .25, .25, .18, .15]),
        "firm_type": rng.choice([1, 2, 3, 4], n, p=[.82, .07, .08, .03]),
        "ceo_gender": rng.choice([1, 2], n, p=[.91, .09]), "ceo_age": rng.integers(25, 64, n),
        "ceo_prior": rng.choice([1, 2], n, p=[.26, .74]),
        "emp_found": emp_found, "emp_2014": emp14, "emp_2015": emp15,
    })
    sv = sv.astype(object)
    sv.loc[est > 2014, "emp_2014"] = ""        # not asked for firms founded later
    sv.loc[est > 2015, "emp_2015"] = ""
    fund = {}
    for src in SOURCES:
        got = rng.random(n) < (0.06 if src != "vcfor" else 0.02)
        yr = np.array([rng.integers(e, 2020) for e in est])
        amt = np.round(np.exp(rng.normal(0.5, 1.2, n)), 1)
        fund[src] = (got, yr, amt)
        sv[f"fund_{src}_year"] = np.where(got, yr, "")
        sv[f"fund_{src}_amt"] = np.where(got, amt, "")

    # missing answers among the old firms, in fields every column of the regression uses
    old_idx = np.flatnonzero(old)
    miss_idx = rng.choice(old_idx, n_miss, replace=False)
    fields = ["valuation", "ai_nlp", "ai_cv", "ai_ml", "ceo_age", "biz_stage", "firm_type", "province"]
    for i in miss_idx:
        for f in rng.choice(fields, rng.integers(1, 3), replace=False):
            sv.loc[i, f] = ""
    new_idx = np.flatnonzero(~old)
    for i in rng.choice(new_idx, max(1, len(new_idx) // 10), replace=False):
        sv.loc[i, "valuation"] = ""
    rest = np.setdiff1d(old_idx, miss_idx)
    closed = set(rng.choice(rest, n_closed, replace=False).tolist())

    # revenue (thousand won); closed firms stop before 2019, a few are absent
    effect = np.array([OWN_EFFECTS[k] for k in items.max(axis=1)])
    t0 = np.maximum(est, 2015)
    # outcome uses the true base-year funding (default switches) and the true dummies; see truth below
    lnf = np.zeros(n)
    base = np.where(est >= 2014, est, 2014)
    for src in SOURCES:
        got, yr, amt = fund[src]
        lnf += np.where(got & (yr <= base), amt, 0.0)
    lnf = np.log1p(lnf)
    g = 0.9 + effect + 0.1 * (db >= 3) + 0.05 * (cloud >= 3) + 0.05 * lnf + 0.02 * (ind % 3) + rng.normal(0, 0.35, n)
    rows = []
    for i in range(n):
        y0 = float(np.exp(rng.normal(12.5, 1.2)))
        last = 2019 if i not in closed else rng.choice([2014, 2016, 2017, 2018])
        for y in range(t0[i], last + 1):
            v = y0 * np.exp(g[i] * (y - t0[i]) + (rng.normal(0, 0.05) if t0[i] < y < 2019 else 0.0))
            rows.append((brn[i], names[i] + (" Co., Ltd." if i % 3 == 0 else ""), y, int(round(v))))
    for _ in range(max(10, n // 8)):   # firms in the database that did not answer the survey
        b = f"{rng.integers(101, 700)}{rng.integers(10, 99)}{rng.integers(0, 100000):05d}"
        if b in brn:
            continue
        nm = rng.choice(names)          # some share a name with a respondent
        for y in range(2015, 2020):
            rows.append((b, nm, y, int(np.exp(rng.normal(12.5, 1.5)))))
    rv = pd.DataFrame(rows, columns=["brn", "firm_name", "fiscal_year", "revenue"])
    rv = rv.sample(frac=1, random_state=seed).sort_values(["brn", "fiscal_year"], kind="stable").reset_index(drop=True)

    # truth under the default switches, from the generator's own values
    keep = old & ~np.isin(np.arange(n), miss_idx) & ~np.isin(np.arange(n), list(closed))
    rev = {(b, y): v for b, y, v in zip(rv.brn, rv.fiscal_year, rv.revenue)}
    growth = np.array([(np.log(rev[(brn[i], 2019)]) - np.log(rev[(brn[i], t0[i])])) / (2019 - t0[i])
                       if keep[i] else np.nan for i in range(n)])
    emp_base = np.where(est >= 2014, emp_found, emp14)
    size = pd.cut(emp_base, [-1, 10, 20, 30, 40, 10 ** 9], labels=["le10", "11-20", "21-30", "31-40", "41+"]).astype(str)
    reg = np.select([np.isin(prov, ["Seoul", "Gyeonggi"]), prov == "Daejeon"], ["capital", "daejeon"], "other")
    truth = pd.DataFrame({
        "firm_id": ids, "growth": growth, "ai_any": items.max(axis=1), "ai_nlp": items[:, 0], "ai_cv": items[:, 1],
        "ai_ml": items[:, 2], "firm_age": 2019 - est, "ceo_male": (sv.ceo_gender == 1).astype(float),
        "ceo_age": pd.to_numeric(sv.ceo_age, errors="coerce"), "ceo_prior": (sv.ceo_prior == 1).astype(float),
        "db": (db > 2).astype(float), "cloud": (cloud > 2).astype(float), "erp": (erp > 3).astype(float),
        "ln_funding": lnf, "biz_stage": sv.biz_stage.astype(str), "valuation": sv.valuation.astype(str),
        "biz_model": sv.biz_model.astype(str), "firm_type": sv.firm_type.astype(str), "size_group": size,
        "industry": ind.astype(str), "region": reg,
    })[keep].reset_index(drop=True)
    counts = [("survey answers", n), ("created in 2015 or before", int(old.sum())),
              ("no missing answer", int(old.sum()) - n_miss), ("revenue observed", int(keep.sum()))]
    return sv, rv, truth, counts


def write(folder, n=300, seed=2479):
    os.makedirs(folder, exist_ok=True)
    sv, rv, truth, counts = make(n, seed)
    sv.to_csv(os.path.join(folder, "survey_export.csv"), index=False)
    rv.to_csv(os.path.join(folder, "sminfo_revenue.csv"), index=False)
    truth.to_csv(os.path.join(folder, "truth.csv"), index=False)
    pd.DataFrame(counts, columns=["step", "n"]).to_csv(os.path.join(folder, "truth_counts.tsv"), sep="\t", index=False)
    return folder


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=2479)
    a = ap.parse_args()
    write(a.folder, a.n, a.seed)
    print(f"made-up files written to {a.folder}")
