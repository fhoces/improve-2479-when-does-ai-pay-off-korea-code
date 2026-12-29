"""Chain of the study, written from the paper: survey export + revenue file -> analysis file -> Tables 4 and 5.

Lee, Kim, Choi and Kim (2022), "When does AI pay off?", Technovation 118, 102590.
Every open choice is a switch in code/settings.tsv; every column name is read from code/columns.tsv.
Nothing of the authors is in this file: their data are private and they posted no code.
"""
import csv
import os
import re

import numpy as np
import pandas as pd

AI_ITEMS = ["ai_nlp", "ai_cv", "ai_ml"]
AI_LEVELS = [2, 3, 4, 5, 6]
AI_LABELS = {2: "Testing", 3: "Adopt 0%-5%", 4: "Adopt 5%-25%", 5: "Adopt 25%-50%", 6: "Adopt 50% or more"}
SPECS = [("any", "ai_any"), ("nlp", "ai_nlp"), ("cv", "ai_cv"), ("ml", "ai_ml")]
CATEGORICAL = ["biz_stage", "valuation", "biz_model", "firm_type", "size_group", "industry", "region"]
NUMERIC = ["firm_age", "ceo_male", "ceo_age", "ceo_prior", "db", "cloud", "erp", "ln_funding"]
SURVEY_NEEDED = ["est_year", "province", "industry", "ai_nlp", "ai_cv", "ai_ml", "db", "cloud", "erp", "biz_model",
                 "biz_stage", "valuation", "firm_type", "ceo_gender", "ceo_age", "ceo_prior"]
LISTED_ONLY = ["valuation", "ai_nlp", "ai_cv", "ai_ml"]


class InputError(Exception):
    pass


