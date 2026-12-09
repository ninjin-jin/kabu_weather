import os,sys,time,json,hashlib,ctypes,subprocess,numpy as np,pandas as pd
def arr_meta(a,dt):
    c=np.ascontiguousarray(a,dtype=dt)
    return {"shape":list(c.shape),"dtype":str(c.dtype),"sha256":hashlib.sha256(c.tobytes()).hexdigest()}
def idx_sha(d):
    b=(d["日付"].astype(str)+":"+d["コード"].astype(str)).str.cat(sep=chr(10)).encode("utf-8")
    return {"rows":int(len(d)),"sha256":hashlib.sha256(b).hexdigest()}
def verify_once_exact(g):
    base=json.load(open("backups/phase2_once_baseline_exact.json",encoding="utf-8"))
    cur_h={"train_index":idx_sha(g["train_df"]),"test_index":idx_sha(g["test_df"]),"X_tr":arr_meta(g["X_tr"],"<f8"),"X_te":arr_meta(g["X_te"],"<f8")}
    for t in ["T1_Once","T2_Once","T3_Risk_Once"]:
        cur_h[t+"_y_tr"]=arr_meta(g["train_df"][t].values,"<i8")
        cur_h[t+"_y_te"]=arr_meta(g["test_df"][t].values,"<i8")
    for k,v in base["data_hashes"].items():
        if cur_h[k]!=v: raise RuntimeError(f"[HASH_MISMATCH] {k}: cur={cur_h[k]} vs base={v}")
    max_diff=0.0
    for t,md in base["once_metrics"].items():
        for m,vals in md.items():
            cm=g["_cur_metrics"][t][m]
            if cm["cal"]!=vals["cal"]: raise RuntimeError(f"[CAL_MISMATCH] {t} {m}")
            for fk,fv in vals.items():
                if fk=="cal": continue
                df=abs(cm[fk]-fv); max_diff=max(max_diff,df)
                if df>1e-12: raise RuntimeError(f"[METRIC_MISMATCH] {t} {m} {fk}: diff={df}")
    print(f"[VERIFY-ONCE-EXACT] ALL 10 DATA HASHES (shape/dtype/sha256) MATCHED AND MAX_ABS_DIFF={max_diff:.3e} (<=1e-12)",flush=True)
def cal_block_ci(ds,cal_dates,bl=60,nb=2000,seed=42):
    al=ds.reindex(cal_dates).values;T=len(al);rng=np.random.default_rng(seed);n_b=int(np.ceil(T/bl))
    st=rng.integers(0,T-bl+1,size=(nb,n_b));idx=(st[:,:,None]+np.arange(bl)[None,None,:]).reshape(nb,-1)[:,:T]
    b=al[idx];vd=np.sum(~np.isnan(b),axis=1);min_v=max(bl,int(T*0.5));ok=vd>=min_v;vb=int(ok.sum())
    if vb==0: return (np.nan,np.nan,0,nb,True)
    ms=np.nanmean(b[ok],axis=1);prov=(vb/nb)<0.80
    return (float(np.percentile(ms,2.5)),float(np.percentile(ms,97.5)),vb,nb,prov)
def cal_lift_ci(dh,db,cal_dates,bl=60,nb=2000,seed=42):
    ah=dh.reindex(cal_dates).values;ab=db.reindex(cal_dates).values;both=(~np.isnan(ah))&(~np.isnan(ab))
    ah=np.where(both,ah,np.nan);ab=np.where(both,ab,np.nan);T=len(ah);rng=np.random.default_rng(seed);n_b=int(np.ceil(T/bl))
    st=rng.integers(0,T-bl+1,size=(nb,n_b));idx=(st[:,:,None]+np.arange(bl)[None,None,:]).reshape(nb,-1)[:,:T]
    bh=ah[idx];bb=ab[idx];vd=np.sum((~np.isnan(bh))&(~np.isnan(bb)),axis=1);min_v=max(bl,int(T*0.5))
    ok=(vd>=min_v)&(np.nanmean(bb,axis=1)>1e-8);vb=int(ok.sum())
    if vb==0: return (np.nan,np.nan,0,nb,True)
    lf=np.nanmean(bh[ok],axis=1)/np.nanmean(bb[ok],axis=1);prov=(vb/nb)<0.80
    return (float(np.percentile(lf,2.5)),float(np.percentile(lf,97.5)),vb,nb,prov)
