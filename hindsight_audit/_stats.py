"""Fixed-effects linear probability models with CR0 cluster-robust standard errors and cluster-bootstrap CIs.

Model: y = alpha_stratum + beta * x + e. The point estimate and the CR0 standard error come from within-stratum
demeaning (Frisch-Waugh), which equals the regression with one dummy per stratum. The bootstrap resamples clusters
with replacement and recomputes beta from per-cluster sufficient statistics: when strata are nested within clusters
(task, or task x landmark, with task clusters) the demeaned values do not change under resampling; otherwise (a few
strata shared across clusters, such as landmarks alone) the per-(cluster, stratum) moments are reweighted exactly.
"""
import math
from statistics import NormalDist

import numpy as np
import pandas as pd


def codes(values):
    """Integer codes 0..k-1 for an array of labels (integers, strings, or any hashable values), in sorted label order,
    so results do not depend on the order of the rows."""
    v = np.asarray(values)
    if v.dtype.kind in "biu":
        return np.unique(v, return_inverse=True)[1].astype(np.int64).ravel()
    return pd.factorize(pd.Series(v.ravel(), dtype=object).map(str), sort=True)[0].astype(np.int64)


def _nested(s, c):
    """True if every stratum lies within one cluster."""
    order = np.lexsort((c, s))
    ss, cc = s[order], c[order]
    return not bool(np.any((ss[1:] == ss[:-1]) & (cc[1:] != cc[:-1])))


def boot_counts(n_clusters, n_boot, seed, chunk=256):
    """Yield arrays (b, n_clusters) of cluster multiplicities, n_boot draws in total, reproducible from `seed`."""
    rng = np.random.default_rng(seed)
    done = 0
    while done < n_boot:
        b = min(chunk, n_boot - done)
        idx = rng.integers(0, n_clusters, size=(b, n_clusters))
        flat = (idx + n_clusters * np.arange(b)[:, None]).ravel()
        yield np.bincount(flat, minlength=b * n_clusters).reshape(b, n_clusters).astype(float)
        done += b


def p_from_z(z):
    return math.erfc(abs(z) / math.sqrt(2)) if z == z else float("nan")


def _nan_result(n, n_clusters):
    nan = float("nan")
    return dict(effect=nan, lo=nan, hi=nan, se=nan, z=nan, p=nan, n=int(n), n_clusters=int(n_clusters))


class FEDesign:
    """y, strata and clusters fixed once; fit(x) for any number of regressors x (each in its own regression)."""

    def __init__(self, y, strata, cluster):
        self.y = np.asarray(y, float)
        self.s = codes(strata)
        self.c = codes(cluster)
        if not (len(self.y) == len(self.s) == len(self.c)):
            raise ValueError("y, strata and cluster must have the same length")
        self.S = int(self.s.max()) + 1 if len(self.s) else 0
        self.C = int(self.c.max()) + 1 if len(self.c) else 0
        self.ns = np.maximum(np.bincount(self.s, minlength=self.S), 1).astype(float)
        self.nested = _nested(self.s, self.c) if len(self.s) else True
        self.yd = self.demean(self.y)
        if not self.nested:
            if self.C * self.S > 50_000_000:
                raise ValueError("strata that are not nested within clusters must have few levels")
            self.pair = self.c * self.S + self.s
            self.N = self._moment(np.ones_like(self.y))
            self.Sy = self._moment(self.y)

    def demean(self, v):
        return v - (np.bincount(self.s, weights=v, minlength=self.S) / self.ns)[self.s]

    def _moment(self, v):
        return np.bincount(self.pair, weights=v, minlength=self.C * self.S).reshape(self.C, self.S)

    def fit(self, x, n_boot=0, seed=0, level=0.95):
        return self.fit_many({"x": x}, n_boot=n_boot, seed=seed, level=level)["x"]

    def fit_many(self, xs, n_boot=0, seed=0, level=0.95):
        """dict name -> result dict(effect, lo, hi, se, z, p, n, n_clusters). Every x uses the same bootstrap draws.
        lo/hi: percentile CI from n_boot cluster-bootstrap draws, or the normal approximation when n_boot is 0."""
        out, prep = {}, {}
        for name, x in xs.items():
            x = np.asarray(x, float)
            if len(x) != len(self.y):
                raise ValueError(f"{name}: wrong length")
            xd = self.demean(x)
            sxx = np.bincount(self.c, weights=xd * xd, minlength=self.C)
            sxy = np.bincount(self.c, weights=xd * self.yd, minlength=self.C)
            den = float(sxx.sum())
            if not len(x) or den <= 1e-9:
                out[name] = _nan_result(len(x), self.C)
                continue
            b = float(sxy.sum()) / den
            score = sxy - b * sxx
            se = math.sqrt(float(score @ score)) / den
            se = se if se > 0 else float("nan")
            z = b / se if se == se else float("nan")
            out[name] = dict(effect=b, lo=float("nan"), hi=float("nan"), se=se, z=z, p=p_from_z(z), n=len(x),
                             n_clusters=self.C)
            if self.nested:
                prep[name] = (sxx, sxy)
            else:
                prep[name] = (self._moment(x), self._moment(x * x), self._moment(x * self.y))
        a = (1 - level) / 2
        if n_boot and prep:
            boots = {name: [] for name in prep}
            for W in boot_counts(self.C, n_boot, seed):
                if not self.nested:
                    n = W @ self.N
                    sy = W @ self.Sy
                for name, st in prep.items():
                    with np.errstate(divide="ignore", invalid="ignore"):
                        if self.nested:
                            bb = (W @ st[1]) / (W @ st[0])
                        else:
                            sx, sxx, sxy = W @ st[0], W @ st[1], W @ st[2]
                            mx = np.where(n > 0, sx / np.where(n > 0, n, 1), 0.0)
                            bb = (sxy - mx * sy).sum(1) / (sxx - mx * sx).sum(1)
                    bb[~np.isfinite(bb)] = np.nan
                    boots[name].append(bb)
            for name, parts in boots.items():
                bb = np.concatenate(parts)
                bb = bb[~np.isnan(bb)]
                if len(bb):
                    out[name]["lo"], out[name]["hi"] = (float(v) for v in np.percentile(bb, [100 * a, 100 * (1 - a)]))
        else:
            zc = NormalDist().inv_cdf(1 - a)
            for name in prep:
                r = out[name]
                r["lo"], r["hi"] = r["effect"] - zc * r["se"], r["effect"] + zc * r["se"]
        return out


def fe_slope(y, x, strata, cluster, n_boot=0, seed=0, level=0.95):
    """One regression: see FEDesign.fit_many."""
    return FEDesign(y, strata, cluster).fit(x, n_boot=n_boot, seed=seed, level=level)
