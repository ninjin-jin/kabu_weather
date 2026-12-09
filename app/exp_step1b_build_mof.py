import os,re,json,unicodedata,numpy as np,pandas as pd
raw=pd.read_csv("data/external/raw/mof_week.csv",encoding="cp932",skiprows=15,header=None)
rows=[]
for _,r in raw.iterrows():
 s=unicodedata.normalize("NFKC",str(r[0]))
 m=re.search(r"(\d{4})[./](\d{1,2})[./](\d{1,2})\s*[~～-]\s*(?:(\d{4})[./])?(\d{1,2})[./](\d{1,2})",s)
 if not m: continue
 y1,m1,d1,y2,m2,d2=m.groups();y2=int(y2) if y2 else int(y1)
 if int(m2)<int(m1) and not m.group(4): y2+=1
 sdt=pd.Timestamp(int(y1),int(m1),int(d1));edt=pd.Timestamp(y2,int(m2),int(d2))
 vals=[pd.to_numeric(str(r[k]).replace(",","").strip(),errors="coerce") for k in (12,13,14)]
 if any(np.isnan(vals)): continue
 rows.append({"week_start":sdt,"week_end":edt,"pub_date":edt+pd.Timedelta(days=5),"acq":vals[0],"disp":vals[1],"net":vals[2]})
mdf=pd.DataFrame(rows).sort_values("week_end").drop_duplicates("week_end").reset_index(drop=True)
assert np.allclose(mdf["acq"]-mdf["disp"],mdf["net"],atol=2.0),"NET_CHECK_FAIL"
mdf["gross"]=mdf["acq"]+mdf["disp"];mdf["net_ratio"]=mdf["net"]/np.maximum(mdf["gross"],1.0)
mdf["regime2014"]=(mdf["week_end"]>="2014-01-01").astype(float)
mdf["net_z52"]=(mdf["net"]-mdf["net"].rolling(52,min_periods=12).mean())/mdf["net"].rolling(52,min_periods=12).std().replace(0,np.nan)
mdf["net_ma4_z"]=(mdf["net"].rolling(4,min_periods=2).mean()-mdf["net"].rolling(52,min_periods=12).mean())/mdf["net"].rolling(52,min_periods=12).std().replace(0,np.nan)
mdf["gross_z52"]=(mdf["gross"]-mdf["gross"].rolling(52,min_periods=12).mean())/mdf["gross"].rolling(52,min_periods=12).std().replace(0,np.nan)
mdf.to_csv("data/external/mof_f6b_weekly.csv",index=False,encoding="utf-8")
print("MOF_VALID_WEEKS:",len(mdf),"RANGE:",str(mdf["week_start"].min().date()),"..",str(mdf["week_end"].max().date()),"PIT_CHECK:PASS")