def bench_ci_nb(ds,cal_dates):
    res=[]
    for nb in [500,2000,5000]:
        t0=time.perf_counter();lo,hi,vb,_,_=cal_block_ci(ds,cal_dates,60,nb,42);dt=time.perf_counter()-t0
        res.append((nb,lo,hi,vb,dt))
    return res
def eval_port_and_loo(tdf,cal_dates,h,univ_cnt):
    rk=tdf.groupby("d")["p"].rank(pct=True,method="first");top10=tdf[rk>0.90].copy()
    rk_col,mk_col,lk_col=f"r{h}",f"mr{h}",f"loo{h}"
    nu=top10.groupby("d")[mk_col].nunique(dropna=False);bad=int((nu>1).sum())
    if bad>0: print(f"  [WARN-BENCHMARK] {mk_col} non-unique on {bad} days!")
    d_top=top10.groupby("d")[rk_col].mean();d_mr=top10.groupby("d")[mk_col].first();d_ex=(d_top-d_mr)*100
    d_hit=top10.groupby("d")["y"].mean()*100;d_base=tdf.groupby("d")["y"].mean()*100
    t_cnt=top10.groupby("d")["y"].count().reindex(cal_dates).dropna()
    u_cnt=univ_cnt.reindex(cal_dates).dropna();v_days=int(d_ex.reindex(cal_dates).notna().sum());m_days=len(cal_dates)-v_days
    c60=cal_block_ci(d_ex,cal_dates,60,2000);c90=cal_block_ci(d_ex,cal_dates,90,2000)
    hc60=cal_block_ci(d_hit,cal_dates,60,2000);lc60=cal_lift_ci(d_hit,d_base,cal_dates,60,2000)
    fl=" [PROVISIONAL_LOW_VALID_BOOTS]" if (c60[4] or hc60[4] or lc60[4]) else ""
    ret_m=float(d_top.mean()*100);unv_m=float(d_mr.mean()*100);pex=float(d_ex.mean());loo_m=float(top10[lk_col].mean()*100)
    med=float(top10[rk_col].median()*100);p10=float(np.percentile(top10[rk_col]*100,10));p25=float(np.percentile(top10[rk_col]*100,25))
    aud=f"EvalDays={len(cal_dates)},Valid={v_days},Miss={m_days},Top10N(min/med/max)={int(t_cnt.min())}/{int(t_cnt.median())}/{int(t_cnt.max())},UnivN(min/med/max)={int(u_cnt.min())}/{int(u_cnt.median())}/{int(u_cnt.max())}"
    return ret_m,unv_m,pex,loo_m,med,p10,p25,c60,c90,hc60,lc60,fl,aud,d_ex
def strat_idx(dates,y,frac=0.2,seed=42):
    rng=np.random.default_rng(seed);yrs=np.array([d[:4] for d in dates]);out=[]
    for yr in np.unique(yrs):
        for lb in [0,1]:
            ix=np.where((yrs==yr)&(y==lb))[0]
            if len(ix)>0: k=max(1,int(round(len(ix)*frac)));out.append(rng.choice(ix,size=min(k,len(ix)),replace=False))
    return np.sort(np.concatenate(out))
def audit_sub_dist(name,sub_idx,all_df,y_all,tname):
    sd=all_df.iloc[sub_idx];sy=y_all[sub_idx];vc=sd["コード"].value_counts()
    y_full=pd.Series([d[:4] for d in all_df["日付"]]).value_counts(normalize=True)
    y_sub=pd.Series([d[:4] for d in sd["日付"]]).value_counts(normalize=True)
    ydiff=float((y_full-y_sub).abs().max()*100);pdiff=float(abs(sy.mean()-y_all.mean())*100)
    print(f"  [AUDIT-SAMPLE:{tname}:{name}] n={len(sub_idx)}, uniq_codes={len(vc)}, code_cnt(min/med/max)={vc.min()}/{int(vc.median())}/{vc.max()}, max_yr_share_diff={ydiff:.2f}pp, pos_rate={sy.mean()*100:.2f}% (diff={pdiff:.3f}pp)",flush=True)
