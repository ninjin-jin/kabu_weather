import os,sys,json,numpy as np,pandas as pd
sys.path.insert(0,"app")
from audit_phase2_ext import arr_meta,idx_sha
def expit(z): return 1.0/(1.0+np.exp(-np.clip(z,-30,30)))
def brier_np(yt,yp): return float(np.mean((yt-yp)**2))
def fit_platt(s,y):
    w0,w1=1.0,0.0
    for _ in range(30):
        pr=expit(w0*s+w1);g0,g1=np.mean((pr-y)*s)+1e-4*w0,np.mean(pr-y)
        w=pr*(1.0-pr)+1e-6;h00,h01,h11=np.mean(w*s*s)+1e-4,np.mean(w*s),np.mean(w)
        det=h00*h11-h01*h01+1e-9;w0-=(h11*g0-h01*g1)/det;w1-=(-h01*g0+h00*g1)/det
    return np.array([w0,w1])
def fit_pav(s,y):
    bins=np.unique(np.quantile(s,np.linspace(0,1,101)))
    idx=np.clip(np.digitize(s,bins)-1,0,max(len(bins)-2,0));nb=idx.max()+1
    w=np.bincount(idx,minlength=nb).astype(float);v=np.bincount(idx,weights=y,minlength=nb)/np.maximum(w,1.0)
    hi=np.array([bins[min(i+1,len(bins)-1)] for i in range(nb)]);m=w>0;w,v,hi=w[m],v[m],hi[m];i=0
    while i<len(v)-1:
        if v[i]>v[i+1]:
            nw=w[i]+w[i+1];v[i]=(v[i]*w[i]+v[i+1]*w[i+1])/nw;w[i]=nw;hi[i]=hi[i+1]
            v=np.delete(v,i+1);w=np.delete(w,i+1);hi=np.delete(hi,i+1);i=max(0,i-1)
        else: i+=1
    return hi,v
def pred_pav(hi,v,s): return v[np.clip(np.searchsorted(hi,s,side="left"),0,len(v)-1)]
def flog(X,y):
    Xb=np.hstack([np.ones((len(X),1)),X]);lam=1.0/(0.1*len(X));w=np.zeros(Xb.shape[1])
    for _ in range(12):
        pr=expit(Xb@w);g=(Xb.T@(pr-y))/len(X)+np.r_[0.0,lam*w[1:]]
        H=(Xb.T*(pr*(1.0-pr)+1e-6))@Xb/len(X)+np.diag(np.r_[1e-6,np.full(X.shape[1],lam)])
        w-=np.linalg.solve(H,g)
    return w
def cal_oof(os_,oy,od,ts):
    m1,m2=od<"2019-01-01",od>="2019-01-01"
    wp=fit_platt(os_[m1],oy[m1]);pp=expit(wp[0]*os_[m2]+wp[1]);hi,v=fit_pav(os_[m1],oy[m1]);pi=pred_pav(hi,v,os_[m2])
    if brier_np(oy[m2],pp)<=brier_np(oy[m2],pi):
        wf=fit_platt(os_,oy);return expit(wf[0]*ts+wf[1])
    hif,vf=fit_pav(os_,oy);return pred_pav(hif,vf,ts)
df=pd.read_csv(os.path.join("data","weather_log.csv"),encoding="utf-8")
st=df[df["カテゴリ"]=="テーマ(注目)"].copy();ex=df[df["カテゴリ"]!="テーマ(注目)"].copy()
sd=sorted(st["日付"].unique());ld=sd[-1]
piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd)
dm=pd.DataFrame(False,index=piv.index,columns=piv.columns);dm.loc["2009-03-12":"2009-04-01","2269.T"]=True;dm.loc["2010-01-12":"2012-09-19","9201.T"]=True
pc=piv.mask(dm)
ret1,mom5,mom20,mom60=pc/pc.shift(1)-1,pc/pc.shift(5)-1,pc/pc.shift(20)-1,pc/pc.shift(60)-1
dev20,dev60=pc/pc.rolling(20,min_periods=20).mean()-1,pc/pc.rolling(60,min_periods=60).mean()-1
dd20,vol20=pc/pc.rolling(20,min_periods=20).max()-1,np.log(pc/pc.shift(1)).rolling(20,min_periods=20).std()
def loo(m): s,c=m.sum(axis=1),m.count(axis=1);return pd.DataFrame(m.values-(s.values[:,None]-m.fillna(0).values)/np.maximum(c.values[:,None]-m.notna().values,1),index=m.index,columns=m.columns)
rs5,rs20=loo(mom5),loo(mom20)
ecs=["IEF","JPY=X","QQQ","SOXX","VIXY"]
ep=ex[ex["コード"].isin(ecs)].pivot(index="日付",columns="コード",values="現在値").sort_index()
tdt=pd.to_datetime(sd);ea={}
for c in ecs:
    sv=ep[c].dropna();sdt=pd.to_datetime(sv.index);ix=np.searchsorted(sdt,tdt,side="left")-1
    ok=(ix>=0)&(np.where(ix>=0,(tdt-sdt[np.maximum(ix,0)]).days,999)<=4)
    for k,src in [("_m1",ep[c]/ep[c].shift(1)-1),("_m5",ep[c]/ep[c].shift(5)-1),("_m20",ep[c]/ep[c].shift(20)-1)]:
        ea[c+k]=pd.Series(np.where(ok,src.reindex(sv.index).values[np.maximum(ix,0)],np.nan),index=sd)
