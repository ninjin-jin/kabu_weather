import os,json,numpy as np,pandas as pd
OUT_DIR=os.path.join("data","external")
PROB_P=os.path.join(OUT_DIR,"prod_latest_probs.csv")
HIST_P=os.path.join(OUT_DIR,"prod_monitor_history.csv")
DAILY_P=os.path.join(OUT_DIR,"prod_monitor_daily.csv")
STAT_P=os.path.join(OUT_DIR,"prod_monitor_status.json")
C8=["f8_cs1","f8_iqr20","f8_mvol","f8_vreg"]
df=pd.read_csv(os.path.join("data","weather_log.csv"),encoding="utf-8")
st=df[df["カテゴリ"]=="テーマ(注目)"].copy()
sd=sorted(st["日付"].unique());d_idx={d:i for i,d in enumerate(sd)}
piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd)
dm=pd.DataFrame(False,index=piv.index,columns=piv.columns)
dm.loc["2009-03-12":"2009-04-01","2269.T"]=True;dm.loc["2010-01-12":"2012-09-19","9201.T"]=True
pc=piv.mask(dm);ret1=pc/pc.shift(1)-1;mom20=pc/pc.shift(20)-1
vol20=np.log(pc/pc.shift(1)).rolling(20,min_periods=20).std();mv=vol20.mean(axis=1)
f8=pd.DataFrame(dict(f8_cs1=ret1.std(axis=1),f8_iqr20=mom20.quantile(0.75,axis=1)-mom20.quantile(0.25,axis=1),f8_mvol=mv,f8_vreg=mv/mv.rolling(60,min_periods=60).mean()-1),index=sd)
pr=pd.read_csv(PROB_P,encoding="utf-8");ld=str(pr["日付"].iloc[0])
pr["t3_rank"]=pr["P_T3_Risk_Once"].rank(ascending=False,method="min").astype(int)
n_top10=max(1,int(round(len(pr)*0.10)));n_top20=max(1,int(round(len(pr)*0.20)))
pr["alert_top10"]=(pr["t3_rank"]<=n_top10).astype(int);pr["alert_top20"]=(pr["t3_rank"]<=n_top20).astype(int)
for c in C8: pr[c]=float(f8.loc[ld,c])
hist=pd.read_csv(HIST_P,encoding="utf-8") if os.path.exists(HIST_P) else pd.DataFrame()
hist=pd.concat([hist[hist["日付"]!=ld],pr],ignore_index=True) if len(hist) else pr.copy()
f20n=(pc.iloc[::-1].rolling(20,min_periods=20).min().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True).rename("realized_min20")
f20e=(pc.shift(-20)/pc-1).stack(future_stack=True).rename("realized_ret20")
rlz=pd.concat([f20n,f20e],axis=1).reset_index().rename(columns=dict(level_0="日付",level_1="コード"))
hist=hist.drop(columns=["realized_min20","realized_ret20","actual_T3","resolved"],errors="ignore").merge(rlz,on=["日付","コード"],how="left")
hist["resolved"]=hist["realized_min20"].notna().astype(int)
hist["actual_T3"]=np.where(hist["resolved"]==1,(hist["realized_min20"]<=-0.05).astype(int),np.nan)
hist.to_csv(HIST_P,index=False,encoding="utf-8")
d_row=dict(日付=ld,n_stocks=len(pr),top10_count=int(pr["alert_top10"].sum()),top10_cut=float(pr.loc[pr["alert_top10"]==1,"P_T3_Risk_Once"].min()),t3_mean=float(pr["P_T3_Risk_Once"].mean()),t3_std=float(pr["P_T3_Risk_Once"].std()),**{c:float(f8.loc[ld,c]) for c in C8})
dly=pd.read_csv(DAILY_P,encoding="utf-8") if os.path.exists(DAILY_P) else pd.DataFrame()
dly=pd.concat([dly[dly["日付"]!=ld],pd.DataFrame([d_row])],ignore_index=True) if len(dly) else pd.DataFrame([d_row])
dly.to_csv(DAILY_P,index=False,encoding="utf-8")
b_f8=f8.loc["2022-01-01":"2026-12-31"];anoms=[]
if pr[["P_T3_Risk_Once"]+C8].isna().any().any(): anoms.append("NA_DETECTED")
if d_row["t3_std"]<1e-4: anoms.append("LOW_PROB_DISPERSION")
for c in C8:
 mu,sdv=float(b_f8[c].mean()),float(b_f8[c].std());z=(d_row[c]-mu)/max(sdv,1e-9)
 if abs(z)>3.0: anoms.append(f"F8_SHIFT:{c}(z={z:.2f})")
res=hist[hist["resolved"]==1];pend=hist[hist["resolved"]==0]
def calc_m(g):
 if len(g)==0: return None
 tp=int(((g["alert_top10"]==1) & (g["actual_T3"]==1)).sum());fp=int(((g["alert_top10"]==1) & (g["actual_T3"]==0)).sum())
 fn=int(((g["alert_top10"]==0) & (g["actual_T3"]==1)).sum());tn=int(((g["alert_top10"]==0) & (g["actual_T3"]==0)).sum())
 n_eval=int(len(g));n_alt=tp+fp;n_drop=tp+fn;n_days=int(g["日付"].nunique())
 prec=round(tp/n_alt,4) if n_alt>0 else None;fdr=round(fp/n_alt,4) if n_alt>0 else None
 fnr=round(fn/n_drop,4) if n_drop>0 else None;rec=round(tp/n_drop,4) if n_drop>0 else None
 notes=[]
 if n_alt==0: notes.append("警戒銘柄0件のため的中率・誤警戒率は評価不能")
 if n_drop==0: notes.append("実際の下落銘柄0件のため見逃し率・再現率は評価不能")
 if n_days<20: notes.append(f"評価済み日数が{n_days}日と少ないため参考値（優劣断定不可）")
 return dict(resolved_dates=n_days,evaluated_stocks=n_eval,alerted_stocks=n_alt,actual_drop_stocks=n_drop,tp=tp,fp=fp,fn=fn,tn=tn,precision=prec,top10_hit=prec,fnr=fnr,fdr=fdr,recall=rec,evaluable=(prec is not None and fnr is not None),note=" / ".join(notes) if notes else "OK")
m_agg={k:calc_m(g) for k,g in sorted(res.groupby(res["日付"].str.slice(0,7)))} if len(res) else {}
y_agg={k:calc_m(g) for k,g in sorted(res.groupby(res["日付"].str.slice(0,4)))} if len(res) else {}
ev=dict(resolved_dates=int(res["日付"].nunique()),pending_dates=int(pend["日付"].nunique()),overall=calc_m(res) if len(res) else None,monthly=m_agg,yearly=y_agg)
st_out=dict(latest_date=ld,status="OK" if not anoms else "WARN",anomalies=anoms,daily_summary=d_row,evaluation=ev)
open(STAT_P,"w",encoding="utf-8").write(json.dumps(st_out,ensure_ascii=False,indent=2));print(json.dumps(st_out,ensure_ascii=False,indent=2))
