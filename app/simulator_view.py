import os, pandas as pd, streamlit as st
from simulator_engine import prepare_sim_data, run_backtest
@st.cache_data(ttl=3600,show_spinner=False)
def _load(cp,mt): return prepare_sim_data(pd.read_csv(cp))
def _brk(df,col):
    rows=[]
    for k,g in df.groupby(col):
        w=g[g["実現損益"]>0]["実現損益"]; l=g[g["実現損益"]<=0]["実現損益"]
        pf=round(w.sum()/abs(l.sum()),2) if len(l)>0 and l.sum()<0 else 99.9
        rows.append(dict(区分=k,決済数=len(g),勝率=str(round((g["実現損益"]>0).mean()*100,1))+"%",平均利益=round(w.mean()) if len(w)>0 else 0,平均損失=round(l.mean()) if len(l)>0 else 0,PF=pf,合計損益=round(g["実現損益"].sum())))
    return pd.DataFrame(rows)
def _ablation(t,ext,sd,ed,im,mp,al):
    cs=[("B0_区分A基準",0,0.0,0,9),("B1_分割利確オフ",0,0.0,1,9),("B2_保有期限20日",20,0.0,0,9),("B3_損切5%のみ",0,5.0,0,9),("B4_3条件組合せ",20,5.0,1,9),("B5_B4+順張り限定",20,5.0,1,1),("B6_B4+初動限定",20,5.0,1,0)]; out=[]
    for nm,hd,slp,tpm,bm in cs:
        r=run_backtest(t,ext,sd,ed,im*10000,mp,al/100.0,0.001,hd,slp,tpm,bm); cv,tr=r["curve"],r["trades"]; sl=tr[tr["売買"]=="売却"]; pk=cv["総資産"].cummax(); dd=((cv["総資産"]-pk)/pk*100).min(); inv=(1-cv["現金"]/cv["総資産"]).mean()*100; nk=(cv["日経平均"].iloc[-1]/cv["日経平均"].iloc[0]-1)*100; ret=(cv["総資産"].iloc[-1]/(im*10000)-1)*100
        out.append(dict(条件=nm,最終資産=round(cv["総資産"].iloc[-1]),損益率=round(ret,2),最大DD=round(dd,2),買付=len(tr)-len(sl),決済=len(sl),勝率=round((sl["実現損益"]>0).mean()*100,1),期待値=round(sl["実現損益"].mean()),平均保有日=round(sl["保有日"].mean(),1),投資比率=round(inv,1),対日経差=round(ret-nk,2)))
    return pd.DataFrame(out)