ef=pd.DataFrame(ea,index=sd)
fm={"ret1":ret1,"mom5":mom5,"mom20":mom20,"mom60":mom60,"dev20":dev20,"dev60":dev60,"dd20":dd20,"vol20":vol20,"rs5_mkt":rs5,"rs20_mkt":rs20}
pnl=pd.concat([m.stack(future_stack=True).rename(fn) for fn,m in fm.items()],axis=1)
pnl["f20x"]=(pc.iloc[::-1].rolling(20,min_periods=20).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f20n"]=(pc.iloc[::-1].rolling(20,min_periods=20).min().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f20e"]=(pc.shift(-20)/pc-1).stack(future_stack=True)
pnl["f60x"]=(pc.iloc[::-1].rolling(60,min_periods=60).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f60e"]=(pc.shift(-60)/pc-1).stack(future_stack=True)
pnl=pnl.reset_index().rename(columns={"level_0":"日付","level_1":"コード"}).merge(ef.reset_index().rename(columns={"index":"日付"}),on="日付",how="left")
sfc=list(fm.keys());afc=sfc+list(ef.columns)
df=pd.read_csv(os.path.join("data","weather_log.csv"),encoding="utf-8")
st=df[df["カテゴリ"]=="テーマ(注目)"].copy();ex=df[df["カテゴリ"]!="テーマ(注目)"].copy()
sd=sorted(st["日付"].unique());ld=sd[-1]
piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd)
dm=pd.DataFrame(False,index=piv.index,columns=piv.columns);dm.loc["2009-03-12":"2009-04-01","2269.T"]=True;dm.loc["2010-01-12":"2012-09-19","9201.T"]=True
pc=piv.mask(dm)
ret1,mom5,mom20,mom60=pc/pc.shift(1)-1,pc/pc.shift(5)-1,pc/pc.shift(20)-1,pc/pc.shift(60)-1
dev20,dev60=pc/pc.rolling(20,min_periods=20).mean()-1,pc/pc.rolling(60,min_periods=60).mean()-1
dd20,vol20=pc/pc.rolling(20,min_periods=20).max()-1,np.log(pc/pc.shift(1)).rolling(20,min_periods=20).std()
def loo(m): s,c=m.sum(axis=1),m.count(axis=1);return pd.DataFrame(m.values-(s.values[:,None]-m.fillna(0).values)/np.maximum(c.values[:,None]-m.notna().values,1),index=m.index,columns=m.columns)
rs5,rs20=loo(mom5),loo(mom20)
ecs=["IEF","JPY=X","QQQ","SOXX","VIXY"]
ep=ex[ex["コード"].isin(ecs)].pivot(index="日付",columns="コード",values="現在値").sort_index()
tdt=pd.to_datetime(sd);ea={}
df=pd.read_csv(os.path.join("data","weather_log.csv"),encoding="utf-8")
st=df[df["カテゴリ"]=="テーマ(注目)"].copy();ex=df[df["カテゴリ"]!="テーマ(注目)"].copy()
sd=sorted(st["日付"].unique());ld=sd[-1]
piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd)
dm=pd.DataFrame(False,index=piv.index,columns=piv.columns);dm.loc["2009-03-12":"2009-04-01","2269.T"]=True;dm.loc["2010-01-12":"2012-09-19","9201.T"]=True
pc=piv.mask(dm)
ret1,mom5,mom20,mom60=pc/pc.shift(1)-1,pc/pc.shift(5)-1,pc/pc.shift(20)-1,pc/pc.shift(60)-1
dev20,dev60=pc/pc.rolling(20,min_periods=20).mean()-1,pc/pc.rolling(60,min_periods=60).mean()-1
dd20,vol20=pc/pc.rolling(20,min_periods=20).max()-1,np.log(pc/pc.shift(1)).rolling(20,min_periods=20).std()
def loo(m): s,c=m.sum(axis=1),m.count(axis=1);return pd.DataFrame(m.values-(s.values[:,None]-m.fillna(0).values)/np.maximum(c.values[:,None]-m.notna().values,1),index=m.index,columns=m.columns)
rs5,rs20=loo(mom5),loo(mom20)
ecs=["IEF","JPY=X","QQQ","SOXX","VIXY"]
ep=ex[ex["コード"].isin(ecs)].pivot(index="日付",columns="コード",values="現在値").sort_index()
tdt=pd.to_datetime(sd);ea={}
for c in ecs:
    sv=ep[c].dropna();sdt=pd.to_datetime(sv.index);ix=np.searchsorted(sdt,tdt,side="left")-1
    ok=(ix>=0)&(np.where(ix>=0,(tdt-sdt[np.maximum(ix,0)]).days,999)<=4)
    for k,src in [("_m1",ep[c]/ep[c].shift(1)-1),("_m5",ep[c]/ep[c].shift(5)-1),("_m20",ep[c]/ep[c].shift(20)-1)]:
        ea[c+k]=pd.Series(np.where(ok,src.reindex(sv.index).values[np.maximum(ix,0)],np.nan),index=sd)
