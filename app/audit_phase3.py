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
    bins = np.unique(np.quantile(s, np.linspace(0, 1, 101)))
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
        for _ in range(12):
            pr = expit(Xb @ w); g = (Xb.T @ (pr - y)) / len(X) + np.r_[0.0, lam * w[1:]]
            H = (Xb.T * (pr * (1.0 - pr) + 1e-6)) @ Xb / len(X) + np.diag(np.r_[1e-6, np.full(X.shape[1], lam)])
            w -= np.linalg.solve(H, g)
        self.w = w; return self
    def predict_proba(self, X):
        p = expit(np.hstack([np.ones((len(X), 1)), X]) @ self.w); return np.column_stack([1 - p, p])
class FastGBDT:
    def __init__(self, n_trees=25, lr=0.15, l2=10.0, min_leaf=200):
        self.n_trees, self.lr, self.l2, self.min_leaf = n_trees, lr, l2, min_leaf
    def fit(self, X, y):
        p0 = np.clip(y.mean(), 1e-5, 1 - 1e-5); self.init_z = float(np.log(p0 / (1 - p0)))
        z = np.full(len(y), self.init_z); self.trees = []; sub_s = X[::20]
        self.bins = [np.unique(np.nanquantile(sub_s[:, j], np.linspace(0.1, 0.9, 9))) if not np.all(np.isnan(sub_s[:, j])) else np.array([]) for j in range(X.shape[1])]
        Xb = [np.where(np.isnan(X[:, j]), -1, np.digitize(X[:, j], self.bins[j])) if len(self.bins[j]) > 0 else np.full(len(X), -1) for j in range(X.shape[1])]
        for _ in range(self.n_trees):
            p = expit(np.clip(z, -20, 20)); g = p - y; h = p * (1 - p); Gt, Ht = g.sum(), h.sum(); bg, bsp = 0.0, None
            for j in range(X.shape[1]):
                if len(self.bins[j]) == 0: continue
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
        for i in range(0, len(X), 25000):
            xb = X[i:i+25000]; d = np.sqrt(np.maximum(np.sum(xb**2,axis=1,keepdims=True)+np.sum(self.X**2,axis=1)-2*(xb@self.X.T),0.0))
            idx = np.argpartition(d, self.k, axis=1)[:, :self.k]; w = 1.0 / (np.take_along_axis(d, idx, axis=1) + 1e-4)
            out[i:i+25000] = (w * self.y[idx]).sum(axis=1) / w.sum(axis=1)
        return np.column_stack([1 - out, out])
print("=== PHASE 2 STEP 3: STRICT OOS VALIDATION (SURVIVOR UNIVERSE 220 STOCKS) ===", flush=True)
df = pd.read_csv(os.path.join("data","weather_log.csv"), encoding="utf-8")
stock_df = df[df["カテゴリ"] == "テーマ(注目)"].copy(); ext_df = df[df["カテゴリ"] != "テーマ(注目)"].copy()
stock_dates = sorted(stock_df["日付"].unique())
piv = stock_df.pivot(index="日付", columns="コード", values="現在値").reindex(stock_dates)
disc_mask = pd.DataFrame(False, index=piv.index, columns=piv.columns)
disc_mask.loc["2009-03-12":"2009-04-01", "2269.T"] = True; disc_mask.loc["2010-01-12":"2012-09-19", "9201.T"] = True
piv_clean = piv.mask(disc_mask)
ret1, mom5, mom20, mom60 = piv_clean/piv_clean.shift(1)-1, piv_clean/piv_clean.shift(5)-1, piv_clean/piv_clean.shift(20)-1, piv_clean/piv_clean.shift(60)-1
dev20, dev60 = piv_clean/piv_clean.rolling(20,min_periods=20).mean()-1, piv_clean/piv_clean.rolling(60,min_periods=60).mean()-1
dd20, vol20 = piv_clean/piv_clean.rolling(20,min_periods=20).max()-1, np.log(piv_clean/piv_clean.shift(1)).rolling(20,min_periods=20).std()
def loo_excess(m):
    s, c = m.sum(axis=1), m.count(axis=1)
    return pd.DataFrame(m.values - (s.values[:, None] - m.fillna(0).values) / np.maximum(c.values[:, None] - m.notna().values, 1), index=m.index, columns=m.columns)
