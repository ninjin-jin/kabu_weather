import os, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
def expit(z): return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
def avg_prec_np(yt, ys):
    o = np.argsort(-ys, kind="mergesort"); y = yt[o]; pos = y.sum()
    return float(((np.cumsum(y) / np.arange(1, len(y) + 1)) * y).sum() / pos) if pos > 0 else 0.0
def brier_np(yt, yp): return float(np.mean((yt - yp) ** 2))
def fit_platt(s, y):
    w0, w1 = 1.0, 0.0
    for _ in range(30):
        pr = expit(w0 * s + w1); g0, g1 = np.mean((pr - y) * s) + 1e-4 * w0, np.mean(pr - y)
        w = pr * (1.0 - pr) + 1e-6; h00, h01, h11 = np.mean(w * s * s) + 1e-4, np.mean(w * s), np.mean(w)
        det = h00 * h11 - h01 * h01 + 1e-9; w0 -= (h11 * g0 - h01 * g1) / det; w1 -= (-h01 * g0 + h00 * g1) / det
    return np.array([w0, w1])
def fit_pav(s, y):
    bins = np.unique(np.quantile(s, np.linspace(0, 1, 201)))
    idx = np.clip(np.digitize(s, bins) - 1, 0, max(len(bins) - 2, 0)); nb = idx.max() + 1
    w = np.bincount(idx, minlength=nb).astype(float); v = np.bincount(idx, weights=y, minlength=nb) / np.maximum(w, 1.0)
    hi = np.array([bins[min(i + 1, len(bins) - 1)] for i in range(nb)]); m = w > 0; w, v, hi = w[m], v[m], hi[m]; i = 0
    while i < len(v) - 1:
        if v[i] > v[i + 1]:
            nw = w[i] + w[i + 1]; v[i] = (v[i] * w[i] + v[i + 1] * w[i + 1]) / nw; w[i] = nw; hi[i] = hi[i + 1]
            v = np.delete(v, i + 1); w = np.delete(w, i + 1); hi = np.delete(hi, i + 1)
            if i > 0: i -= 1
        else: i += 1
    return hi, v
def pred_pav(hi, v, s): return v[np.clip(np.searchsorted(hi, s, side="left"), 0, len(v) - 1)]
class FastLogistic:
    def __init__(self, c=0.1): self.c = c
    def fit(self, X, y):
        Xb = np.hstack([np.ones((len(X), 1)), X]); lam = 1.0 / (self.c * len(X)); w = np.zeros(Xb.shape[1])
        for _ in range(15):
            pr = expit(Xb @ w); g = (Xb.T @ (pr - y)) / len(X) + np.r_[0.0, lam * w[1:]]
            H = (Xb.T * (pr * (1.0 - pr) + 1e-6)) @ Xb / len(X) + np.diag(np.r_[1e-6, np.full(X.shape[1], lam)])
            w -= np.linalg.solve(H, g)
        self.w = w; return self
    def predict_proba(self, X):
        p = expit(np.hstack([np.ones((len(X), 1)), X]) @ self.w); return np.column_stack([1 - p, p])
class FastGBDT:
    def __init__(self, n_trees=35, lr=0.12, l2=10.0, min_leaf=200):
        self.n_trees, self.lr, self.l2, self.min_leaf = n_trees, lr, l2, min_leaf
    def fit(self, X, y):
        p0 = np.clip(y.mean(), 1e-5, 1 - 1e-5); self.init_z = float(np.log(p0 / (1 - p0)))
        z = np.full(len(y), self.init_z); self.trees = []; sub_s = X[::10]
        self.bins = [np.unique(np.nanquantile(sub_s[:, j], np.linspace(0.05, 0.95, 15))) for j in range(X.shape[1])]
        Xb = [np.where(np.isnan(X[:, j]), -1, np.digitize(X[:, j], self.bins[j])) for j in range(X.shape[1])]
        for _ in range(self.n_trees):
            p = expit(np.clip(z, -20, 20)); g = p - y; h = p * (1 - p); Gt, Ht = g.sum(), h.sum(); bg, bsp = 0.0, None
            for j in range(X.shape[1]):
                xb = Xb[j]; nb = len(self.bins[j]) + 1; m = xb >= 0
                gc = np.bincount(xb[m], weights=g[m], minlength=nb); hc = np.bincount(xb[m], weights=h[m], minlength=nb); cc = np.bincount(xb[m], minlength=nb)
                Gl_a, Hl_a, Cl_a = np.cumsum(gc)[:-1], np.cumsum(hc)[:-1], np.cumsum(cc)[:-1]
                for b in range(len(self.bins[j])):
                    if Cl_a[b] < self.min_leaf or (len(y) - Cl_a[b]) < self.min_leaf: continue
                    Gl, Hl = Gl_a[b], Hl_a[b]; Gr, Hr = Gt - Gl, Ht - Hl
                    gn = 0.5 * (Gl*Gl/(Hl+self.l2) + Gr*Gr/(Hr+self.l2) - Gt*Gt/(Ht+self.l2))
                    if gn > bg: bg = gn; bsp = (j, b, -Gl/(Hl+self.l2), -Gr/(Hr+self.l2))
            if bsp is None: break
            j, b, wl, wr = bsp; z += self.lr * np.where((Xb[j] >= 0) & (Xb[j] <= b), wl, wr)
            self.trees.append((j, self.bins[j][b], wl, wr))
        return self
    def predict_proba(self, X):
        z = np.full(len(X), self.init_z)
        for j, th, wl, wr in self.trees: z += self.lr * np.where((~np.isnan(X[:, j])) & (X[:, j] <= th), wl, wr)
        p = expit(np.clip(z, -20, 20)); return np.column_stack([1 - p, p])
class FastKNN:
    def __init__(self, k=100): self.k = k
    def fit(self, X, y): self.X, self.y = X, y; return self
    def predict_proba(self, X):
        out = np.zeros(len(X))
        for i in range(0, len(X), 4000):
            xb = X[i:i+4000]; d = np.sqrt(np.maximum(np.sum(xb**2,axis=1,keepdims=True)+np.sum(self.X**2,axis=1)-2*(xb@self.X.T),0.0))
            idx = np.argpartition(d, self.k, axis=1)[:, :self.k]; w = 1.0 / (np.take_along_axis(d, idx, axis=1) + 1e-4)
            out[i:i+4000] = (w * self.y[idx]).sum(axis=1) / w.sum(axis=1)
        return np.column_stack([1 - out, out])