ef=pd.DataFrame(ea,index=sd)
fm={"ret1":ret1,"mom5":mom5,"mom20":mom20,"mom60":mom60,"dev20":dev20,"dev60":dev60,"dd20":dd20,"vol20":vol20,"rs5_mkt":rs5,"rs20_mkt":rs20}
pnl=pd.concat([m.stack(future_stack=True).rename(fn) for fn,m in fm.items()],axis=1)
pnl["f20x"]=(pc.iloc[::-1].rolling(20,min_periods=20).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f20n"]=(pc.iloc[::-1].rolling(20,min_periods=20).min().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f20e"]=(pc.shift(-20)/pc-1).stack(future_stack=True)
pnl["f60x"]=(pc.iloc[::-1].rolling(60,min_periods=60).max().iloc[::-1].shift(-1)/pc-1).stack(future_stack=True)
pnl["f60e"]=(pc.shift(-60)/pc-1).stack(future_stack=True)
pnl=pnl.reset_index().rename(columns={"level_0":"日付","level_1":"コード"}).merge(ef.reset_index().rename(columns={"index":"日付"}),on="日付",how="left")
sfc=list(fm.keys());afc=sfc+list(ef.columns)
vdf=pnl[pnl[sfc].notna().all(axis=1)&pnl[["f20x","f20n","f20e","f60x","f60e"]].notna().all(axis=1)].copy()
vdf["T1_Once"]=(vdf["f20x"]>=0.10).astype(int);vdf["T2_Once"]=(vdf["f60x"]>=0.30).astype(int);vdf["T3_Risk_Once"]=(vdf["f20n"]<=-0.05).astype(int)
pcut=sd[sd.index("2021-12-30")-60];trdf=vdf[vdf["日付"]<=pcut].copy();tedf=vdf[vdf["日付"]>="2022-01-01"].copy()
base=json.load(open("backups/phase2_once_baseline_exact.json",encoding="utf-8"))
trd=trdf["日付"].values;xtr0=trdf[afc].values;xte0=tedf[afc].values
med=np.nanmedian(xtr0,axis=0);q25,q75=np.nanpercentile(xtr0,25,axis=0),np.nanpercentile(xtr0,75,axis=0);iqr=np.where((q75-q25)>1e-8,q75-q25,1.0)
xtr=(np.where(np.isnan(xtr0),med,xtr0)-med)/iqr;xte=(np.where(np.isnan(xte0),med,xte0)-med)/iqr
ch={"train_index":idx_sha(trdf),"test_index":idx_sha(tedf),"X_tr":arr_meta(xtr,np.float64),"X_te":arr_meta(xte,np.float64)}
for t in ["T1_Once","T2_Once","T3_Risk_Once"]: ch[t+"_y_tr"]=arr_meta(trdf[t].values,np.int64);ch[t+"_y_te"]=arr_meta(tedf[t].values,np.int64)
for k,v in base["data_hashes"].items():
    if ch[k]!=v: raise RuntimeError(f"HASH MISMATCH: {k}")