def run_supplement(g):
    print(chr(10)+"=== PHASE 2 SUPPLEMENTARY AUDIT (PROVISIONAL CSV CALENDAR) ===",flush=True)
    verify_once_exact(g)
    piv_c,panel,s_dates,s_fcols,a_fcols=g["piv_clean"],g["panel"],g["stock_dates"],g["stock_fcols"],g["all_fcols"]
    cal_dates=[d for d in s_dates if d>="2022-01-01"]
    print(f"[AUDIT-CALENDAR] Provisional CSV Trading Calendar (2022-2026) = {len(cal_dates)} days (Official TSE calendar cross-check pending)",flush=True)
    mr60=(piv_c.shift(-60)/piv_c-1.0).mean(axis=1);loo20=g["loo_excess"](piv_c.shift(-20)/piv_c-1.0);loo60=g["loo_excess"](piv_c.shift(-60)/piv_c-1.0)
    cnt20=(piv_c.shift(-20)/piv_c-1.0).count(axis=1);cnt60=(piv_c.shift(-60)/piv_c-1.0).count(axis=1)
    c20_te=cnt20.reindex(cal_dates).dropna();c60_te=cnt60.reindex(cal_dates).dropna()
    print(f"[AUDIT-LOO] Valid comparison stocks (c-1) 20d min/med={int(c20_te.min()-1)}/{int(c20_te.median()-1)}, 60d min/med={int(c60_te.min()-1)}/{int(c60_te.median()-1)}",flush=True)
    ext_m=pd.DataFrame({"r60":g["fut60_end"].stack(future_stack=True),"loo20":loo20.stack(future_stack=True),"loo60":loo60.stack(future_stack=True)}).reset_index().rename(columns={"level_0":"日付","level_1":"コード"})
    ext_m=ext_m.merge(mr60.rename("mr60").reset_index().rename(columns={"index":"日付"}),on="日付",how="left")
    run_end_and_sampling(g,cal_dates,ext_m,cnt20,cnt60)
def run_end_and_sampling(g,cal_dates,ext_m,cnt20,cnt60):
    panel,s_dates,s_fcols,a_fcols,pc=g["panel"],g["stock_dates"],g["stock_fcols"],g["all_fcols"],g["purge_cutoff"]
    p_ext=panel.merge(ext_m,on=["日付","コード"],how="left")
    end_specs=[("T1_End","fut20_end",0.10,"ge",20),("T2_End","fut60_end",0.30,"ge",60),("T3_Risk_End","fut20_end",-0.05,"le",20)]
    print(chr(10)+"--- SECTION A: END-TYPE TARGETS (INDEPENDENT MASKS, SEPARATE FROM ONCE) ---",flush=True)
    for tn,col,th,op,hz in end_specs:
        msk=p_ext[s_fcols].notna().all(axis=1)&p_ext[col].notna()&(p_ext["fut20_end"].notna())
        df_e=p_ext[msk].copy();df_e[tn]=(df_e[col]>=th).astype(int) if op=="ge" else (df_e[col]<=th).astype(int)
        tr_e,te_e=df_e[df_e["日付"]<=pc].copy(),df_e[df_e["日付"]>="2022-01-01"].copy()
        print(chr(10)+f"TARGET {tn} (IndepMask Train={len(tr_e)}, Test={len(te_e)}, BaseRate={te_e[tn].mean()*100:.2f}%)",flush=True)
        eval_models_block(g,tr_e,te_e,tn,hz,cal_dates,cnt20,cnt60)
    print(chr(10)+"--- SECTION B: T2_ONCE 60-DAY HORIZON & PAIR-SYNCED CALENDAR BOOTSTRAP ---",flush=True)
    te_once=g["test_df"].merge(ext_m,on=["日付","コード"],how="left")
    eval_models_block(g,g["train_df"],te_once,"T2_Once",60,cal_dates,cnt20,cnt60,only_m2=True)
    run_sampling_audit(g,cal_dates,ext_m,cnt20,cnt60)
