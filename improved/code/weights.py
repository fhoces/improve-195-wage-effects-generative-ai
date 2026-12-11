"""Stabilized inverse-probability weights for a continuous treatment (equation 3.2) and a weighted percentile."""
import numpy as np


def silverman(x):
    q75, q25 = np.percentile(x, [75, 25])
    s = min(np.std(x, ddof=1), (q75 - q25) / 1.349)
    return 0.9 * s * len(x) ** (-0.2)


def kde_at(x, pts):
    """Gaussian kernel density of the sample x, evaluated at pts, Silverman's rule of thumb."""
    h = silverman(x)
    out = np.empty(len(pts))
    for i in range(0, len(pts), 2000):
        z = (pts[i:i + 2000, None] - x[None, :]) / h
        out[i:i + 2000] = np.exp(-0.5 * z ** 2).sum(1) / (len(x) * h * np.sqrt(2 * np.pi))
    return out


def resid(a, X, w=None):
    w = np.ones(len(a)) if w is None else w
    sw = np.sqrt(w)
    b = np.linalg.lstsq(X * sw[:, None], a * sw, rcond=None)[0]
    return a - X @ b, X @ b


def np_weights(a, X, w=None):
    r, _ = resid(a, X, w)
    return kde_at(a, a) / kde_at(r, r)


def param_weights(a, X, w=None):
    r, fit = resid(a, X, w)
    def npdf(v, m, s2):
        return np.exp(-0.5 * (v - m) ** 2 / s2) / np.sqrt(2 * np.pi * s2)
    return npdf(a, a.mean(), a.var(ddof=1)) / npdf(a, fit, r.var(ddof=1))


def wq(x, w, q):
    o = np.argsort(x, kind='stable')
    x, w = np.asarray(x)[o], np.asarray(w)[o]
    c = np.cumsum(w) / w.sum()
    return x[np.searchsorted(c, q - 1e-12)]
