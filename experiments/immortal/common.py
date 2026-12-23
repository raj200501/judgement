"""Shared definitions for the immortal-time experiment (see PREREG.md).

Population, per-step flags, label onsets, and one fast estimator (fixed-effects linear probability model with
cluster-robust CR0 standard errors) used by every script. Steps are numbered 1..L.
"""
import os, re, sys
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # single-threaded BLAS (shared machine)
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RES = os.path.join(HERE, "results")
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DERIVED = f"{DATA_ROOT}/derived"
RAW = f"{DATA_ROOT}/nebius_swe_agent"
STEPS_PATH = os.path.join(DERIVED, "immortal_steps.parquet")
MODEL = "swe-agent-llama-70b"
MIN_RUNS = 4
SEED = 20261209
LANDMARKS = np.arange(5, 41, 5)          # t = 5, 10, ..., 40
P_GRID = [0.002, 0.005, 0.01, 0.02, 0.05]
N_REP = 200
os.makedirs(RES, exist_ok=True)

# ---- regexes: identical to experiments/pilot/extract_features.py ----
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
TEST_RE = re.compile(r"(^|\s|;|&&)(pytest|py\.test|tox|nosetests|python\s+-m\s+(pytest|unittest|nose)|python\s+\S*test\S*\.py|\./runtests|python\s+runtests|python\s+manage\.py\s+test|make\s+test)", re.I)
REPRO_CREATE_RE = re.compile(r"^create\s+\S*(reproduce|repro|bug|test_issue|issue)\S*", re.I)
RUN_PY_RE = re.compile(r"^python3?\s+(\S+\.py)")
CLAIM_RE = re.compile(r"\b(issue|bug|problem)\s+(has been|is now|seems to be|appears to be)\s+(fixed|resolved)|successfully (fixed|resolved)", re.I)
SEARCH_NAMES = ("search_dir", "search_file", "find_file", "grep", "find")

# ---- next-action classes: identical to experiments/decisions/find_decision_nodes.py ----
CLASSES = ["none", "create_repro", "create_other", "run_tests", "run_python", "search", "navigate",
           "shell_inspect", "edit", "submit", "other"]
CLS_CODE = {c: i for i, c in enumerate(CLASSES)}

def aclass(cmd):
    c = cmd.strip()
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create_repro" if re.search(r"repro|bug|issue|test", c, re.I) else "create_other"
    if nm in ("python", "python3"): return "run_tests" if re.search(r"test", c) else "run_python"
    if nm in ("pytest", "tox"): return "run_tests"
    if nm in ("search_dir", "search_file", "find_file", "grep", "find"): return "search"
    if nm in ("open", "goto", "scroll_down", "scroll_up"): return "navigate"
    if nm in ("ls", "cd", "pwd", "cat", "head", "tail"): return "shell_inspect"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"

def get_cmd(text):
    if not text: return ""
    b = CMD_RE.findall(text)
    return b[-1].strip() if b else ""

# ---- behaviors (PREREG: definitions of experiments/temporal_pilot/immortal_real.py) ----
# name -> (per-step flag column, threshold on its running count); 'rep' uses the consecutive-repeat counter.
BEHAVIORS = {
    "n_search>=6":    ("is_search", 6),
    "no_matches>=3":  ("nm", 3),
    "traceback>=3":   ("tb", 3),
    "syntax_err>=1":  ("se", 1),
    "edits>=3":       ("is_edit", 3),
    "created_repro":  ("repro", 1),
    "ran_tests":      ("test", 1),
    "loop(rep>=3)":   ("rep", 3),
    "claimed_fixed":  ("claim", 1),
    "python_runs>=3": ("pyrun", 3),
}
# state covariate (LM+S) dropped for behaviors defined by it
STATE_DROP = {"n_search>=6": "n_search", "edits>=3": "n_edit", "traceback>=3": "n_err", "syntax_err>=1": "n_err"}
STATE_COLS = ["log_chars", "n_edit", "n_search", "n_err"]


def load_population():
    """Run-level table of the population, in global row order of nebius_features/cmdseq (row = global index)."""
    ft = pd.read_parquet(os.path.join(DERIVED, "nebius_features.parquet"),
                         columns=["instance_id", "model_name", "target", "n_steps", "exit_status"])
    cs = pd.read_parquet(os.path.join(DERIVED, "nebius_cmdseq.parquet"), columns=["instance_id", "issue_h", "sys_h"])
    assert (ft.instance_id.values == cs.instance_id.values).all()
    ft["issue_h"] = cs.issue_h.values; ft["sys_h"] = cs.sys_h.values
    ft["row"] = np.arange(len(ft))
    d = ft[ft.model_name == MODEL]
    cnt = d.groupby("instance_id").size()
    d = d[d.instance_id.map(cnt) >= MIN_RUNS].reset_index(drop=True)
    d["y"] = d.target.astype(float)
    d["L"] = d.n_steps.astype(int)
    d["task"] = pd.factorize(d.instance_id, sort=True)[0]
    d["ctx"] = d.instance_id + "|" + d.issue_h + "|" + d.sys_h + "|" + d.model_name
    return d