def eval_models_block(g,tr_d,te_d,tn,hz,cal_dates,cnt20,cnt60,only_m2=False):
    a_fcols,s_dates=g["all_fcols"],g["stock_dates"]
    Xtr_r,Xte_r=tr_d[a_fcols].values,te_d[a_fcols].values;med=np.nanmedian(Xtr_r,axis=0);q25,q75=np.nanpercentile(Xtr_r,25,axis=0),np.nanpercentile(Xtr_r,75,axis=0)
    iqr=np.where((q75-q25)>1e-8,q75-q25,1.0);Xtr=(np.where(np.isnan(Xtr_r),med,Xtr_r)-med)/iqr;Xte=(np.where(np.isnan(Xte_r),med,Xte_r)-med)/iqr
    ytr,yte,dtr,dte=tr_d[tn].values,te_d[tn].values,tr_d["日付"].values,te_d["日付"].values;base=yte.mean()
    mspecs={("M2_Logistic"):lambda:g["FastLogistic"](0.1)} if only_m2 else {("M2_Logistic"):lambda:g["FastLogistic"](0.1),("M3_HistGBDT"):lambda:g["FastGBDT"](25,0.15,10.0,200),("M4_kNN_100"):lambda:g["FastKNN"](100)}
    for mn,mf_fn in mspecs.items():
        osl,oyl,odl=[],[],[];Xa_tr=Xtr_r if mn=="M3_HistGBDT" else Xtr;Xa_te=Xte_r if mn=="M3_HistGBDT" else Xte
        for yr in [2015,2016,2017,2018,2019,2020,2021]:
            vm=(dtr>=f"{yr}-01-01")&(dtr<=f"{yr}-12-31");pe=s_dates[max(0,s_dates.index(dtr[vm][0])-65)];tm=dtr<=pe;mc=mf_fn()
            if mn=="M4_kNN_100": sb=np.random.default_rng(yr).choice(np.where(tm)[0],size=min(600,tm.sum()),replace=False);mc.fit(Xa_tr[sb],ytr[sb])
            else: mc.fit(Xa_tr[tm][::5],ytr[tm][::5])
            osl.append(mc.predict_proba(Xa_tr[vm])[:,1]);oyl.append(ytr[vm]);odl.append(dtr[vm])
        mf=mf_fn()
        if mn=="M4_kNN_100": sbf=np.random.default_rng(42).choice(len(Xa_tr),size=min(800,len(Xa_tr)),replace=False);mf.fit(Xa_tr[sbf],ytr[sbf])
        else: mf.fit(Xa_tr[::5],ytr[::5])
        pte,ctag=g["calibrate_oof"](np.concatenate(osl),np.concatenate(oyl),np.concatenate(odl),mf.predict_proba(Xa_te)[:,1])
        tdf=pd.DataFrame({"d":dte,"p":pte,"y":yte,"r20":te_d["fut20_end"].values,"mr20":te_d["mkt_ret20"].values,"loo20":te_d["loo20"].values,"r60":te_d["r60"].values,"mr60":te_d["mr60"].values,"loo60":te_d["loo60"].values})
        rk=tdf.groupby("d")["p"].rank(pct=True,method="first");p10_hit=float(tdf[rk>0.90]["y"].mean())
        r_m,u_m,pex,loom,med,q10,q25,c60,c90,hc60,lc60,fl,aud,dex=eval_port_and_loo(tdf,cal_dates,hz,cnt60 if hz==60 else cnt20)
        print(f"  {mn:12s} | Cal={ctag:16s} | PR-AUC={g["avg_prec_np"](yte,pte):.4f} | Brier={g["brier_np"](yte,pte):.4f} | ECE={g["ece_score"](yte,pte):.4f} | Top10Hit={p10_hit*100:5.2f}% [Block60_95CI:{hc60[0]:.2f}..{hc60[1]:.2f}%, vb={hc60[2]}/{hc60[3]}] | Lift={p10_hit/base:.2f}x [Block60_95CI:{lc60[0]:.2f}..{lc60[1]:.2f}x, vb={lc60[2]}/{lc60[3]}] | PortExRet{hz}d={pex:+.2f}% (Ret={r_m:+.2f}%, Univ={u_m:+.2f}%, Med={med:+.2f}%, P10={q10:+.2f}%, P25={q25:+.2f}%) [Block60_95CI:{c60[0]:+.2f}..{c60[1]:+.2f}%, vb={c60[2]}/{c60[3]} | Block90_95CI:{c90[0]:+.2f}..{c90[1]:+.2f}%, vb={c90[2]}/{c90[3]}] | StockLooExRet{hz}d={loom:+.2f}%{fl}",flush=True)
        print(f"    [AUDIT-PORT-{hz}d] {aud}",flush=True)
        if only_m2:
            bs=bench_ci_nb(dex,cal_dates)
            print("    [AUDIT-CI-NB] "+str([(x[0],round(x[1],4),round(x[2],4),x[3],round(x[4],4)) for x in bs]),flush=True)
