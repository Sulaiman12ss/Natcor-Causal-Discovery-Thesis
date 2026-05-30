"""Temporal 3-period splits on cleaned df_scaled, rebuilt per-period (re-scale inside each period)."""
import sys, os, time, pickle, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/sessions/compassionate-elegant-darwin/mnt/outputs/robustness")
import numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler
from pipeline import (LAG_VARS, TARGET, DATA_PATH, SHOCK_START, SHOCK_END,
                      run_ges, run_directlingam, run_fci, run_pc,
                      run_notears, run_bn_hc, run_resit_vs_target, run_kcd_vs_target)

OUT = "/sessions/compassionate-elegant-darwin/mnt/outputs/robustness/temporal_results.pkl"

ALGOS = [
    ("GES", run_ges), ("DirectLiNGAM", run_directlingam),
    ("FCI", run_fci), ("PC", run_pc),
    ("NOTEARS", run_notears), ("BN-HC", run_bn_hc),
    ("RESIT", run_resit_vs_target), ("KCD", run_kcd_vs_target),
]

PERIODS = [
    ("P1_2010-2014", pd.Timestamp("2010-01-01"), pd.Timestamp("2014-12-31")),
    ("P2_2015-2019", pd.Timestamp("2015-01-01"), pd.Timestamp("2019-12-31")),
    ("P3_2020-2024", pd.Timestamp("2020-01-01"), pd.Timestamp("2024-12-31")),
]

def load_raw_with_lags():
    df = pd.read_csv(DATA_PATH, encoding="latin1")
    df["Date"] = pd.to_datetime(df["Year"].astype(str) + "-" + df["Month"].astype(str) + "-01")
    df = df.sort_values("Date").set_index("Date")
    df[TARGET] = df[TARGET].interpolate(method="time", limit=4, limit_direction="both")
    for v in LAG_VARS:
        df[f"{v}_lag1"] = df[v].shift(1)
    in_window = (df.index >= SHOCK_START) & (df.index <= SHOCK_END)
    df = df.loc[~in_window].copy()
    feats = [f"{v}_lag1" for v in LAG_VARS] + [TARGET]
    return df[feats]

def slice_and_scale(df_full, t0, t1):
    sub = df_full.loc[(df_full.index >= t0) & (df_full.index <= t1)].dropna()
    sc = StandardScaler()
    X = sc.fit_transform(sub.values)
    return pd.DataFrame(X, columns=sub.columns, index=sub.index)

def main():
    df_full = load_raw_with_lags()
    out = {}
    for pname, t0, t1 in PERIODS:
        dfp = slice_and_scale(df_full, t0, t1)
        out[pname] = {"N": len(dfp), "range": (dfp.index.min(), dfp.index.max()),
                      "directed": {}, "bidirected": {}, "timings": {}}
        print(f"\n=== {pname}  N={len(dfp)}  {dfp.index.min():%Y-%m} to {dfp.index.max():%Y-%m} ===")
        for name, fn in ALGOS:
            t = time.time()
            try:
                d, b = fn(dfp)
                out[pname]["directed"][name] = d
                out[pname]["bidirected"][name] = b
            except Exception as ex:
                out[pname]["directed"][name] = set()
                out[pname]["bidirected"][name] = set()
                print(f"  {name} FAILED: {ex}")
            out[pname]["timings"][name] = time.time() - t
            print(f"  {name:15s} dir={len(out[pname]['directed'][name]):3d} "
                  f"bidir={len(out[pname]['bidirected'][name]):2d} "
                  f"in {out[pname]['timings'][name]:.2f}s")
    with open(OUT, "wb") as f:
        pickle.dump(out, f)
    print(f"\nSaved to {OUT}")

if __name__ == "__main__":
    main()
