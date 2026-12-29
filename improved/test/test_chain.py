"""Tests of the chain on made-up files only. None of these numbers is a number of the study.

    python3 test/test_chain.py

T1 the analysis file built from the raw made-up files equals the generator's truth file (same firms, same values).
T2 our OLS coefficients and HC1 errors equal statsmodels on the truth file (Table 5 columns 1 to 4, Table 4 columns 1 to 4).
T3 the counts at each sample step equal the generator's own counts.
T4 on a large made-up sample (30,000 answers), the Table 5 column (1) estimates lie within 4 standard errors of the
   generator's own effects (values of ours, not of the paper).
T5 run_all.py: exit 0 on good files, 2 when an input is missing; the target comparison passes on its own rounded output
   and fails when a target is moved 5 percent.
Planted errors (a) to (h) of the frozen note: each must make T1, T2, T3 or the run fail.
Writes test/results.txt. Exit 0 when every test passed and every planted error was caught.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
sys.path.insert(0, HERE)
import chain  # noqa: E402
import make_fake  # noqa: E402

SETTINGS = os.path.join(ROOT, "code", "settings.tsv")
COLUMNS = os.path.join(ROOT, "code", "columns.tsv")
NUMV = ["growth", "ai_any", "ai_nlp", "ai_cv", "ai_ml"] + chain.NUMERIC
CATV = chain.CATEGORICAL


def build(folder, overrides=()):
    sw, _ = chain.read_settings(SETTINGS, overrides)
    s, r, src = chain.load(folder, COLUMNS)
    a, log = chain.build_analysis(s, r, src, sw)
    return a, log, sw


def t1(a, truth):
    if len(a) != len(truth) or set(a.firm_id.astype(int)) != set(truth.firm_id.astype(int)):
        return False, f"firms: ours {len(a)}, truth {len(truth)}"
    x = a.assign(firm_id=a.firm_id.astype(int)).set_index("firm_id").loc[truth.firm_id.astype(int)]
    t = truth.set_index("firm_id")
    worst = 0.0
    for v in CATV:
        if not (x[v].astype(str).to_numpy() == t[v].astype(str).to_numpy()).all():
            return False, f"{v} differs"
    for v in NUMV:
        worst = max(worst, float(np.max(np.abs(x[v].astype(float).to_numpy() - t[v].astype(float).to_numpy()))))
    return worst < 1e-9, f"{len(a)} firms, largest difference {worst:.2e}"


def statsmodels_route(truth, se="HC1"):
    """Independent route: formula with C() dummies; Table 3's base size group set by Treatment."""
    d = truth.copy()
    out = {}
    for t, kind in [("Table 5", "levels"), ("Table 4", "any")]:
        for i, (name, col) in enumerate(chain.SPECS, start=1):
            if kind == "levels":
                for k in chain.AI_LEVELS:
                    d[f"L{k}"] = (d[col] == k).astype(float)
                lhs = " + ".join(f"L{k}" for k in chain.AI_LEVELS)
            else:
                d["ANY"] = (d[col] > 2).astype(float)
                lhs = "ANY"
            f = (f"growth ~ {lhs} + firm_age + ceo_male + ceo_age + ceo_prior + db + cloud + erp + ln_funding"
                 " + C(biz_stage) + C(valuation) + C(biz_model) + C(firm_type) + C(size_group, Treatment('le10'))"
                 " + C(industry) + C(region)")
            m = smf.ols(f, d).fit(cov_type=se) if se != "classical" else smf.ols(f, d).fit()
            if kind == "levels":
                for k in chain.AI_LEVELS:
                    out[(t, f"({i}) {name}", chain.AI_LABELS[k])] = (m.params[f"L{k}"], m.bse[f"L{k}"])
            else:
                out[(t, f"({i}) {name}", "AI adoption")] = (m.params["ANY"], m.bse["ANY"])
    return out


def t2(est, ref):
    gb = gs = 0.0
    for _, r in est.iterrows():
        b, s = ref[(r.table, r.column, r.term)]
        gb = max(gb, abs(r.coef - b))
        gs = max(gs, abs(r.se / s - 1))
    return gb < 1e-8 and gs < 1e-6, f"largest coefficient gap {gb:.2e}, largest relative SE gap {gs:.2e}"


def t3(log, counts):
    ours = [n for _, n in log]
    theirs = counts.n.tolist()
    return ours == theirs, f"ours {ours}, generator {theirs}"