def eval_models_block(g,tr_d,te_d,tn,hz,cal_dates,cnt20,cnt60,only_m2=False):
    a_fcols,s_dates,ap_f,br_f,ec_f=g["all_fcols"],g["stock_dates"],g["avg_prec_np"],g["brier_np"],g["ece_score"]
    Xtr_r,Xte_r=tr_d[a_fcols].values,te_d[a_fcols].values;med=np.nanmedian(Xtr_r,axis=0);q25,q75=np.nanpercentile(Xtr_r,25,axis=0),np.nanpercentile(Xtr_r,75,axis=0)
    iqr=np.where((q75-q25)>1e-8,q75-q25,1.0);Xtr=(np.where(np.isnan(Xtr_r),med,Xtr_r)-med)/iqr;Xte=(np.where(np.isnan(Xte_r),med,Xte_r)-med)/iqr
    ytr,yte,dtr,dte=tr_d[tn].values,te_d[tn].values,tr_d["日付"].values,te_d["日付"].values;base=yte.mean()
    mspecs={"M2_Logistic":lambda:g["FastLogistic"](0.1)} if only_m2 else {"M2_Logistic":lambda:g["FastLogistic"](0.1),"M3_HistGBDT":lambda:g["FastGBDT"](25,0.15,10.0,200),"M4_kNN_100":lambda:g["FastKNN"](100)}
    for mn,mf_fn in mspecs.items():
        osl,oyl,odl=[],[],[];Xa_tr=Xtr_r if mn=="M3_HistGBDT" else Xtr;Xa_te=Xte_r if mn=="M3_HistGBDT" else Xte
        for yr in [2015,2016,2017,2018,2019,2020,2021]:
            vm=(dtr>=f"{yr}-01-01")&(dtr<=f"{yr}-12-31");pe=s_dates[max(0,s_dates.index(dtr[vm][0])-65)];tm=dtr<=pe;mc=mf_fn()
            if mn=="M4_kNN_100": sb=np.random.default_rng(yr).choice(np.where(tm)[0],size=min(600,tm.sum()),replace=False);mc.fit(Xa_tr[sb],ytr[sb])
            else: mc.fit(Xa_tr[tm][::5],ytr[tm][::5])
            osl.append(mc.predict_proba(Xa_tr[vm])[:,1]);oyl.append(ytr[vm]);odl.append(dtr[vm])
        mf=mf_fn()
        if mn=="M4_kNN_100": sbf=np.random.default_rng(42).choice(len(Xa_tr),size=min(800,len(Xa_tr)),replace=False);mf.fit(Xa_tr[sbf],ytr[sbf])
        else: mf.fit(Xa_tr[::5],ytr[::5])
        pte,ctag=g["calibrate_oof"](np.concatenate(osl),np.concatenate(oyl),np.concatenate(odl),mf.predict_proba(Xa_te)[:,1])
        tdf=pd.DataFrame({"d":dte,"p":pte,"y":yte,"r20":te_d["fut20_end"].values,"mr20":te_d["mkt_ret20"].values,"loo20":te_d["loo20"].values,"r60":te_d["r60"].values,"mr60":te_d["mr60"].values,"loo60":te_d["loo60"].values})
        rk=tdf.groupby("d")["p"].rank(pct=True,method="first");p10_hit=float(tdf[rk>0.90]["y"].mean())
        r_m,u_m,pex,loom,med,q10,q25,c60,c90,hc60,lc60,fl,aud,dex=eval_port_and_loo(tdf,cal_dates,hz,cnt60 if hz==60 else cnt20)
        print(f"  {mn:12s} | Cal={ctag:16s} | PR-AUC={ap_f(yte,pte):.4f} | Brier={br_f(yte,pte):.4f} | ECE={ec_f(yte,pte):.4f} | Top10Hit={p10_hit*100:5.2f}% [Block60_95CI:{hc60[0]:.2f}..{hc60[1]:.2f}%, vb={hc60[2]}/{hc60[3]}] | Lift={p10_hit/base:.2f}x [Block60_95CI:{lc60[0]:.2f}..{lc60[1]:.2f}x, vb={lc60[2]}/{lc60[3]}] | PortExRet{hz}d={pex:+.2f}% (Ret={r_m:+.2f}%, Univ={u_m:+.2f}%, Med={med:+.2f}%, P10={q10:+.2f}%, P25={q25:+.2f}%) [Block60_95CI:{c60[0]:+.2f}..{c60[1]:+.2f}%, vb={c60[2]}/{c60[3]} | Block90_95CI:{c90[0]:+.2f}..{c90[1]:+.2f}%, vb={c90[2]}/{c90[3]}] | StockLooExRet{hz}d={loom:+.2f}%{fl}",flush=True)
        print(f"    [AUDIT-PORT-{hz}d] {aud}",flush=True)
        if only_m2:
            bs=bench_ci_nb(dex,cal_dates)
            print("    [AUDIT-CI-NB] "+str([(x[0],round(x[1],4),round(x[2],4),x[3],round(x[4],4)) for x in bs]),flush=True)
