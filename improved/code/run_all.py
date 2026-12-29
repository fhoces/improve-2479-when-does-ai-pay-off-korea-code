"""One command for the whole chain.

    python3 code/run_all.py <inputs folder> [--out <folder>] [--targets <targets.tsv>] [--set switch=value ...]

The inputs folder must hold survey_export.csv and sminfo_revenue.csv (layouts in code/columns.tsv).
Writes analysis.csv, sample.txt, tables.tsv, choices.tsv and, with --targets, compare.tsv to the output folder.
Exit 0 on success, 2 when an input is missing or unreadable, 1 when targets are given and a main number misses.
"""
import argparse
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out"))
    ap.add_argument("--targets")
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--made-up", action="store_true", help="label the outputs as coming from made-up files")
    a = ap.parse_args()
    sw, place = chain.read_settings(os.path.join(HERE, "settings.tsv"), a.set)
    try:
        s, r, sources = chain.load(a.inputs, os.path.join(HERE, "columns.tsv"))
        an, log = chain.build_analysis(s, r, sources, sw)
        est = chain.estimate(an, sw)
    except chain.InputError as e:
        print(f"STOP: {e}", file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    head = "MADE-UP FILES: these numbers mean nothing about the study.\n" if a.made_up else ""
    an.to_csv(os.path.join(a.out, "analysis.csv"), index=False)
    with open(os.path.join(a.out, "sample.txt"), "w") as f:
        f.write(head)
        for step, n in log:
            f.write(f"{step}\t{n}\n")
    est.to_csv(os.path.join(a.out, "tables.tsv"), sep="\t", index=False, float_format="%.6f")
    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue used\tplace in the paper\n")
        for k, v in sw.items():
            f.write(f"{k}\t{v}\t{place[k]}\n")
    main = est[(est.table == "Table 5") & (est.column == "(1) any")]
    print(head + main.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    if a.targets:
        t = pd.read_csv(a.targets, sep="\t", dtype=str)
        cmp_ = chain.compare(est, t)
        cmp_.to_csv(os.path.join(a.out, "compare.tsv"), sep="\t", index=False, float_format="%.6f")
        mains = cmp_[t["main"].astype(str) == "yes"]
        print(cmp_.to_string(index=False))
        return 0 if (mains.result == "match").all() else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
