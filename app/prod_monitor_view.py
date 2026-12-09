import os,json
import pandas as pd
import streamlit as st

def _f(v,fmt):
    return fmt.format(v) if isinstance(v,(int,float)) and v==v else chr(45)

def render_prod_monitor(base_dir,np_sec):
    ext=os.path.join(base_dir,chr(100)+chr(97)+chr(116)+chr(97),chr(101)+chr(120)+chr(116)+chr(101)+chr(114)+chr(110)+chr(97)+chr(108))
    st_p=os.path.join(ext,chr(112)+chr(114)+chr(111)+chr(100)+chr(95)+chr(109)+chr(111)+chr(110)+chr(105)+chr(116)+chr(111)+chr(114)+chr(95)+chr(115)+chr(116)+chr(97)+chr(116)+chr(117)+chr(115)+chr(46)+chr(106)+chr(115)+chr(111)+chr(110))
    pr_p=os.path.join(ext,chr(112)+chr(114)+chr(111)+chr(100)+chr(95)+chr(108)+chr(97)+chr(116)+chr(101)+chr(115)+chr(116)+chr(95)+chr(112)+chr(114)+chr(111)+chr(98)+chr(115)+chr(46)+chr(99)+chr(115)+chr(118))
    lg_p=os.path.join(ext,chr(112)+chr(114)+chr(111)+chr(100)+chr(95)+chr(112)+chr(105)+chr(112)+chr(101)+chr(108)+chr(105)+chr(110)+chr(101)+chr(95)+chr(114)+chr(117)+chr(110)+chr(46)+chr(108)+chr(111)+chr(103))
    np_sec(chr(30435)+chr(35222)+chr(38754)+chr(12539)+chr(26412)+chr(30058)+chr(35686)+chr(25106),chr(26085)+chr(12293)+chr(12398)+chr(19979)+chr(33853)+chr(35686)+chr(25106)+chr(24773)+chr(22577)+chr(65286)+chr(23455)+chr(36939)+chr(29992)+chr(23455)+chr(32318)+chr(29031)+chr(21512))
    if not os.path.exists(st_p):
        st.info("本番監視ステータスファイル待機中です。次回の自動観測後に表示されます。")
        return
    try:
        data=json.load(open(st_p,encoding="utf-8"))
    except Exception as e:
        st.error(f"監視ステータス読込エラー: {e}")
        return
    status=str(data.get("status","UNKNOWN"))
    anoms=data.get("anomalies") or []
    ds=data.get("daily_summary") or dict()
    ev=data.get("evaluation") or dict()
    if status!="OK" or anoms:
        st.error(f"🚨【監視異常検知】ステータス: {status} ／ 検知内容: {anoms}")
    st.markdown("#### A. 本日の短期20日 下落警戒状況（T3_Risk_Once・観測指標に基づく参考目安）")
    st.caption("※保有銘柄のリスクを再点検するための参考目安であり、売却指示や将来の下落保証ではありません。")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("最新予測日 / 監視銘柄数",str(data.get("latest_date","-")),f"対象 {ds.get('n_stocks','-')}銘柄")
    c2.metric("警戒確率 平均 / 標準偏差",_f(ds.get("t3_mean"),"{:.2%}"),f"SD {_f(ds.get('t3_std'),'{:.2%}')}")
    c3.metric("本日の要注意銘柄（上位10%・約2回に1回下落リスク）",f"{ds.get('top10_count','-')}銘柄","上位10%抽出枠")
    c4.metric("上位10% 境界確率",_f(ds.get("top10_cut"),"{:.2%}"),"29特徴量モデル(M0_F8)")
    f8_df=pd.DataFrame([dict(指標=k,最新観測値=_f(ds.get(k),"{:.5f}"),シフト異常="検知あり" if any(k in str(a) for a in anoms) else "正常範囲(±3σ内)") for k in ["f8_cs1","f8_iqr20","f8_mvol","f8_vreg"]])
    st.dataframe(f8_df,width="stretch",hide_index=True)
    if os.path.exists(pr_p):
        try:
            pdf=pd.read_csv(pr_p)
            pcol=[x for x in pdf.columns if "t3" in x.lower() and ("prob" in x.lower() or "risk" in x.lower() or "pred" in x.lower())]
            pcol=pcol[0] if pcol else pdf.columns[-1]
            t10=pdf.sort_values(pcol,ascending=False).head(int(ds.get("top10_count",22))).copy()
            t10.insert(0,"警戒順位",range(1,len(t10)+1))
            show_c=[x for x in ["警戒順位","コード","名称",pcol,"f8_cs1","f8_iqr20","f8_mvol","f8_vreg"] if x in t10.columns]
            st.dataframe(t10[show_c],width="stretch",hide_index=True)
        except Exception as e:
            st.warning(f"警戒銘柄一覧の読込に失敗しました: {e}")
    f8_df=pd.DataFrame([dict(指標=k,最新観測値=_f(ds.get(k),"{:.5f}"),シフト異常="検知あり" if any(k in str(a) for a in anoms) else "正常範囲(±3σ内)") for k in ["f8_cs1","f8_iqr20","f8_mvol","f8_vreg"]])
    st.dataframe(f8_df,width="stretch",hide_index=True)
    if os.path.exists(pr_p):
        try:
            pdf=pd.read_csv(pr_p)
            pcol=[x for x in pdf.columns if "t3" in x.lower() and ("prob" in x.lower() or "risk" in x.lower() or "pred" in x.lower())]
            pcol=pcol[0] if pcol else pdf.columns[-1]
            t10=pdf.sort_values(pcol,ascending=False).head(int(ds.get("top10_count",22))).copy()
            t10.insert(0,"警戒順位",range(1,len(t10)+1))
            show_c=[x for x in ["警戒順位","コード","名称",pcol,"f8_cs1","f8_iqr20","f8_mvol","f8_vreg"] if x in t10.columns]
            st.dataframe(t10[show_c],width="stretch",hide_index=True)
        except Exception as e:
            st.warning(f"警戒銘柄一覧の読込に失敗しました: {e}")
    st.markdown("#### C. 本番監視・日次パイプライン稼働状態")
    last_log="実行ログ未生成"
    if os.path.exists(lg_p):
        lines=[x.strip() for x in open(lg_p,encoding="utf-8",errors="replace").readlines() if x.strip()]
        if lines:
            last_log=lines[-1]
    s1,s2,s3=st.columns(3)
    s1.metric("監視ステータス",status,f"異常検知 {len(anoms)}件")
    s2.metric("対象予測日",str(data.get("latest_date","-")),f"評価済 {res_d}日 / 経過待 {pen_d}日")
    s3.metric("パイプラインログ","稼働記録あり" if os.path.exists(lg_p) else "待機中",last_log[:48])
    st.caption(f"直近実行ログ: {last_log}")