def render_simulator():
    st.markdown("### 📈 投資シミュレーター（過去の新聞紙面サイン再現・時点バックテスト）")
    st.caption("※過去の各営業日の新聞紙面に実際に表示された買い候補・売却判断のみを使い、翌営業日終値で約定した場合の資産推移を再現します（未来データ不使用・参考試算）。")
    bd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cp=os.path.join(bd,"data","weather_log.csv") if os.path.exists(os.path.join(bd,"data","weather_log.csv")) else os.path.join(bd,"data","weather_cloud.csv")
    t,ext=_load(cp,os.path.getmtime(cp)); ds=sorted(t["日付"].unique())
    c1,c2,c3,c4,c5=st.columns(5)
    im=c1.number_input("初期資金(万円)",100,100000,1000,100)
    sd=c2.selectbox("開始日",ds,index=max(0,len(ds)-250)); ed=c3.selectbox("終了日",ds,index=len(ds)-1)
    mp=c4.slider("最大同時保有銘柄数",1,15,5); al=c5.slider("1銘柄上限(%)",10,100,25,5)
    st.caption("【前提】翌営業日終値約定 ／ 片道コスト0.10%(往復0.20%) ／ 売買単位：業種ETF=1口・日本個別株=100株")
    if sd>=ed: st.error("終了日は開始日より後にしてください"); return
    res=run_backtest(t,ext,sd,ed,im*10000,mp,al/100.0,0.001,0,0.0)
    if not res or res["curve"].empty: st.warning("データ不足"); return
    cv,tr,op=res["curve"],res["trades"],res["pos"]; eq1=float(cv["総資産"].iloc[-1]); eq0=float(im*10000); ret=(eq1-eq0)/eq0*100
    sl=tr[tr["売買"]=="売却"] if not tr.empty else pd.DataFrame(); wr=(sl["実現損益"]>0).mean()*100 if not sl.empty else 0.0
    tabs=st.tabs(["1. 標準モード","2. 自分の資産モード","3. 売買履歴","4. 保有期間分析","5. 年間イベント・税制","6. リスク分析","7. ベンチマーク比較","8. 改善分析"])
    with tabs[0]:
        st.subheader("【区分A】新聞の実際の売買サインのみによる基本再現")
        m1,m2,m3,m4=st.columns(4)
        m1.metric("最終総資産",f"{eq1:,.0f}円",f"{eq1-eq0:+,.0f}円 ({ret:+.2f}%)"); m2.metric("決済回数",f"{len(sl)}回",f"買付 {len(tr)-len(sl)}回"); m3.metric("決済勝率",f"{wr:.1f}%"); m4.metric("期末現金",f"{float(cv["現金"].iloc[-1]):,.0f}円",f"保有 {len(op)}銘柄")
        st.line_chart(cv.set_index("日付")[[ "総資産","現金" ]])
    with tabs[1]: st.info("次回拡張：現在の保有銘柄・現金・NISA口座枠を入力して試算する画面を接続します。")
    with tabs[2]:
        if not tr.empty: st.dataframe(tr,width="stretch",hide_index=True); st.download_button("📥 CSV保存",tr.to_csv(index=False).encode("utf-8-sig"),f"trades_{sd}_{ed}.csv")
    with tabs[3]:
        if not sl.empty: st.write(f"平均保有: **{sl["保有日"].mean():.1f}営業日**"); st.markdown("**① 売却理由別の損益構造**"); st.dataframe(_brk(sl,"理由"),width="stretch",hide_index=True); st.markdown("**② 買い起点別（初動 vs 順張り）の成績分解**"); st.dataframe(_brk(sl,"買い起点"),width="stretch",hide_index=True)
    with tabs[4]:
        if not sl.empty: s2=sl.copy(); s2["年"]=s2["約定日"].str[:4]; yr=s2.groupby("年").agg(決済数=("実現損益","count"),税引前損益=("実現損益","sum")).reset_index(); yr["特定口座税額目安(20.315%)"]=yr["税引前損益"].apply(lambda x:round(x*0.20315) if x>0 else 0); st.dataframe(yr,width="stretch",hide_index=True)
    with tabs[5]:
        pk=cv["総資産"].cummax(); dd=(cv["総資産"]-pk)/pk*100; st.metric("最大ドローダウン",f"{dd.min():.2f}%"); st.area_chart(pd.DataFrame({"DD(%)":dd.values},index=cv["日付"]))
    with tabs[6]:
        bm=cv.dropna(subset=["日経平均"]).copy()
        if not bm.empty and float(bm["日経平均"].iloc[0])>0:
            bm["シミュレーター(開始=100)"]=bm["総資産"]/float(bm["総資産"].iloc[0])*100; bm["日経平均(開始=100)"]=bm["日経平均"]/float(bm["日経平均"].iloc[0])*100
            r1=float(bm["シミュレーター(開始=100)"].iloc[-1])-100; r2=float(bm["日経平均(開始=100)"].iloc[-1])-100
            b1,b2,b3=st.columns(3); b1.metric("シミュレーター",f"{r1:+.2f}%"); b2.metric("日経平均",f"{r2:+.2f}%"); b3.metric("超過リターン",f"{r1-r2:+.2f}%")
            st.line_chart(bm.set_index("日付")[[ "シミュレーター(開始=100)","日経平均(開始=100)" ]])
    with tabs[7]:
        cb1,cb2,cb3,cb4=st.columns(4); hd=cb1.selectbox("保有期限(営業日,0=なし)",[0,10,15,20,30],index=3); slp=cb2.selectbox("終値損切り(%,0=なし)",[0.0,3.0,5.0,8.0,10.0],index=2); tpm=1 if cb3.checkbox("分割利確をオフ(本命まで保有)",value=True) else 0; bms=cb4.selectbox("買いシグナル",["すべて","順張り買い限定","初動買い限定"],index=1); bm=1 if bms=="順張り買い限定" else (0 if bms=="初動買い限定" else 9)
        rb=run_backtest(t,ext,sd,ed,im*10000,mp,al/100.0,0.001,hd,slp,tpm,bm)
        if rb and not rb["curve"].empty:
            eb=float(rb["curve"]["総資産"].iloc[-1]); trb=rb["trades"]; slb=trb[trb["売買"]=="売却"] if not trb.empty else pd.DataFrame()
            st.dataframe(pd.DataFrame([dict(区分="区分A：基本(新聞サインのみ)",最終資産=f"{eq1:,.0f}円",リターン=f"{ret:+.2f}%",決済数=len(sl)),dict(区分=f"区分B：比較(期限{hd}日/損切-{slp:.0f}%)",最終資産=f"{eb:,.0f}円",リターン=f"{(eb-eq0)/eq0*100:+.2f}%",決済数=len(slb))]),width="stretch",hide_index=True)

        if st.button("📊 B0〜B6 改善要因一括比較を実行"): st.dataframe(_ablation(t,ext,sd,ed,im,mp,al),width="stretch",hide_index=True)