rs5_mkt, rs20_mkt = loo_excess(mom5), loo_excess(mom20); mkt_ret20 = (piv_clean.shift(-20) / piv_clean - 1.0).mean(axis=1)
ext_codes = ["IEF","JPY=X","QQQ","SOXX","VIXY"]
ext_piv = ext_df[ext_df["コード"].isin(ext_codes)].pivot(index="日付", columns="コード", values="現在値").sort_index()
tse_dt = pd.to_datetime(stock_dates); ext_aligned = {}
for c in ext_codes:
    sv = ext_piv[c].dropna(); sdt = pd.to_datetime(sv.index); idx = np.searchsorted(sdt, tse_dt, side="left") - 1
    ok = (idx >= 0) & (np.where(idx >= 0, (tse_dt - sdt[np.maximum(idx, 0)]).days, 999) <= 4)
    for k, src in [(c+"_m1", ext_piv[c]/ext_piv[c].shift(1)-1), (c+"_m5", ext_piv[c]/ext_piv[c].shift(5)-1), (c+"_m20", ext_piv[c]/ext_piv[c].shift(20)-1)]:
        ext_aligned[k] = pd.Series(np.where(ok, src.reindex(sv.index).values[np.maximum(idx, 0)], np.nan), index=stock_dates)
ext_feat_df = pd.DataFrame(ext_aligned, index=stock_dates)
fut20_max = piv_clean.iloc[::-1].rolling(20,min_periods=20).max().iloc[::-1].shift(-1)/piv_clean-1
fut20_min = piv_clean.iloc[::-1].rolling(20,min_periods=20).min().iloc[::-1].shift(-1)/piv_clean-1
fut20_end, fut60_max, fut60_end = piv_clean.shift(-20)/piv_clean-1, piv_clean.iloc[::-1].rolling(60,min_periods=60).max().iloc[::-1].shift(-1)/piv_clean-1, piv_clean.shift(-60)/piv_clean-1
feat_mats = {"ret1":ret1,"mom5":mom5,"mom20":mom20,"mom60":mom60,"dev20":dev20,"dev60":dev60,"dd20":dd20,"vol20":vol20,"rs5_mkt":rs5_mkt,"rs20_mkt":rs20_mkt}
panel = pd.concat([mat.stack(future_stack=True).rename(fn) for fn, mat in feat_mats.items()], axis=1)
for ln, mat in [("fut20_max",fut20_max),("fut20_min",fut20_min),("fut20_end",fut20_end),("fut60_max",fut60_max),("fut60_end",fut60_end)]: panel[ln] = mat.stack(future_stack=True)
panel = panel.reset_index().rename(columns={"level_0":"日付","level_1":"コード"})
panel = panel.merge(ext_feat_df.reset_index().rename(columns={"index":"日付"}), on="日付", how="left").merge(mkt_ret20.rename("mkt_ret20").reset_index().rename(columns={"index":"日付"}), on="日付", how="left")
stock_fcols = list(feat_mats.keys()); all_fcols = stock_fcols + list(ext_feat_df.columns)
valid_df = panel[panel[stock_fcols].notna().all(axis=1) & panel[["fut20_max","fut20_min","fut20_end","fut60_max","fut60_end"]].notna().all(axis=1)].copy()
valid_df["T1_Once"], valid_df["T2_Once"], valid_df["T3_Risk_Once"] = (valid_df["fut20_max"] >= 0.10).astype(int), (valid_df["fut60_max"] >= 0.30).astype(int), (valid_df["fut20_min"] <= -0.05).astype(int)
purge_cutoff = stock_dates[stock_dates.index("2021-12-30") - 60]
train_df, test_df = valid_df[valid_df["日付"] <= purge_cutoff].copy(), valid_df[valid_df["日付"] >= "2022-01-01"].copy()
print(f"[AUDIT-4] Train(<= {purge_cutoff}): {len(train_df)}, Out-of-Sample Test(2022-2026): {len(test_df)}", flush=True)
def eval_block_ci(ds, bl=60, nb=500, seed=42):
    arr = ds.dropna().values; n = len(arr); rng = np.random.default_rng(seed); n_b = int(np.ceil(n / bl))
    st = rng.integers(0, n - bl + 1, size=(nb, n_b)); means = arr[(st[:, :, None] + np.arange(bl)[None, None, :]).reshape(nb, -1)[:, :n]].mean(axis=1)
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))
def ece_score(yt, yp, nb=10):
    bins = np.linspace(0, 1, nb + 1); ece = 0.0
    for i in range(nb):
        m = (yp >= bins[i]) & (yp < (bins[i+1] + (1e-9 if i == nb - 1 else 0)))
        if m.sum() > 0: ece += (m.sum() / len(yt)) * abs(yt[m].mean() - yp[m].mean())
    return float(ece)
