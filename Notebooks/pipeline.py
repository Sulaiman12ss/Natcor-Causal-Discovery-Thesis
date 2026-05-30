"""
Unified pipeline for 02_NATCOR_robustness:
- Loads raw NATCOR data, reproduces cleaning (interpolate + lag + drop shock block + scale)
- Wraps each algorithm behind run_XXX(df) -> (directed_edges_set, bidirected_edges_set)
- run_XXX returns TWO frozensets of (src_col, tgt_col); bidirected populated only for FCI
"""
import warnings, os, numpy as np, pandas as pd
warnings.filterwarnings("ignore")

DATA_PATH = "/sessions/compassionate-elegant-darwin/mnt/Thesis/dataset/NATCOR_Causal_Discovery_Dataset(NATCOR_Causal_Discovery_v3).csv"

LAG_VARS = [
    "Avg_Delay_Hours",
    "Loco_Availability_Ratio",
    "Wagon_Availability_Ratio",
    "Maintenance_Spend_Rm",
    "Load_Shedding_Hours",
    "Theft_Incidents",
    "Durban_Monthly_Rainfall_mm",
    "Diesel_Price_RL",
    "USD_ZAR_Exchange_Rate",
    "Total_Port_Cargo_Tonnes",
    "GDP_Growth_Proxy",
    "Customer_Trust_Index",
]
TARGET = "Rail_Market_Share"
SHOCK_START = pd.Timestamp("2018-08-01")
SHOCK_END   = pd.Timestamp("2019-02-01")

def load_clean():
    df = pd.read_csv(DATA_PATH, encoding="latin1")
    df["Date"] = pd.to_datetime(df["Year"].astype(str) + "-" + df["Month"].astype(str) + "-01")
    df = df.sort_values("Date").set_index("Date")
    # interpolate target (short gaps only, limit=4)
    df[TARGET] = df[TARGET].interpolate(method="time", limit=4, limit_direction="both")
    # build lags
    for v in LAG_VARS:
        df[f"{v}_lag1"] = df[v].shift(1)
    # drop shock block AFTER lag build
    in_window = (df.index >= SHOCK_START) & (df.index <= SHOCK_END)
    df = df.loc[~in_window].copy()
    # feature frame
    feats = [f"{v}_lag1" for v in LAG_VARS] + [TARGET]
    df_model = df[feats].dropna()  # drops only first row with NaN lag
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler()
    X = sc.fit_transform(df_model.values)
    df_scaled = pd.DataFrame(X, columns=df_model.columns, index=df_model.index)
    return df_scaled

# =========== ALGORITHM WRAPPERS ===========
# Each returns (directed_set, bidirected_set) of (src_col, tgt_col) tuples.

def run_ges(df):
    from causallearn.search.ScoreBased.GES import ges
    cols = df.columns.tolist()
    res = ges(df.values)
    G = res["G"]
    m = G.graph  # adjacency matrix; m[i,j]==1 and m[j,i]==-1 means j->i directed
    directed = set()
    n = len(cols)
    for i in range(n):
        for j in range(n):
            if i == j: continue
            # causal-learn uses: m[i,j]=1 and m[j,i]=-1 means edge from j to i
            if m[i,j] == 1 and m[j,i] == -1:
                directed.add((cols[j], cols[i]))
    return directed, set()

def run_directlingam(df, thresh=0.16):
    from lingam import DirectLiNGAM
    cols = df.columns.tolist()
    model = DirectLiNGAM()
    model.fit(df.values)
    A = model.adjacency_matrix_  # A[i,j] = effect of j on i
    directed = set()
    n = len(cols)
    for i in range(n):
        for j in range(n):
            if i == j: continue
            if abs(A[i,j]) > thresh:
                directed.add((cols[j], cols[i]))
    return directed, set()

def run_fci(df, alpha=0.1):
    from causallearn.search.ConstraintBased.FCI import fci
    from causallearn.utils.cit import fisherz
    cols = df.columns.tolist()
    g, edges = fci(df.values, indep_test=fisherz, alpha=alpha, verbose=False)
    directed = set()
    bidir = set()
    # causal-learn FCI edges have endpoints: 1=ARROW, 2=TAIL, 3=CIRCLE
    # edge.get_endpoint1() is the endpoint at node1; node1 -> node2 means endpoint1=TAIL, endpoint2=ARROW
    from causallearn.graph.Endpoint import Endpoint
    for e in edges:
        n1 = e.get_node1().get_name(); n2 = e.get_node2().get_name()
        ep1 = e.get_endpoint1(); ep2 = e.get_endpoint2()
        # map Xi -> column
        idx1 = int(n1[1:]) - 1; idx2 = int(n2[1:]) - 1
        c1 = cols[idx1]; c2 = cols[idx2]
        if ep1 == Endpoint.TAIL and ep2 == Endpoint.ARROW:
            directed.add((c1, c2))
        elif ep1 == Endpoint.ARROW and ep2 == Endpoint.TAIL:
            directed.add((c2, c1))
        elif ep1 == Endpoint.ARROW and ep2 == Endpoint.ARROW:
            # bidirected: store canonical (sorted) pair
            a, b = sorted([c1, c2])
            bidir.add((a, b))
    return directed, bidir