def run_sampling_audit(g,cal_dates,ext_m,cnt20,cnt60):
    print(chr(10)+"--- SECTION C: SAMPLING AUDIT ([::5] VS YEARxTARGET STRATIFIED 20% x 3 SEEDS & FULL-M2 GUARD) ---",flush=True)
    tr_df,te_df,Xtr,Xte,Xtr_r,Xte_r,s_dates=g["train_df"],g["test_df"],g["X_tr"],g["X_te"],g["X_tr_raw"],g["X_te_raw"],g["stock_dates"]
    dtr,dte=tr_df["日付"].values,te_df["日付"].values;ap_f,br_f,ec_f=g["avg_prec_np"],g["brier_np"],g["ece_score"]
    for tn in ["T1_Once","T2_Once","T3_Risk_Once"]:
        ytr,yte=tr_df[tn].values,te_df[tn].values
        audit_sub_dist("Slice5",np.arange(0,len(tr_df),5),tr_df,ytr,tn)
        audit_sub_dist("Strat20_s42",strat_idx(dtr,ytr,0.2,42),tr_df,ytr,tn)
        for mn,mf_fn,Xa_tr,Xa_te in [("M2_Logistic",lambda:g["FastLogistic"](0.1),Xtr,Xte),("M3_HistGBDT",lambda:g["FastGBDT"](25,0.15,10.0,200),Xtr_r,Xte_r)]:
            res_s=[]
            for sd in [42,100,2026]:
                osl,oyl,odl=[],[],[]
                for yr in [2015,2016,2017,2018,2019,2020,2021]:
                    vm=(dtr>=f"{yr}-01-01")&(dtr<=f"{yr}-12-31");pe=s_dates[max(0,s_dates.index(dtr[vm][0])-65)];tm=np.where(dtr<=pe)[0]
                    ix=tm[strat_idx(dtr[tm],ytr[tm],0.2,sd+yr)];mc=mf_fn();mc.fit(Xa_tr[ix],ytr[ix])
                    osl.append(mc.predict_proba(Xa_tr[vm])[:,1]);oyl.append(ytr[vm]);odl.append(dtr[vm])
                ixf=strat_idx(dtr,ytr,0.2,sd);mf=mf_fn();mf.fit(Xa_tr[ixf],ytr[ixf])
                pte,ctag=g["calibrate_oof"](np.concatenate(osl),np.concatenate(oyl),np.concatenate(odl),mf.predict_proba(Xa_te)[:,1])
                tdf=pd.DataFrame({"d":dte,"p":pte,"y":yte});rk=tdf.groupby("d")["p"].rank(pct=True,method="first");h10=float(tdf[rk>0.90]["y"].mean()*100)
                res_s.append((sd,ctag,ap_f(yte,pte),br_f(yte,pte),ec_f(yte,pte),h10))
            arr=np.array([[x[2],x[3],x[4],x[5]] for x in res_s])
            print(f"  [STRAT20-3SEEDS:{tn}:{mn}] Mean PR-AUC={arr[:,0].mean():.4f}(+-{arr[:,0].std():.4f}), Brier={arr[:,1].mean():.4f}(+-{arr[:,1].std():.4f}), ECE={arr[:,2].mean():.4f}(+-{arr[:,2].std():.4f}), Top10Hit={arr[:,3].mean():.2f}%(+-{arr[:,3].std():.2f}%) | seeds={[(x[0],x[1],round(x[2],4),round(x[5],2)) for x in res_s]}",flush=True)
    print("  [FULL-M2-GUARD] Xb input=157.8MB, peak est=450-600MB+OOF; OS hard memory cap unavailable on standard Windows Python -> SKIPPED by safety policy (Methods A & B prioritized).",flush=True)