def calibrate_oof(os_, oy, od, ts):
    m1, m2 = od < "2019-01-01", od >= "2019-01-01"
    wp = fit_platt(os_[m1], oy[m1]); pp = expit(wp[0] * os_[m2] + wp[1]); hi, v = fit_pav(os_[m1], oy[m1]); pi = pred_pav(hi, v, os_[m2])
    bp, bi = brier_np(oy[m2], pp), brier_np(oy[m2], pi)
    if bp <= bi: wf = fit_platt(os_, oy); return expit(wf[0] * ts + wf[1]), f"Platt({bp:.4f})"
    hif, vf = fit_pav(os_, oy); return pred_pav(hif, vf, ts), f"Isotonic({bi:.4f})"

import sys,json
sys.path.insert(0,"app")
from audit_phase2_ext import arr_meta,idx_sha
print("=== PHASE 3 STEP 1: REPRODUCIBILITY GATE ===",flush=True)
base=json.load(open("backups/phase2_once_baseline_exact.json",encoding="utf-8"))
tr_d,te_d=train_df["日付"].values,test_df["日付"].values
X_tr_raw,X_te_raw=train_df[all_fcols].values,test_df[all_fcols].values
med=np.nanmedian(X_tr_raw,axis=0);q25,q75=np.nanpercentile(X_tr_raw,25,axis=0),np.nanpercentile(X_tr_raw,75,axis=0)
iqr=np.where((q75-q25)>1e-8,q75-q25,1.0)
X_tr,X_te=(np.where(np.isnan(X_tr_raw),med,X_tr_raw)-med)/iqr,(np.where(np.isnan(X_te_raw),med,X_te_raw)-med)/iqr
cur_h={"train_index":idx_sha(train_df),"test_index":idx_sha(test_df),"X_tr":arr_meta(X_tr,np.float64),"X_te":arr_meta(X_te,np.float64)}
for t in ["T1_Once","T2_Once","T3_Risk_Once"]:
    cur_h[t+"_y_tr"]=arr_meta(train_df[t].values,np.int64);cur_h[t+"_y_te"]=arr_meta(test_df[t].values,np.int64)
for k,v in base["data_hashes"].items():
    if cur_h[k]!=v: raise RuntimeError(f"HASH MISMATCH: {k}")
print("[PASS] ALL 10 SHA-256 HASHES MATCHED EXACTLY!",flush=True)

print("=== PHASE 3 STEP 2: OOF DECILES & CONDITIONAL DISTRIBUTIONS ===",flush=True)
df_all=pd.read_csv("data/weather_log.csv").sort_values(["コード","日付"]).reset_index(drop=True)
cc=[c for c in ["終値","現在値","Close","close"] if c in df_all.columns][0];df_all["終値"]=pd.to_numeric(df_all[cc],errors="coerce");g_c=df_all.groupby("コード")["終値"]
for h in [20,60]:
    df_all[f"ret{h}"]=g_c.shift(-h)/df_all["終値"]-1.0
for w in [3,5]:
    for d_pct in [2,3,5]:
        dl=d_pct/100.0; hit_t=np.full(len(df_all),np.nan); rem20=np.full(len(df_all),np.nan); rem60=np.full(len(df_all),np.nan)
        c_arr=df_all["終値"].values; cd_arr=df_all["コード"].values; n_all=len(df_all)
        for tau in range(1,w+1):
            same=(cd_arr[:-tau]==cd_arr[tau:]) if tau>0 else np.ones(n_all,dtype=bool)
            cond=np.zeros(n_all,dtype=bool); cond[:-tau]=same & (c_arr[tau:]<=c_arr[:-tau]*(1.0-dl))
            upd=np.isnan(hit_t) & cond
            hit_t[upd]=tau
            v20=np.zeros(n_all,dtype=bool); v20[:-20]=(cd_arr[:-20]==cd_arr[20:])
            u20=upd & v20; rem20[u20]=c_arr[np.where(u20)[0]+20]/c_arr[np.where(u20)[0]+tau]-1.0
            v60=np.zeros(n_all,dtype=bool); v60[:-60]=(cd_arr[:-60]==cd_arr[60:])
            u60=upd & v60; rem60[u60]=c_arr[np.where(u60)[0]+60]/c_arr[np.where(u60)[0]+tau]-1.0
        df_all[f"dip_hit_w{w}_d{d_pct}"]=np.where(np.isnan(hit_t),0,1)
        df_all[f"dip_rem20_w{w}_d{d_pct}"]=rem20
        df_all[f"dip_rem60_w{w}_d{d_pct}"]=rem60
