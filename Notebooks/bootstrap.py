"""Run 100-sample bootstrap for all 8 algorithms with per-call wall-time budget."""
import sys, os, time, json, pickle, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/sessions/compassionate-elegant-darwin/mnt/outputs/robustness")
import numpy as np, pandas as pd
from pipeline import (load_clean, run_ges, run_directlingam, run_fci, run_pc,
                      run_notears, run_bn_hc, run_resit_vs_target, run_kcd_vs_target)

N_BOOT = 100
SEED_BASE = 42
MAX_WALL = float(sys.argv[1]) if len(sys.argv) > 1 else 38.0
OUT_DIR = "/sessions/compassionate-elegant-darwin/mnt/outputs/robustness"
CHECKPOINT = os.path.join(OUT_DIR, "bootstrap_checkpoint.pkl")

ALGOS = [
    ("GES", run_ges), ("DirectLiNGAM", run_directlingam),
    ("FCI", run_fci), ("PC", run_pc),
    ("NOTEARS", run_notears), ("BN-HC", run_bn_hc),
    ("RESIT", run_resit_vs_target), ("KCD", run_kcd_vs_target),
]

def main():
    t_wall = time.time()
    df = load_clean()
    if os.path.exists(CHECKPOINT):
        ckpt = pickle.load(open(CHECKPOINT, "rb"))
    else:
        ckpt = {"next_iter": 0,
                "directed": {a: {} for a,_ in ALGOS},
                "bidirected": {a: {} for a,_ in ALGOS},
                "timings": {a: [] for a,_ in ALGOS},
                "errors": {a: 0 for a,_ in ALGOS}}
    
    n_rows = len(df)
    start_iter = ckpt["next_iter"]
    
    for it in range(start_iter, N_BOOT):
        if time.time() - t_wall > MAX_WALL:
            print(f"Wall-time budget hit at iter {it}; saving and exiting.")
            break
        rng = np.random.RandomState(SEED_BASE + it)
        idx = rng.choice(n_rows, size=n_rows, replace=True)
        df_boot = df.iloc[idx].reset_index(drop=True)
        for name, fn in ALGOS:
            tt = time.time()
            try:
                d, b = fn(df_boot)
                for e in d: ckpt["directed"][name][e] = ckpt["directed"][name].get(e, 0) + 1
                for e in b: ckpt["bidirected"][name][e] = ckpt["bidirected"][name].get(e, 0) + 1
            except Exception:
                ckpt["errors"][name] += 1
            ckpt["timings"][name].append(time.time() - tt)
        ckpt["next_iter"] = it + 1
        pickle.dump(ckpt, open(CHECKPOINT, "wb"))
    
    print(f"Progress: {ckpt['next_iter']}/{N_BOOT}  elapsed {time.time()-t_wall:.1f}s")

if __name__ == "__main__":
    main()