dfa=df.sort_values(["コード","日付"]).reset_index(drop=True);dfa["終値"]=pd.to_numeric(dfa["現在値"],errors="coerce")
dfa["ret20"]=dfa.groupby("コード")["終値"].shift(-20)/dfa["終値"]-1.0
ht=np.full(len(dfa),np.nan);r20=np.full(len(dfa),np.nan);ca=dfa["終値"].values;cda=dfa["コード"].values;na=len(dfa)
for tau in range(1,6):
    cond=np.zeros(na,dtype=bool);cond[:-tau]=(cda[:-tau]==cda[tau:])&(ca[tau:]<=ca[:-tau]*0.97)
    upd=np.isnan(ht)&cond;ht[upd]=tau
    v20=np.zeros(na,dtype=bool);v20[:-20]=(cda[:-20]==cda[20:])
    u20=upd&v20;r20[u20]=ca[np.where(u20)[0]+20]/ca[np.where(u20)[0]+tau]-1.0
dfa["dip_hit"]=np.where(np.isnan(ht),0,1);dfa["dip_rem20"]=r20
trm=trdf[["コード","日付"]].merge(dfa,on=["コード","日付"],how="left")
y1tr=(trm["ret20"]>=0.10).astype(float).values
osl,oyl,odl=[],[],[]
for yr in [2015,2016,2017,2018,2019,2020,2021]:
    vm=(trd>=f"{yr}-01-01")&(trd<=f"{yr}-12-31")
    pe=sd[max(0,sd.index(trd[vm][0])-65)];tm=trd<=pe;wm=flog(xtr[tm][::5],y1tr[tm][::5])
    osl.append(np.hstack([np.ones((vm.sum(),1)),xtr[vm]])@wm);oyl.append(y1tr[vm]);odl.append(trd[vm])
wf=flog(xtr[::5],y1tr[::5]);oofs=np.concatenate(osl);oofy=np.concatenate(oyl);oofd=np.concatenate(odl)
po20=cal_oof(oofs,oofy,oofd,oofs);bins=np.quantile(po20,np.linspace(0,1,11));bins[0]=-1e9;bins[-1]=1e9
ioof=pd.DataFrame({"コード":trdf.loc[trd>="2015-01-01","コード"].values,"日付":oofd,"p":po20}).merge(trm,on=["コード","日付"],how="left")
ioof["dec"]=np.digitize(ioof["p"],bins[1:-1]);dstats={}
for d in range(10):
    s1=ioof[ioof["dec"]==d].dropna(subset=["ret20"]);r1=s1["ret20"].values-0.002
    es1=r1[r1<=np.quantile(r1,0.1)].mean();u1=r1.mean()-0.5*max(0,-es1)
    h1=s1["dip_hit"].values==1;rm1=s1.loc[h1,"dip_rem20"].dropna().values-0.002;qd=h1.mean()
    r2=np.concatenate([rm1,np.zeros(max(1,int(len(rm1)*(1-qd)/max(qd,1e-6))))])
    es2=r2[r2<=np.quantile(r2,0.1)].mean();u2=r2.mean()-0.5*max(0,-es2)
    us={"A1(すぐ参入)":u1,"A2(値下がり待ち)":u2,"A3(見送り)":0.0};best=max(us,key=us.get)
    dstats[d]=(r1.mean()*100,es1*100,u1*100,qd*100,r2.mean()*100,es2*100,u2*100,best)
