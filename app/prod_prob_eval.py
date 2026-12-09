import os,sys,json,hashlib,numpy as np,pandas as pd
sys.path.insert(0,"app");from audit_phase2_ext import arr_meta,idx_sha
def expit(z): return 1.0/(1.0+np.exp(-np.clip(z,-30,30)))
def brier_np(yt,yp): return float(np.mean((yt-yp)**2))
def fit_platt(s,y):
 w0,w1=1.0,0.0
 for _ in range(30): pr=expit(w0*s+w1);g0,g1=np.mean((pr-y)*s)+1e-4*w0,np.mean(pr-y);w=pr*(1.0-pr)+1e-6;h00,h01,h11=np.mean(w*s*s)+1e-4,np.mean(w*s),np.mean(w);det=h00*h11-h01*h01+1e-9;w0-=(h11*g0-h01*g1)/det;w1-=(-h01*g0+h00*g1)/det
 return np.array([w0,w1])
def fit_pav(s,y):
 bins=np.unique(np.quantile(s,np.linspace(0,1,101)));idx=np.clip(np.digitize(s,bins)-1,0,max(len(bins)-2,0));nb=idx.max()+1;w=np.bincount(idx,minlength=nb).astype(float);v=np.bincount(idx,weights=y,minlength=nb)/np.maximum(w,1.0);hi=np.array([bins[min(i+1,len(bins)-1)] for i in range(nb)]);m=w>0;w,v,hi=w[m],v[m],hi[m];i=0
 while i<len(v)-1:
  if v[i]>v[i+1]: nw=w[i]+w[i+1];v[i]=(v[i]*w[i]+v[i+1]*w[i+1])/nw;w[i]=nw;hi[i]=hi[i+1];v=np.delete(v,i+1);w=np.delete(w,i+1);hi=np.delete(hi,i+1);i=max(0,i-1)
  else: i+=1
 return hi,v
def pred_pav(hi,v,s): return v[np.clip(np.searchsorted(hi,s,side="left"),0,len(v)-1)]
def cal_oof(os_,oy,od,ts):
 m1,m2=od<"2019-01-01",od>="2019-01-01";wp=fit_platt(os_[m1],oy[m1]);pp=expit(wp[0]*os_[m2]+wp[1]);hi,v=fit_pav(os_[m1],oy[m1]);pi=pred_pav(hi,v,os_[m2])
 if brier_np(oy[m2],pp)<=brier_np(oy[m2],pi): wf=fit_platt(os_,oy);return expit(wf[0]*ts+wf[1])
 hif,vf=fit_pav(os_,oy);return pred_pav(hif,vf,ts)
def flog(X,y):
 Xb=np.hstack([np.ones((len(X),1)),X]);lam=1.0/(0.1*len(X));w=np.zeros(Xb.shape[1])
 for _ in range(12): pr=expit(Xb@w);g=(Xb.T@(pr-y))/len(X)+np.r_[0.0,lam*w[1:]];H=(Xb.T*(pr*(1.0-pr)+1e-6))@Xb/len(X)+np.diag(np.r_[1e-6,np.full(X.shape[1],lam)]);w-=np.linalg.solve(H,g)
 return w
df=pd.read_csv(os.path.join("data","weather_log.csv"),encoding="utf-8")
st=df[df["カテゴリ"]=="テーマ(注目)"].copy();ex=df[df["カテゴリ"]!="テーマ(注目)"].copy()
sd=sorted(st["日付"].unique());ld=sd[-1];piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd)
dm=pd.DataFrame(False,index=piv.index,columns=piv.columns);dm.loc["2009-03-12":"2009-04-01","2269.T"]=True;dm.loc["2010-01-12":"2012-09-19","9201.T"]=True;pc=piv.mask(dm)
ret1,mom5,mom20,mom60=pc/pc.shift(1)-1,pc/pc.shift(5)-1,pc/pc.shift(20)-1,pc/pc.shift(60)-1
dev20,dev60=pc/pc.rolling(20,min_periods=20).mean()-1,pc/pc.rolling(60,min_periods=60).mean()-1
dd20,vol20=pc/pc.rolling(20,min_periods=20).max()-1,np.log(pc/pc.shift(1)).rolling(20,min_periods=20).std()
def loo(m): s,c=m.sum(axis=1),m.count(axis=1);return pd.DataFrame(m.values-(s.values[:,None]-m.fillna(0).values)/np.maximum(c.values[:,None]-m.notna().values,1),index=m.index,columns=m.columns)
rs5,rs20=loo(mom5),loo(mom20);mv=vol20.mean(axis=1)
f8_df=pd.DataFrame(dict(f8_cs1=ret1.std(axis=1),f8_iqr20=mom20.quantile(0.75,axis=1)-mom20.quantile(0.25,axis=1),f8_mvol=mv,f8_vreg=mv/mv.rolling(60,min_periods=60).mean()-1),index=sd)
ecs=["IEF","JPY=X","QQQ","SOXX","VIXY"];ep=ex[ex["コード"].isin(ecs)].pivot(index="日付",columns="コード",values="現在値").sort_index();tdt=pd.to_datetime(sd);ea=dict()
for c in ecs:
 sv=ep[c].dropna();sdt=pd.to_datetime(sv.index);ix=np.searchsorted(sdt,tdt,side="left")-1;ok=(ix>=0)&(np.where(ix>=0,(tdt-sdt[np.maximum(ix,0)]).days,999)<=4)
 for k,src in [("_m1",ep[c]/ep[c].shift(1)-1),("_m5",ep[c]/ep[c].shift(5)-1),("_m20",ep[c]/ep[c].shift(20)-1)]: ea[c+k]=pd.Series(np.where(ok,src.reindex(sv.index).values[np.maximum(ix,0)],np.nan),index=sd)