def run_pc(df, alpha=0.1):
    from causallearn.search.ConstraintBased.PC import pc
    from causallearn.utils.cit import fisherz
    cols = df.columns.tolist()
    cg = pc(df.values, alpha, fisherz, verbose=False, show_progress=False)
    G = cg.G
    m = G.graph
    directed = set()
    n = len(cols)
    for i in range(n):
        for j in range(n):
            if i == j: continue
            if m[i,j] == 1 and m[j,i] == -1:
                directed.add((cols[j], cols[i]))
    return directed, set()

def run_notears(df, lam=0.01, w_thresh=0.3, max_iter=100):
    from notears.linear import notears_linear
    cols = df.columns.tolist()
    W = notears_linear(df.values, lambda1=lam, loss_type="l2", max_iter=max_iter, w_threshold=w_thresh)
    directed = set()
    n = len(cols)
    for i in range(n):
        for j in range(n):
            if i == j: continue
            if abs(W[i,j]) > 1e-9:  # W has already been thresholded inside notears_linear
                directed.add((cols[i], cols[j]))  # i -> j
    return directed, set()

def run_bn_hc(df, n_bins=3):
    from pgmpy.estimators import HillClimbSearch, BIC
    cols = df.columns.tolist()
    # Discretize
    disc = pd.DataFrame(index=df.index)
    for c in cols:
        disc[c] = pd.qcut(df[c], n_bins, labels=False, duplicates="drop")
    disc = disc.dropna().astype(int)
    hc = HillClimbSearch(disc)
    best = hc.estimate(scoring_method=BIC(disc), show_progress=False)
    directed = set(tuple(e) for e in best.edges())
    return directed, set()

# RESIT/KCD are pairwise vs TARGET — not a full graph, but we still bootstrap direction stability
from scipy.stats import pearsonr
def _fit_gp(x, y):
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, WhiteKernel
    gp = GaussianProcessRegressor(kernel=RBF() + WhiteKernel(), alpha=1e-6, normalize_y=True)
    gp.fit(x.reshape(-1,1), y)
    return y - gp.predict(x.reshape(-1,1))

def run_resit_vs_target(df, target=TARGET):
    preds = [c for c in df.columns if c != target]
    res = {}
    y = df[target].values
    for p in preds:
        x = df[p].values
        try:
            r_xy = _fit_gp(x, y)  # residuals of y | x
            r_yx = _fit_gp(y, x)  # residuals of x | y
            # direction: the one whose residuals are MORE INDEPENDENT of the cause wins
            # use correlation magnitude as a cheap proxy
            c_xy = abs(pearsonr(x, r_xy)[0])
            c_yx = abs(pearsonr(y, r_yx)[0])
            if c_xy < c_yx:
                res[p] = (p, target)  # x -> y
            else:
                res[p] = (target, p)  # y -> x  (reverse)
        except Exception:
            res[p] = None
    directed = set(v for v in res.values() if v is not None)
    return directed, set()

def run_kcd_vs_target(df, target=TARGET):
    # Use Hilbert-Schmidt Independence Criterion (HSIC) as the non-param independence score
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, WhiteKernel
    preds = [c for c in df.columns if c != target]
    y = df[target].values
    directed = set()
    for p in preds:
        x = df[p].values
        try:
            gp1 = GaussianProcessRegressor(kernel=RBF()+WhiteKernel(), alpha=1e-6, normalize_y=True)
            gp1.fit(x.reshape(-1,1), y); r_xy = y - gp1.predict(x.reshape(-1,1))
            gp2 = GaussianProcessRegressor(kernel=RBF()+WhiteKernel(), alpha=1e-6, normalize_y=True)
            gp2.fit(y.reshape(-1,1), x); r_yx = x - gp2.predict(y.reshape(-1,1))
            h_xy = _hsic(x, r_xy)
            h_yx = _hsic(y, r_yx)
            if h_xy < h_yx:
                directed.add((p, target))
            else:
                directed.add((target, p))
        except Exception:
            pass
    return directed, set()

def _hsic(x, y):
    n = len(x)
    x = x.reshape(-1,1); y = y.reshape(-1,1)
    def _rbf(v):
        d2 = (v - v.T)**2
        sig = np.median(np.sqrt(d2[d2>0])) if (d2>0).any() else 1.0
        return np.exp(-d2/(2*sig*sig + 1e-12))
    K = _rbf(x); L = _rbf(y)
    H = np.eye(n) - 1.0/n
    return np.trace(K @ H @ L @ H) / ((n-1)**2)

if __name__ == "__main__":
    import time
    print("Loading and cleaning...")
    df = load_clean()
    print("df_scaled:", df.shape, "| NaN:", df.isna().sum().sum())
    print("date range:", df.index.min(), "->", df.index.max())
    
    print("\n=== Single-pass sanity check on all 8 algorithms ===")
    for name, fn in [
        ("GES", run_ges),
        ("DirectLiNGAM", run_directlingam),
        ("FCI", run_fci),
        ("PC", run_pc),
        ("NOTEARS", run_notears),
        ("BN-HC", run_bn_hc),
        ("RESIT", run_resit_vs_target),
        ("KCD", run_kcd_vs_target),
    ]:
        t0 = time.time()
        d, b = fn(df)
        dt = time.time() - t0
        print(f"  {name:15s}  dir={len(d):3d}  bidir={len(b):2d}  in {dt:6.2f}s")
