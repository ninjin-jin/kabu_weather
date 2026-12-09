import numpy as np,pandas as pd
df=pd.read_csv("data/weather_log.csv",encoding="utf-8");st=df[df["カテゴリ"]=="テーマ(注目)"];sd=sorted(st["日付"].unique())
piv=st.pivot(index="日付",columns="コード",values="現在値").reindex(sd);piv.loc["2009-03-12":"2009-04-01","2269.T"]=np.nan;piv.loc["2010-01-12":"2012-09-19","9201.T"]=np.nan
ret1,mom20=piv/piv.shift(1)-1,piv/piv.shift(20)-1;dev20=piv/piv.rolling(20,min_periods=20).mean()-1;dd20=piv/piv.rolling(20,min_periods=20).max()-1;vol20=np.log(piv/piv.shift(1)).rolling(20,min_periods=20).std()
tdt=pd.to_datetime(sd);mdf=pd.read_csv("data/external/mof_f6b_weekly.csv");pdt=pd.to_datetime(mdf["pub_date"]).values;mix=np.searchsorted(pdt,tdt.values,side="right")-1;assert np.all(pdt[np.maximum(mix,0)][mix>=0]<=tdt.values[mix>=0])
f6b=pd.DataFrame(dict([(k,np.where(mix>=0,mdf[c].values[np.maximum(mix,0)],np.nan)) for k,c in [("f6b_net_z52","net_z52"),("f6b_net_ma4_z","net_ma4_z"),("f6b_gross_z52","gross_z52"),("f6b_net_ratio","net_ratio"),("f6b_reg2014","regime2014")]]),index=sd)
up,dn,cnt=(ret1>0).sum(1),(ret1<0).sum(1),ret1.count(1).replace(0,np.nan)
f7=pd.DataFrame(dict(f7_adv=up/cnt,f7_adr20=up.rolling(20,min_periods=20).sum()/dn.rolling(20,min_periods=20).sum().replace(0,np.nan),f7_abv20=(dev20>0).sum(1)/cnt,f7_hi20=(dd20>=-0.02).sum(1)/cnt),index=sd)
mv=vol20.mean(1);f8=pd.DataFrame(dict(f8_cs1=ret1.std(1),f8_iqr20=mom20.quantile(0.75,1)-mom20.quantile(0.25,1),f8_mvol=mv,f8_vreg=mv/mv.rolling(60,min_periods=60).mean()-1),index=sd)
pd.concat([f6b,f7,f8],axis=1).to_csv("data/external/step1b_daily_feats.csv",index_label="日付");print("DAILY_FEATS_SAVED:PASS",len(sd))