def read_settings(path, overrides=()):
    sw, place = {}, {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            sw[row["switch"]] = row["default"]
            place[row["switch"]] = row["place in the paper"]
    for o in overrides:
        k, v = o.split("=", 1)
        if k not in sw:
            raise KeyError(f"unknown switch {k}")
        sw[k] = v
    return sw, place


def read_columns(path):
    cols = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            cols[row["role"]] = row["column"]
    return cols


def norm_brn(s):
    """Business registration number as 10 digits of text; hyphens and spaces removed."""
    if pd.isna(s):
        return np.nan
    d = re.sub(r"\D", "", str(s))
    return d if len(d) == 10 else np.nan


def load(folder, columns_path):
    cols = read_columns(columns_path)
    paths = {k: os.path.join(folder, f) for k, f in [("survey", "survey_export.csv"), ("sminfo", "sminfo_revenue.csv")]}
    for k, p in paths.items():
        if not os.path.exists(p):
            raise InputError(f"missing input: {os.path.basename(p)} ({k}) in {folder}")
    sv = pd.read_csv(paths["survey"], dtype=str, keep_default_na=False, na_values=[""])
    rv = pd.read_csv(paths["sminfo"], dtype=str, keep_default_na=False, na_values=[""])
    need_s = [c for r, c in cols.items() if not r.startswith("r_") and r != "fund_sources"]
    need_r = [c for r, c in cols.items() if r.startswith("r_")]
    for name, df, need in [("survey", sv, need_s), ("sminfo", rv, need_r)]:
        miss = [c for c in need if c not in df.columns]
        if miss:
            raise InputError(f"{name}: columns not found: {miss}")
    # rename to roles
    s = pd.DataFrame({r: sv[c] for r, c in cols.items() if not r.startswith("r_") and r != "fund_sources"})
    for src in cols["fund_sources"].split("|"):
        for part in ("year", "amt"):
            c = f"fund_{src}_{part}"
            if c not in sv.columns:
                raise InputError(f"survey: column {c} not found")
            s[c] = sv[c]
    r = pd.DataFrame({"brn": rv[cols["r_brn"]], "name": rv[cols["r_name"]],
                      "year": rv[cols["r_year"]], "revenue": rv[cols["r_revenue"]]})
    return s, r, cols["fund_sources"].split("|")


def need_rows(s, step, k=60):
    if len(s) < k:
        raise InputError(f"only {len(s)} firms left after {step}; check the inputs and switches")


def ai_intensity(items):
    """Section 3.2.1: the highest of the three six-category answers."""
    return items.max(axis=1, skipna=False)


def any_ai(intensity):
    """Section 3.2.1: any adoption = categories 3 to 6 (testing is not adoption)."""
    return (intensity >= 3).astype(float)


def merge_keys(s, r):
    """Revenue is joined on the business registration number (our choice; the paper names no key)."""
    return s["brn"].map(norm_brn), r["brn"].map(norm_brn)


def num(x):
    return pd.to_numeric(x, errors="coerce")


def region_of(p, sw):
    p = str(p).strip().lower()
    capital = {"seoul", "gyeonggi"} | ({"incheon"} if sw["incheon"] == "capital" else set())
    dj = {"daejeon"} | ({"chungbuk", "chungnam", "sejong"} if sw["region_daejeon"] == "daejeon_chungcheong" else set())
    if p in capital:
        return "capital"
    if p in dj:
        return "daejeon"
    return "other"


def size_group(n, sw):
    if pd.isna(n):
        return np.nan
    if sw["size_groups"] == "table3":
        edges = [(10, "le10"), (20, "11-20"), (30, "21-30"), (40, "31-40")]
        top = "41+"
    else:
        edges = [(10, "le10"), (15, "11-15"), (20, "16-20"), (30, "21-30")]
        top = "31+"
    for e, lab in edges:
        if n <= e:
            return lab
    return top


def build_analysis(s, r, sources, sw):
    """Returns (analysis frame, sample log list of (step, count))."""
    log = []
    s = s.copy()
    log.append(("survey answers", len(s)))
    s["est_year"] = num(s["est_year"])
    cutoff = int(sw["cutoff_year"])
    s = s[s["est_year"] <= cutoff].copy()
    log.append((f"created in {cutoff} or before", len(s)))

    # variables from the survey
    for c in ["industry", "biz_model", "biz_stage", "valuation", "firm_type"]:
        s[c] = num(s[c])
    for c in AI_ITEMS + ["db", "cloud", "erp", "ceo_age"]:
        s[c] = num(s[c])
    s["ai_any"] = ai_intensity(s[AI_ITEMS])
    s["db_d"] = (s["db"] >= 3).astype(float).where(s["db"].notna())
    s["cloud_d"] = (s["cloud"] >= 3).astype(float).where(s["cloud"].notna())
    s["erp_d"] = (s["erp"] >= int(sw["erp_min_category"])).astype(float).where(s["erp"].notna())
    g = num(s["ceo_gender"])
    s["ceo_male"] = (g == 1).astype(float).where(g.isin([1, 2]))
    pr = num(s["ceo_prior"])
    s["ceo_prior_d"] = (pr == 1).astype(float).where(pr.isin([1, 2]))
    s["firm_age"] = int(sw["age_ref_year"]) - s["est_year"]
    s["region"] = s["province"].map(lambda p: region_of(p, sw)).where(s["province"].notna())

    # initial-year controls
    ib = int(sw["initial_base_year"])
    s["base_year"] = s["est_year"].where(s["est_year"] >= ib, ib)
    emp = pd.Series(np.nan, index=s.index)
    use_found = s["base_year"] == s["est_year"]
    emp[use_found] = num(s.loc[use_found, "emp_found"])
    for y in (2014, 2015):
        m = (~use_found) & (s["base_year"] == y)
        emp[m] = num(s.loc[m, f"emp_{y}"])
    s["emp_base"] = emp
    s["size_group"] = s["emp_base"].map(lambda n: size_group(n, sw))
    total = pd.Series(0.0, index=s.index)
    fund_missing = pd.Series(False, index=s.index)
    for src in sources:
        yr = num(s[f"fund_{src}_year"])
        amt = num(s[f"fund_{src}_amt"]) / float(sw["funding_divisor"])
        if sw["funding_blank"] == "missing":
            fund_missing |= amt.isna()
        if sw["funding_window"] == "through_base_year":
            ok = yr <= s["base_year"]
        else:
            ok = yr == s["base_year"]
        total += amt.where(ok & amt.notna(), 0.0)
    s["funding"] = total.where(~fund_missing)
    if sw["funding_transform"] == "ln1p":
        s["ln_funding"] = np.log1p(s["funding"])
    else:   # ln: firms with no funding have no value and leave the sample
        s["ln_funding"] = np.log(s["funding"].where(s["funding"] > 0))

    # drop missing answers
    full = ["industry", "region", "ai_nlp", "ai_cv", "ai_ml", "db_d", "cloud_d", "erp_d", "biz_model", "biz_stage",
         "valuation", "firm_type", "ceo_male", "ceo_age", "ceo_prior_d", "firm_age", "size_group", "ln_funding"]
    check = (["valuation"] + AI_ITEMS) if sw["missing_rule"] == "listed_only" else full
    s = s.dropna(subset=check).copy()
    log.append(("no missing answer", len(s)))
    need_rows(s, "the drop of missing answers")

    # revenue: merge on business registration number
    r = r.copy()
    s["key"], r["key"] = merge_keys(s, r)
    r["year"] = num(r["year"])
    r["revenue"] = num(r["revenue"])
    if r.duplicated(["key", "year"]).any():
        raise InputError("sminfo: more than one row for a firm and year")
    end = int(sw["revenue_year_end"])
    s["t0"] = s["est_year"].where(s["est_year"] > 2015, 2015)
    rv = r.set_index(["key", "year"])["revenue"]
    s["y_end"] = [rv.get((k, end), np.nan) for k in s["key"]]
    s["y_t0"] = [rv.get((k, int(t)), np.nan) for k, t in zip(s["key"], s["t0"])]
    if sw["nonpositive_revenue"] == "drop":
        ok = (s["y_end"] > 0) & (s["y_t0"] > 0)
        s["growth"] = (np.log(s["y_end"].where(ok)) - np.log(s["y_t0"].where(ok))) / (end - s["t0"])
    else:
        s["growth"] = (np.log1p(s["y_end"].clip(lower=0)) - np.log1p(s["y_t0"].clip(lower=0))) / (end - s["t0"])
    s = s[np.isfinite(s["growth"])].copy()
    log.append(("revenue observed", len(s)))
    if sw["missing_rule"] == "listed_only":   # the regression still needs every variable (listwise, as Stata does)
        s = s.dropna(subset=full).copy()
        log.append(("complete for the regression", len(s)))
    need_rows(s, "the revenue merge")

    a = pd.DataFrame({
        "firm_id": s["firm_id"].to_numpy(), "growth": s["growth"].to_numpy(),
        "ai_any": s["ai_any"].to_numpy(), "ai_nlp": s["ai_nlp"].to_numpy(), "ai_cv": s["ai_cv"].to_numpy(),
        "ai_ml": s["ai_ml"].to_numpy(),
        "firm_age": s["firm_age"].to_numpy(), "ceo_male": s["ceo_male"].to_numpy(), "ceo_age": s["ceo_age"].to_numpy(),
        "ceo_prior": s["ceo_prior_d"].to_numpy(), "db": s["db_d"].to_numpy(), "cloud": s["cloud_d"].to_numpy(),
        "erp": s["erp_d"].to_numpy(), "ln_funding": s["ln_funding"].to_numpy(),
        "biz_stage": s["biz_stage"].astype(int).astype(str).to_numpy(),
        "valuation": s["valuation"].astype(int).astype(str).to_numpy(),
        "biz_model": s["biz_model"].astype(int).astype(str).to_numpy(),
        "firm_type": s["firm_type"].astype(int).astype(str).to_numpy(),
        "size_group": s["size_group"].to_numpy(), "industry": s["industry"].astype(int).astype(str).to_numpy(),
        "region": s["region"].to_numpy(),
    })
    return a.sort_values("firm_id").reset_index(drop=True), log


def dummies(col, base=None):
    cats = sorted(col.unique(), key=lambda v: (len(str(v)), str(v)))
    base = cats[0] if base is None else base
    return pd.DataFrame({f"{col.name}={c}": (col == c).astype(float) for c in cats if c != base}, index=col.index)


def design(a, spec_col, kind):
    """kind: 'levels' (Table 5, five dummies) or 'any' (Table 4, one dummy for categories 3 to 6)."""
    parts = []
    if kind == "levels":
        parts.append(pd.DataFrame({AI_LABELS[k]: (a[spec_col] == k).astype(float) for k in AI_LEVELS}, index=a.index))
    else:
        parts.append(pd.DataFrame({"AI adoption": any_ai(a[spec_col])}, index=a.index))
    parts.append(a[NUMERIC].astype(float))
    for c in CATEGORICAL:
        base = "le10" if c == "size_group" else None
        parts.append(dummies(a[c], base))
    X = pd.concat(parts, axis=1)
    X = X.loc[:, X.abs().sum(axis=0) > 0]
    X.insert(0, "const", 1.0)
    return X


def ols(y, X, se_type):
    Xv, yv = X.to_numpy(float), np.asarray(y, float)
    n, k = Xv.shape
    if np.linalg.matrix_rank(Xv) < k:
        raise InputError("design matrix is not of full rank")
    XtXi = np.linalg.inv(Xv.T @ Xv)
    b = XtXi @ Xv.T @ yv
    e = yv - Xv @ b
    if se_type == "classical":
        V = XtXi * (e @ e) / (n - k)
    else:
        if se_type == "HC3":
            h = np.einsum("ij,jk,ik->i", Xv, XtXi, Xv)
            w = e ** 2 / (1 - h) ** 2
        else:
            w = e ** 2
        V = XtXi @ (Xv.T * w) @ Xv @ XtXi
        if se_type == "HC1":
            V *= n / (n - k)
    r2 = 1 - (e @ e) / ((yv - yv.mean()) @ (yv - yv.mean()))
    return pd.Series(b, index=X.columns), pd.Series(np.sqrt(np.diag(V)), index=X.columns), n, r2


def estimate(a, sw):
    """Rows: table, column, term, coef, se, n, r2."""
    rows = []
    for t, kind in [("Table 5", "levels"), ("Table 4", "any")]:
        for i, (name, col) in enumerate(SPECS, start=1):
            X = design(a, col, kind)
            b, se, n, r2 = ols(a["growth"], X, sw["se_type"])
            terms = [AI_LABELS[k] for k in AI_LEVELS] if kind == "levels" else ["AI adoption"]
            for term in terms:
                rows.append((t, f"({i}) {name}", term, b.get(term, np.nan), se.get(term, np.nan), n, r2))
    return pd.DataFrame(rows, columns=["table", "column", "term", "coef", "se", "n", "r2"])


def printed_digits(s):
    s = s.strip().replace("\u2212", "-")
    return len(s.split(".")[1]) if "." in s else 0


def compare(est, targets):
    """Match rule of the frozen note: within 4 percent and same sign, and rounds to the printed digits."""
    out = []
    for _, t in targets.iterrows():
        m = est[(est.table == t.table) & (est.column == t.column) & (est.term == t.term)]
        if m.empty:
            out.append((t.table, t.column, t.term, t.printed, np.nan, np.nan, "not computed"))
            continue
        v = float(m.coef.iloc[0])
        p = float(str(t.printed).replace("\u2212", "-"))
        d = printed_digits(str(t.printed))
        band = abs(v - p) <= 0.04 * abs(p) and np.sign(v) == np.sign(p)
        sig = len(str(t.printed).replace("\u2212", "-").lstrip("-").replace(".", "").lstrip("0"))
        rnd = round(v, d) == round(p, d) if sig <= 2 else True
        out.append((t.table, t.column, t.term, t.printed, v, float(m.se.iloc[0]),
                    "match" if (band and rnd) else "miss"))
    return pd.DataFrame(out, columns=["table", "column", "term", "printed", "ours", "our_se", "result"])
