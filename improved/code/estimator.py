"""Weighted within estimator with two sets of absorbed fixed effects (alternating projections) and
cluster-robust standard errors (CRV1, Stata small-sample factor; fixed effects nested in clusters)."""
import numpy as np


def demean(M, g1, g2, w, tol=1e-10, maxit=10000):
    """Weighted residuals of the columns of M after projecting out dummies of g1 and g2 (integer codes)."""
    M = M.astype(float).copy()
    s1, s2 = np.bincount(g1, w), np.bincount(g2, w)
    for it in range(maxit):
        mx = 0.0
        for g, s in ((g1, s1), (g2, s2)):
            for j in range(M.shape[1]):
                m = np.bincount(g, w * M[:, j]) / s
                M[:, j] -= m[g]
                mx = max(mx, np.abs(m).max())
        if mx < tol:
            return M, it + 1
    raise RuntimeError('alternating projections did not converge')


def fe_wls(y, X, g1, g2, w, cl):
    """Returns coefficients, clustered standard errors, R-squared of the full model (weighted), N, iterations."""
    keep = w > 0
    y, X, g1, g2, w, cl = y[keep], X[keep], g1[keep], g2[keep], w[keep], cl[keep]
    g1 = np.unique(g1, return_inverse=True)[1]
    g2 = np.unique(g2, return_inverse=True)[1]
    D, it = demean(np.column_stack([y, X]), g1, g2, w)
    yt, Xt = D[:, 0], D[:, 1:]
    sw = np.sqrt(w)
    b = np.linalg.lstsq(Xt * sw[:, None], yt * sw, rcond=None)[0]
    e = yt - Xt @ b
    XtWX_inv = np.linalg.inv((Xt * w[:, None]).T @ Xt)
    cl = np.unique(cl, return_inverse=True)[1]
    G, N, K = cl.max() + 1, len(y), X.shape[1]
    S = np.zeros((G, K))
    np.add.at(S, cl, Xt * (w * e)[:, None])
    V = XtWX_inv @ (S.T @ S) @ XtWX_inv * G / (G - 1) * (N - 1) / (N - K)
    ybar = np.average(y, weights=w)
    r2 = 1 - np.sum(w * e ** 2) / np.sum(w * (y - ybar) ** 2)
    return b, np.sqrt(np.diag(V)), r2, N, it