ef=pd.DataFrame(ea,index=sd);fm=dict(ret1=ret1,mom5=mom5,mom20=mom20,mom60=mom60,dev20=dev20,dev60=dev60,dd20=dd20,vol20=vol20,rs5_mkt=rs5,rs20_mkt=rs20)
pnl=pd.concat([m.stack(future_stack=True).rename(fn) for fn,m in fm.items()],axis=1);pnl["f20x"]=(pc.iloc[::-1].rolling(20,min_periods=20).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True);pnl["f20n"]=(pc.iloc[::-1].rolling(20,min_periods=20).min().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True);pnl["f20e"]=(pc.shift(-20)/pc-1).stack(future_stack=True);pnl["f60x"]=(pc.iloc[::-1].rolling(60,min_periods=60).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True);pnl["f60e"]=(pc.shift(-60)/pc-1).stack(future_stack=True)
pnl=pnl.reset_index().rename(columns=dict(level_0="日付",level_1="コード")).merge(ef.reset_index().rename(columns=dict(index="日付")),on="日付",how="left").merge(f8_df.reset_index().rename(columns=dict(index="日付")),on="日付",how="left")
sfc=list(fm.keys());c25=sfc+list(ef.columns);c8=["f8_cs1","f8_iqr20","f8_mvol","f8_vreg"];c29=c25+c8
vdf=pnl[pnl[sfc].notna().all(axis=1)&pnl[["f20x","f20n","f20e","f60x","f60e"]].notna().all(axis=1)].copy();vdf["T1_Once"]=(vdf["f20x"]>=0.10).astype(int);vdf["T3_Risk_Once"]=(vdf["f20n"]<=-0.05).astype(int);vdf["Ret20_10"]=(vdf["f20e"]>=0.10).astype(int)
pcut=sd[sd.index("2021-12-30")-60];trdf=vdf[vdf["日付"]<=pcut].copy();base=json.load(open("backups/phase2_once_baseline_exact.json",encoding="utf-8"));assert idx_sha(trdf)==base["data_hashes"]["train_index"]
trd=trdf["日付"].values;lat=pnl[pnl["日付"]==ld].set_index("コード");codes=sorted(piv.columns)
def fit_pred(cols,tgt):
 xtr0=trdf[cols].values;med=np.nanmedian(xtr0,axis=0);q25,q75=np.nanpercentile(xtr0,25,axis=0),np.nanpercentile(xtr0,75,axis=0);iqr=np.where((q75-q25)>1e-8,q75-q25,1.0);xtr=(np.where(np.isnan(xtr0),med,xtr0)-med)/iqr;ytr=trdf[tgt].values;osl,oyl,odl=[],[],[]
 for yr in range(2015,2022): vm=(trd>=f"{yr}-01-01")&(trd<=f"{yr}-12-31");pe=sd[max(0,sd.index(trd[vm][0])-65)];tm=trd<=pe;wm=flog(xtr[tm][::5],ytr[tm][::5]);osl.append(np.hstack([np.ones((vm.sum(),1)),xtr[vm]])@wm);oyl.append(ytr[vm]);odl.append(trd[vm])
 wf=flog(xtr[::5],ytr[::5]);oofs=np.concatenate(osl);oofy=np.concatenate(oyl);oofd=np.concatenate(odl);xlat0=lat.reindex(codes)[cols].values;xlat=(np.where(np.isnan(xlat0),med,xlat0)-med)/iqr;p_lat=cal_oof(oofs,oofy,oofd,np.hstack([np.ones((len(xlat),1)),xlat])@wf);return p_lat,wf,med,iqr
p_t1_b,_,_,_=fit_pred(c25,"T1_Once");p_r20_b,_,_,_=fit_pred(c25,"Ret20_10");p_t3_b,_,_,_=fit_pred(c25,"T3_Risk_Once")
p_t1_n,w_t1,_,_=fit_pred(c25,"T1_Once");p_r20_n,w_r20,_,_=fit_pred(c25,"Ret20_10");p_t3_n,w_t3,_,_=fit_pred(c29,"T3_Risk_Once")
f8_ref=pd.read_csv("data/external/step1b_daily_feats.csv").set_index("日付")[c8];pit_max_diff=float(np.nanmax(np.abs(f8_df.values-f8_ref.reindex(sd).values)))
out_df=pd.DataFrame(dict(日付=ld,コード=codes,P_T1_Once=p_t1_n,P_Ret20_10=p_r20_n,P_T3_Risk_Once=p_t3_n));out_df.to_csv("data/external/prod_latest_probs.csv",index=False,encoding="utf-8")
rep=dict(date=ld,n_stocks=len(out_df),feat_counts=dict(T1_Once=len(c25),Ret20_10=len(c25),T3_Risk_Once=len(c29)),f8_cols=c8,pit_max_diff=pit_max_diff,na_count=int(out_df.isna().sum().sum()),t1_exact_match=bool(np.allclose(p_t1_b,p_t1_n,atol=1e-12)),r20_exact_match=bool(np.allclose(p_r20_b,p_r20_n,atol=1e-12)),t3_changed=bool(not np.allclose(p_t3_b,p_t3_n,atol=1e-6)),t3_mean_before=float(p_t3_b.mean()),t3_mean_after=float(p_t3_n.mean()));open("data/external/prod_f8_verification.json","w",encoding="utf-8").write(json.dumps(rep,indent=2));print(json.dumps(rep,indent=2))