def load_steps(pop):
    """Per-step flags for population runs, sorted by (pop index, step). Adds column 'i' = population index."""
    S = pd.read_parquet(STEPS_PATH)
    pos = np.full(int(S.row.max()) + 1, -1, dtype=np.int64)
    pos[pop.row.values] = np.arange(len(pop))
    S["i"] = pos[S.row.values]
    S = S[S.i >= 0].sort_values(["i", "step"], kind="stable").reset_index(drop=True)
    L = pop.L.values
    n_per = np.bincount(S.i.values, minlength=len(pop))
    assert (n_per == L).all(), "per-step table does not match n_steps"
    return S


def first_step(S, cond, n):
    """onset[i] = min step with cond True (np.inf if none). S sorted by (i, step)."""
    out = np.full(n, np.inf)
    idx = np.flatnonzero(cond)
    if len(idx):
        ii = S.i.values[idx]
        u, f = np.unique(ii, return_index=True)
        out[u] = S.step.values[idx[f]]
    return out


def running_count(S, col):
    """Cumulative count of a 0/1 per-step flag within each run (inclusive of the current step)."""
    v = S[col].values.astype(np.int64)
    cs = np.cumsum(v)
    start = np.r_[0, np.flatnonzero(np.diff(S.i.values)) + 1]
    base = np.repeat(cs[start] - v[start], np.diff(np.r_[start, len(v)]))
    return cs - base


def behavior_onsets(S, n):
    out = {}
    for name, (col, k) in BEHAVIORS.items():
        if col == "rep":
            out[name] = first_step(S, S.rep.values >= k, n)
        else:
            out[name] = first_step(S, running_count(S, col) >= k, n)
    return out


def class_onsets(S, n):
    return {c: first_step(S, S.cls.values == CLS_CODE[c], n) for c in CLASSES}


def class_at_step(S, n, tmax=12):
    """C[i, t-1] = class code of step t (or -1 if the run has fewer than t steps), t = 1..tmax."""
    C = np.full((n, tmax), -1, dtype=np.int16)
    m = S.step.values <= tmax
    C[S.i.values[m], S.step.values[m] - 1] = S.cls.values[m]
    return C


# ---------------------------------------------------------------------------------------------------------
# Estimator: y = alpha_strata + beta * x (+ gamma' Z) + e ; CR0 cluster-robust SE.
# ---------------------------------------------------------------------------------------------------------
class FEDesign:
    def __init__(self, strata, cluster, y=None, Z=None):
        self.strata = np.asarray(strata, dtype=np.int64)
        self.cluster = np.asarray(cluster, dtype=np.int64)
        self.ns = np.bincount(self.strata).astype(float)
        self.ns[self.ns == 0] = 1.0
        self.nc = int(self.cluster.max()) + 1
        self.Zd = None
        if Z is not None:
            Z = np.asarray(Z, dtype=float)
            if Z.ndim == 1: Z = Z[:, None]
            Zd = np.column_stack([self.demean(Z[:, k]) for k in range(Z.shape[1])])
            self.Zd = Zd
            self.A = np.linalg.solve(Zd.T @ Zd, Zd.T)      # (k x n): (Z'Z)^-1 Z'
        self.yt = self.tilde(np.asarray(y, dtype=float)) if y is not None else None

    def demean(self, v):
        return v - (np.bincount(self.strata, v) / self.ns)[self.strata]

    def tilde(self, v):
        vd = self.demean(v)
        if self.Zd is not None:
            vd = vd - self.Zd @ (self.A @ vd)
        return vd

    def fit(self, x, y=None):
        """Returns (beta, se). x: exposure (n,). y: outcome (n,), or None to use the stored outcome."""
        xt = self.tilde(np.asarray(x, dtype=float))
        yt = self.yt if y is None else self.tilde(np.asarray(y, dtype=float))
        den = float(xt @ xt)
        if den < 1e-9:
            return np.nan, np.nan
        beta = float(xt @ yt) / den
        sc = np.bincount(self.cluster, xt * (yt - beta * xt), minlength=self.nc)
        se = float(np.sqrt(sc @ sc)) / den
        return beta, (se if se > 0 else np.nan)   # se = 0: exposure varies only in strata with constant outcome

    def coef(self, x, y):
        """Point estimate only (for computing exact estimands in the simulation)."""
        xt = self.tilde(np.asarray(x, dtype=float)); yt = self.tilde(np.asarray(y, dtype=float))
        den = float(xt @ xt)
        return float(xt @ yt) / den if den > 1e-9 else np.nan


