import pandas as pd, numpy as np
ETF1={str(x)+".T" for x in range(1617,1634)}
def get_unit(code,cat):
    c=str(code).strip()
    if str(cat)=="業種ETF" or c in ETF1: return 1
    if c.endswith(".T") and len(c)==6: return 100
    return None
def prepare_sim_data(df):
    d=df.copy()
    for col in ["現在値","昨日比(%)","先週比(%)"]: d[col]=pd.to_numeric(d[col],errors="coerce").fillna(0.0)
    ext=d[d["カテゴリ"]=="天気(外部)"].pivot_table(index="日付",columns="名称",values=["現在値","昨日比(%)"])
    t=d[(d["カテゴリ"].isin(["業種ETF"])|d["カテゴリ"].str.startswith("テーマ",na=False))&(d["現在値"]>0)].copy()
    return t.sort_values(["日付","コード"]), ext
def eval_day_signals(g,v,s,fx,nk):
    stop=(v>=3.0) or (nk<-1.5 and s<-1.5)
    out=[]
    for _,r in g.iterrows():
        nm,cd,w,d,px=str(r["名称"]),str(r["コード"]),float(r["先週比(%)"]),float(r["昨日比(%)"]),float(r["現在値"])
        sc=50.0+max(min(w*2.5,25),-25)+max(min(d*2.0,15),-15)
        if v>=3.0: sc+=15 if any(k in nm for k in ["医薬品","食品","情報通信","電力","防衛","通信","鉄道"]) else (-12 if any(k in nm for k in ["半導体","暗号資産","小売","不動産","宇宙"]) else 0)
        if any(k in nm for k in ["半導体","電機","電線"]): sc+=15 if s>=1.0 else (-18 if s<=-1.0 else 0)
        if fx>=155.0 and any(k in nm for k in ["自動車","商社","電機","防衛","機械"]): sc+=10
        elif 0<fx<=145.0 and any(k in nm for k in ["小売","運輸","食品","電力","紙パ"]): sc+=10
        sc=int(round(max(min(sc,99),1)))
        bp=0 if (not stop and sc>=70 and 1.5<=w<4.0 and d>=-0.5) else (1 if (not stop and sc>=70 and 4.0<=w<8.0 and d>0) else 9)
        sr,sf=("全力利確(100%)",1.0) if (w>=12.0 or d>=7.0 or (d>=5.0 and sc<45)) else (("大幅利確(70%)",0.7) if (w>=9.0 or d>=5.0) else (("分割利確(50%)",0.5) if (w>=6.5 or d>=3.5) else (("トレンド悪化撤退",1.0) if (w<=-2.0 and sc<45) else ("",0.0))))
        out.append(dict(code=cd,name=nm,cat=r["カテゴリ"],px=px,sc=sc,bp=bp,sr=sr,sf=sf))
    return pd.DataFrame(out)
def run_backtest(t_df,ext_df,sd,ed,cash0=10000000,max_p=5,alloc=0.25,fee=0.001,hold_d=0,sl_pct=0.0,tp_mode=0,buy_mode=9):
    ds=[d for d in sorted(t_df["日付"].unique()) if sd<=d<=ed]
    if len(ds)<3: return None
    by_d={d:g for d,g in t_df.groupby("日付")}; cash=float(cash0); pos={}; tr=[]; cv=[]; ps=[]; pb=[]
    gv=lambda d,k1,k2,dfv=0.0: float(ext_df.loc[d,(k1,k2)]) if (d in ext_df.index and (k1,k2) in ext_df.columns and pd.notna(ext_df.loc[d,(k1,k2)])) else dfv
    for i,d in enumerate(ds):
        g=by_d[d]; pxm=dict(zip(g["コード"],g["現在値"]))
        for c,f,r,sigd in ps:
            if c in pos and c in pxm and pxm[c]>0:
                pi=pos[c]; u=pi["u"]; cu=pi["q"]//u; su=cu if f>=0.99 else max(1,int(cu*f)) if cu>1 else cu
                if su>0:
                    sq=su*u; px=pxm[c]; net=sq*px*(1-fee); cp=pi["cost"]*(sq/pi["q"]); pnl=net-cp; cash+=net; pi["q"]-=sq; pi["cost"]-=cp
                    tr.append(dict(売買="売却",シグナル日=sigd,約定日=d,コード=c,銘柄名=pi["nm"],数量=sq,単価=px,受渡金額=round(net),実現損益=round(pnl),理由=r,保有日=i-pi["ei"],買い起点=pi["tag"]))
                    if pi["q"]<=0: del pos[c]
        for c,nm,u,tag,sigd in pb:
            if c not in pos and len(pos)<max_p and c in pxm and pxm[c]>0:
                eq=cash+sum(v["q"]*pxm.get(k,v["lp"]) for k,v in pos.items())
                px=pxm[c]; nu=int(min(cash,eq*alloc)//(px*u*(1+fee)))
                if nu>=1:
                    bq=nu*u; tot=bq*px*(1+fee); cash-=tot; pos[c]=dict(nm=nm,q=bq,u=u,cost=tot,ei=i,ep=px,lp=px,tag=tag)
                    tr.append(dict(売買="買付",シグナル日=sigd,約定日=d,コード=c,銘柄名=nm,数量=bq,単価=px,受渡金額=round(tot),実現損益=0,理由=tag,保有日=0))
        for k,v in pos.items():
            if k in pxm and pxm[k]>0: v["lp"]=pxm[k]
        eq=cash+sum(v["q"]*v["lp"] for v in pos.values())
        cv.append(dict(日付=d,総資産=round(eq),現金=round(cash),保有数=len(pos),日経平均=gv(d,"現在値","日経平均株価",np.nan)))
        ps=[]; pb=[]
        if i==len(ds)-1: break
        sig=eval_day_signals(g,gv(d,"昨日比(%)","恐怖指数連動(VIXY)"),gv(d,"昨日比(%)","米国半導体(SOXX)"),gv(d,"現在値","ドル円(USD/JPY)"),gv(d,"昨日比(%)","日経平均株価"))
        sm=sig.set_index("code").to_dict("index")
        for c,pi in pos.items():
            sr=sm.get(c)
            if sr and sr["sf"]>0 and (tp_mode==0 or sr["sf"]>=0.99): ps.append((c,sr["sf"],sr["sr"],d))
            elif sl_pct>0 and (pi["lp"]-pi["ep"])/pi["ep"]*100<=-sl_pct: ps.append((c,1.0,"[比較]損切り(-"+str(int(sl_pct))+"%)",d))
            elif hold_d>0 and (i-pi["ei"])>=hold_d: ps.append((c,1.0,"[比較]保有期限("+str(hold_d)+"日)",d))
        for _,cr in sig[sig["bp"]<9].sort_values(["bp","sc"],ascending=[True,False]).iterrows():
            u=get_unit(cr["code"],cr["cat"])
            if u and cr["code"] not in pos and (buy_mode==9 or cr["bp"]==buy_mode): pb.append((cr["code"],cr["name"],u,"🟢初動買い" if cr["bp"]==0 else "🚀順張り買い",d))
    return dict(curve=pd.DataFrame(cv),trades=pd.DataFrame(tr),pos=pos)