lat=pnl[pnl["日付"]==ld].set_index("コード");day_st=st[st["日付"]==ld].set_index("コード")
ext_all_na=lat[list(ef.columns)].isna().all(axis=1).all()
print(f"=== PHASE 5 ACTION VALUE EVAL (Date={ld}, Total={len(piv.columns)}) ===")
print("Code | Name | Close | Status | PredProb_ret20_ge10 | Decile | Cond_E[A1] | Cond_ES10_A1 | Cond_U(A1) | Cond_qDip | Cond_E[A2] | Cond_ES10_A2 | Cond_U(A2) | U(A3) | BestAction | Reason")
cnt_ok,cnt_hold,act_cnt=0,0,{"A1(すぐ参入)":0,"A2(値下がり待ち)":0,"A3(見送り)":0}
for c in sorted(piv.columns):
    nm=str(day_st.loc[c,"名称"]) if c in day_st.index else "N/A"
    cl=float(day_st.loc[c,"現在値"]) if c in day_st.index else np.nan
    rsn=[]
    if c not in day_st.index: rsn.append("当日行なし")
    if dm.loc[ld,c]: rsn.append("不連続マスク")
    if not pc[c].iloc[-61:].notna().all(): rsn.append("履歴61日不足")
    if c not in lat.index or lat.loc[c,sfc].isna().any(): rsn.append("個別10特徴量欠損")
    if ext_all_na: rsn.append("外部5指標全遅延")
    if rsn:
        cnt_hold+=1;print(f"{c} | {nm} | {cl:.1f} | 判定保留({chr(44).join(rsn)}) | - | - | - | - | - | - | - | - | - | - | 判定保留 | 欠損・条件未達")
    else:
        cnt_ok+=1;x0=lat.loc[c,afc].values.astype(float);ext_w="(外部一部補完)" if np.isnan(x0[10:]).any() else ""
        xs=(np.where(np.isnan(x0),med,x0)-med)/iqr;sc=float(np.r_[1.0,xs]@wf);pr=float(cal_oof(oofs,oofy,oofd,np.array([sc]))[0])
        dc=int(np.digitize([pr],bins[1:-1])[0]);ea1,es1,ua1,qd,ea2,es2,ua2,best=dstats[dc];act_cnt[best]+=1
        why=f"Decile{dc+1}条件付き効用最大(A1={ua1:+.2f}%,A2={ua2:+.2f}%,A3=0.00%){ext_w}"
        print(f"{c} | {nm} | {cl:.1f} | 判定可能 | {pr*100:.2f}% | D{dc+1} | {ea1:+.2f}% | {es1:+.2f}% | {ua1:+.2f}% | {qd:.1f}% | {ea2:+.2f}% | {es2:+.2f}% | {ua2:+.2f}% | 0.00% | {best} | {why}")
print(f"=== SUMMARY: Judgeable={cnt_ok}, Hold={cnt_hold}, ActionCounts={act_cnt} ===")
lat=pnl[pnl["日付"]==ld].set_index("コード");day_st=st[st["日付"]==ld].set_index("コード")
ext_all_na=lat[list(ef.columns)].isna().all(axis=1).all()
print(f"=== PHASE 5 ACTION VALUE EVAL (Date={ld}, Total={len(piv.columns)}) ===")
print("Code | Name | Close | Status | PredProb_ret20_ge10 | Decile | Cond_E[A1] | Cond_ES10_A1 | Cond_U(A1) | Cond_qDip | Cond_E[A2] | Cond_ES10_A2 | Cond_U(A2) | U(A3) | BestAction | Reason")
cnt_ok,cnt_hold,act_cnt=0,0,{"A1(すぐ参入)":0,"A2(値下がり待ち)":0,"A3(見送り)":0}
for c in sorted(piv.columns):
    nm=str(day_st.loc[c,"名称"]) if c in day_st.index else "N/A"
    cl=float(day_st.loc[c,"現在値"]) if c in day_st.index else np.nan
    rsn=[]
    if c not in day_st.index: rsn.append("当日行なし")
    if dm.loc[ld,c]: rsn.append("不連続マスク")
    if not pc[c].iloc[-61:].notna().all(): rsn.append("履歴61日不足")
    if c not in lat.index or lat.loc[c,sfc].isna().any(): rsn.append("個別10特徴量欠損")
    if ext_all_na: rsn.append("外部5指標全遅延")
    if rsn:
        cnt_hold+=1;print(f"{c} | {nm} | {cl:.1f} | 判定保留({chr(44).join(rsn)}) | - | - | - | - | - | - | - | - | - | - | 判定保留 | 欠損・条件未達")
    else:
        cnt_ok+=1;x0=lat.loc[c,afc].values.astype(float);ext_w="(外部一部補完)" if np.isnan(x0[10:]).any() else ""
        xs=(np.where(np.isnan(x0),med,x0)-med)/iqr;sc=float(np.r_[1.0,xs]@wf);pr=float(cal_oof(oofs,oofy,oofd,np.array([sc]))[0])
        dc=int(np.digitize([pr],bins[1:-1])[0]);ea1,es1,ua1,qd,ea2,es2,ua2,best=dstats[dc];act_cnt[best]+=1
        why=f"Decile{dc+1}条件付き効用最大(A1={ua1:+.2f}%,A2={ua2:+.2f}%,A3=0.00%){ext_w}"
        print(f"{c} | {nm} | {cl:.1f} | 判定可能 | {pr*100:.2f}% | D{dc+1} | {ea1:+.2f}% | {es1:+.2f}% | {ua1:+.2f}% | {qd:.1f}% | {ea2:+.2f}% | {es2:+.2f}% | {ua2:+.2f}% | 0.00% | {best} | {why}")
print(f"=== SUMMARY: Judgeable={cnt_ok}, Hold={cnt_hold}, ActionCounts={act_cnt} ===")