def main():
    res = []
    work = tempfile.mkdtemp(prefix="t2479-", dir=ROOT)
    fake = make_fake.write(os.path.join(work, "fake"), 300, 2479)
    truth = pd.read_csv(os.path.join(fake, "truth.csv"), dtype={c: str for c in CATV})
    counts = pd.read_csv(os.path.join(fake, "truth_counts.tsv"), sep="\t")
    ref = statsmodels_route(truth)

    def check(a, log, sw):
        o1, d1 = t1(a, truth)
        o3, d3 = t3(log, counts)
        try:
            est = chain.estimate(a, sw)
            o2, d2 = t2(est, ref)
        except Exception as e:  # noqa: BLE001
            o2, d2 = False, f"estimate stopped: {e}"
        return (o1, d1), (o2, d2), (o3, d3)

    a, log, sw = build(fake)
    (o1, d1), (o2, d2), (o3, d3) = check(a, log, sw)
    res.append(("T1 analysis file equals truth", o1, d1))
    res.append(("T2 OLS and HC1 equal statsmodels on truth", o2, d2))
    res.append(("T3 sample counts equal the generator's", o3, d3))

    big = make_fake.write(os.path.join(work, "big"), 30000, 7)
    ab, _, swb = build(big)
    est = chain.estimate(ab, swb)
    e1 = est[(est.table == "Table 5") & (est.column == "(1) any")]
    own = {chain.AI_LABELS[k]: make_fake.OWN_EFFECTS[k] for k in chain.AI_LEVELS}
    z = [(r.coef - own[r.term]) / r.se for _, r in e1.iterrows()]
    res.append(("T4 large made-up sample recovers the generator's own effects", max(abs(v) for v in z) < 4,
                f"n {len(ab)}, z-scores " + ", ".join(f"{v:.2f}" for v in z)))

    run = [sys.executable, os.path.join(ROOT, "code", "run_all.py")]
    outd = os.path.join(work, "out")
    c0 = subprocess.run(run + [fake, "--out", outd, "--made-up"], capture_output=True).returncode
    empty = os.path.join(work, "empty")
    os.makedirs(empty)
    c2 = subprocess.run(run + [empty, "--out", outd], capture_output=True).returncode
    # targets from our own rounded output must pass; moved 5 percent they must fail
    tab = pd.read_csv(os.path.join(outd, "tables.tsv"), sep="\t")
    tg = pd.read_csv(os.path.join(HERE, "targets.tsv"), sep="\t", dtype=str)
    own_t = tg.copy()
    own_t["printed"] = [f"{tab[(tab.table == r.table) & (tab.column == r.column) & (tab.term == r.term)].coef.iloc[0]:.3f}"
                        for _, r in tg.iterrows()]
    moved = own_t.copy()
    moved["printed"] = [f"{float(v) * 1.05:.3f}" for v in own_t.printed]
    p1, p2 = os.path.join(work, "own.tsv"), os.path.join(work, "moved.tsv")
    own_t.to_csv(p1, sep="\t", index=False)
    moved.to_csv(p2, sep="\t", index=False)
    cp = subprocess.run(run + [fake, "--out", outd, "--targets", p1], capture_output=True).returncode
    cm = subprocess.run(run + [fake, "--out", outd, "--targets", p2], capture_output=True).returncode
    res.append(("T5 run_all: 0 good, 2 missing, own targets pass, moved targets fail",
                (c0, c2, cp, cm) == (0, 2, 0, 1), f"exit codes {c0}, {c2}, {cp}, {cm}"))

    # planted errors
    planted = []

    def plant(label, fn, overrides=()):
        try:
            if fn is not None:
                saved = {k: getattr(chain, k) for k in fn}
                for k, v in fn.items():
                    setattr(chain, k, v)
            sw_p, _ = chain.read_settings(SETTINGS, overrides)
            s, r, src = chain.load(fake, COLUMNS)
            ap, lp = chain.build_analysis(s, r, src, sw_p)
            (q1, e1_), (q2, e2_), (q3, e3_) = check(ap, lp, sw_p)
            caught = not (q1 and q2 and q3)
            detail = f"T1 {'passed' if q1 else 'FAILED'} ({e1_}); T2 {'passed' if q2 else 'FAILED'} ({e2_}); " \
                     f"T3 {'passed' if q3 else 'FAILED'} ({e3_})"
        except Exception as e:  # noqa: BLE001
            caught, detail = True, f"run stopped: {e}"
        finally:
            if fn is not None:
                for k, v in saved.items():
                    setattr(chain, k, v)
        planted.append((label, caught, detail))

    plant("(a) created before 2015 instead of in 2015 or before", None, ["cutoff_year=2014"])
    plant("(b) AI intensity as the rounded mean of the three items", {
        "ai_intensity": lambda items: items.mean(axis=1, skipna=False).round()})
    orig_norm = chain.norm_brn
    plant("(c) revenue joined on firm name", {
        "merge_keys": lambda s, r: (s["name"], r["name"])})
    plant("(d) growth from 2018 revenue", None, ["revenue_year_end=2018"])
    plant("(e) testing counted as adoption in Table 4", {
        "any_ai": lambda x: (x >= 2).astype(float)})
    plant("(f) classical standard errors", None, ["se_type=classical"])
    plant("(g) ERP from any adoption", None, ["erp_min_category=3"])
    plant("(h) survey key kept with its hyphens", {
        "merge_keys": lambda s, r: (s["brn"].astype(str).str.strip(), r["brn"].map(orig_norm))})

    ok_all = all(o for _, o, _ in res) and all(c for _, c, _ in planted)
    with open(os.path.join(HERE, "results.txt"), "w") as f:
        f.write("Tests on made-up files (test/make_fake.py, seed 2479; T4 seed 7). No number here is a number of the study.\n")
        for name, o, d in res:
            f.write(f"{'PASSED' if o else 'FAILED'}\t{name}\t{d}\n")
        for name, c, d in planted:
            f.write(f"{'CAUGHT' if c else 'NOT CAUGHT'}\tplanted {name}\t{d}\n")
    print(open(os.path.join(HERE, "results.txt")).read())
    import shutil
    shutil.rmtree(work)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