print("[OK] Dip trajectories computed.",flush=True)

tr_m=train_df[["コード","日付"]].merge(df_all,on=["コード","日付"],how="left")
te_m=test_df[["コード","日付"]].merge(df_all,on=["コード","日付"],how="left")
def get_oof_test(y_tr_v,y_te_v):
    osl,oyl,odl=[],[],[]
    for yr in [2015,2016,2017,2018,2019,2020,2021]:
        vm=(tr_d>=f"{yr}-01-01")&(tr_d<=f"{yr}-12-31")
        pe=stock_dates[max(0,stock_dates.index(tr_d[vm][0])-65)];tm=tr_d<=pe;m=FastLogistic(0.1)
        m.fit(X_tr[tm][::5],y_tr_v[tm][::5]);osl.append(m.predict_proba(X_tr[vm])[:,1]);oyl.append(y_tr_v[vm]);odl.append(tr_d[vm])
    mf=FastLogistic(0.1);mf.fit(X_tr[::5],y_tr_v[::5])
    oof_s=np.concatenate(osl);oof_y=np.concatenate(oyl);oof_d=np.concatenate(odl)
    p_oof,_=calibrate_oof(oof_s,oof_y,oof_d,oof_s);p_te,_=calibrate_oof(oof_s,oof_y,oof_d,mf.predict_proba(X_te)[:,1])
    return oof_d,p_oof,p_te
y1_tr=(tr_m["ret20"]>=0.10).astype(float).values;y1_te=(te_m["ret20"]>=0.10).astype(float).values
od20,po20,pt20=get_oof_test(y1_tr,y1_te)
idx_oof=pd.DataFrame({"コード":train_df.loc[tr_d>="2015-01-01","コード"].values,"日付":od20,"p":po20}).merge(tr_m,on=["コード","日付"],how="left")
bins=np.quantile(po20,np.linspace(0,1,11));bins[0]=-1e9;bins[-1]=1e9
idx_oof["dec"]=np.digitize(idx_oof["p"],bins[1:-1])
te_m["p20"]=pt20;te_m["dec"]=np.digitize(pt20,bins[1:-1])
c1=0.001;lam=0.5;w_b,d_b=5,3
print("=== PHASE 3 RESULTS (H=20d, Cost=0.10%x2, LamES=0.5, Dip=3%/5d) ===",flush=True)
for dec in [0,4,7,9]:
    sub_tr=idx_oof[idx_oof["dec"]==dec].dropna(subset=["ret20"])
    r1_tr=sub_tr["ret20"].values-2*c1;es1=r1_tr[r1_tr<=np.quantile(r1_tr,0.1)].mean();u1=r1_tr.mean()-lam*max(0,-es1)
    hit_tr=sub_tr[f"dip_hit_w{w_b}_d{d_b}"].values==1;rem_tr=sub_tr.loc[hit_tr,f"dip_rem20_w{w_b}_d{d_b}"].dropna().values-2*c1
    q_dip=hit_tr.mean();r2_mix=np.concatenate([rem_tr,np.zeros(max(1,int(len(rem_tr)*(1-q_dip)/max(q_dip,1e-6))))])
    es2=r2_mix[r2_mix<=np.quantile(r2_mix,0.1)].mean();u2=r2_mix.mean()-lam*max(0,-es2)
    sub_te=te_m[te_m["dec"]==dec].dropna(subset=["ret20"])
    real1=(sub_te["ret20"].values-2*c1).mean()*100
    h_te=sub_te[f"dip_hit_w{w_b}_d{d_b}"].values==1;rem_te=sub_te.loc[h_te,f"dip_rem20_w{w_b}_d{d_b}"].dropna().values-2*c1
    real2=(h_te.mean()*rem_te.mean() if len(rem_te)>0 else 0.0)*100
    print(f"Decile {dec+1:2d} | Prior E[A1]={r1_tr.mean()*100:+5.2f}% U(A1)={u1*100:+5.2f}% | Prior qDip={q_dip*100:4.1f}% E[A2]={r2_mix.mean()*100:+5.2f}% U(A2)={u2*100:+5.2f}% | OOS_Real A1={real1:+5.2f}% A2={real2:+5.2f}% A3=0.00%",flush=True)
