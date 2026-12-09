import os,json,hashlib,urllib.request,numpy as np,pandas as pd
os.makedirs("data/external/raw",exist_ok=True)
raw_p="data/external/raw/mof_week.csv";urllib.request.urlretrieve("https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/week.csv",raw_p)
sha=hashlib.sha256(open(raw_p,"rb").read()).hexdigest()
lines=open(raw_p,encoding="cp932",errors="replace").read().splitlines()
hdr_i=next(i for i,l in enumerate(lines) if "2005" in l or "年" in l and "月" in l)-1
df_m=pd.read_csv(raw_p,encoding="cp932",skiprows=max(0,hdr_i))
print("MOF_COLS:",list(df_m.columns[:12]),"ROWS:",len(df_m),"SHA:",sha[:16])
df_m.to_csv("data/external/mof_week_parsed.csv",index=False,encoding="utf-8")
open("data/external/step1b_fetch_meta.json","w",encoding="utf-8").write(json.dumps({"sha256":sha,"rows":len(df_m),"cols":list(df_m.columns)},ensure_ascii=False,indent=2))