class Estimators:
    """NAIVE, WT, LM, LM+S for one population. Labels are given as onset vectors (step of first firing, inf=never)."""

    def __init__(self, y, L, task, state=None, landmarks=LANDMARKS):
        self.y = np.asarray(y, float); self.L = np.asarray(L); self.task = np.asarray(task)
        n = len(self.y); self.n = n
        self.naive_d = FEDesign(np.zeros(n, int), self.task, self.y)
        self.wt_d = FEDesign(self.task, self.task, self.y)
        rows, ts = [], []
        for t in landmarks:
            r = np.flatnonzero(self.L >= t); rows.append(r); ts.append(np.full(len(r), t))
        self.lm_i = np.concatenate(rows); self.lm_t = np.concatenate(ts)
        tix = np.searchsorted(landmarks, self.lm_t)
        self.lm_strata = self.task[self.lm_i] * len(landmarks) + tix
        self.lm_d = FEDesign(self.lm_strata, self.task[self.lm_i], self.y[self.lm_i])
        self.state = state                    # dict col -> array aligned with (lm_i, lm_t) rows
        self._lms = {}

    def lms_design(self, drop=None):
        key = drop or ""
        if key not in self._lms:
            cols = [c for c in STATE_COLS if c != drop]
            Z = np.column_stack([self.state[c] for c in cols])
            self._lms[key] = FEDesign(self.lm_strata, self.task[self.lm_i], self.y[self.lm_i], Z=Z)
        return self._lms[key]

    def lm_exposure(self, onset):
        return (onset[self.lm_i] <= self.lm_t - 1).astype(float)

    def all(self, onset, y=None, drop=None, with_lms=True):
        """dict estimator -> (beta, se) for one label."""
        ever = (onset <= self.L).astype(float)
        xl = self.lm_exposure(onset)
        yl = None if y is None else y[self.lm_i]
        out = {"NAIVE": self.naive_d.fit(ever, y), "WT": self.wt_d.fit(ever, y), "LM": self.lm_d.fit(xl, yl)}
        if with_lms and self.state is not None:
            out["LM+S"] = self.lms_design(drop).fit(xl, yl)
        return out


def landmark_state(S, est):
    """State over steps 1..t-1 for each stacked landmark row of `est`."""
    rc = {"n_edit": running_count(S, "is_edit"), "n_search": running_count(S, "is_search"),
          "n_err": running_count(S, "err")}
    chars = S.ai_len.values.astype(np.int64) + S.obs_len.values.astype(np.int64)
    cs = np.cumsum(chars); start = np.r_[0, np.flatnonzero(np.diff(S.i.values)) + 1]
    rc["chars"] = cs - np.repeat(cs[start] - chars[start], np.diff(np.r_[start, len(chars)]))
    # row index of (i, step=t-1) in S: runs are contiguous blocks starting at start[i]
    first = np.zeros(est.n, dtype=np.int64); first[S.i.values[start]] = start
    k = est.lm_t - 1                      # >= 4, and L >= t so step t-1 exists
    pos = first[est.lm_i] + (k - 1)
    st = {c: rc[c][pos].astype(float) for c in ["n_edit", "n_search", "n_err"]}
    st["log_chars"] = np.log1p(rc["chars"][pos].astype(float))
    return st


def setup(with_state=True):
    """Population, per-step table, behavior onsets and an Estimators object (with LM+S state)."""
    pop = load_population()
    S = load_steps(pop)
    ons = behavior_onsets(S, len(pop))
    est = Estimators(pop.y.values, pop.L.values, pop.task.values)
    if with_state:
        est.state = landmark_state(S, est)
    return pop, S, ons, est


def permute_within(values, task, rng):
    """Random permutation of `values` within each task."""
    base = np.argsort(task, kind="stable")
    order = np.lexsort((rng.random(len(task)), task))
    out = np.empty_like(values); out[base] = values[order]
    return out


def rng_for(*ids):
    return np.random.default_rng([SEED, *ids])


def fmt_table(df, floatfmt=3):
    return df.to_string(index=False, float_format=lambda v: f"{v:.{floatfmt}f}")
