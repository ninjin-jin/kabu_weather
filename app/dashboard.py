import os
import sys
import ipo_sensor
import main as weather_main
import news_sensor
import numpy as np
import pandas as pd
import ranking_sensor
import streamlit as st
import whale_sensor

st.set_page_config(page_title="日本株・気象観測ダッシュボード", page_icon="🧭", layout="wide")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "weather_log.csv") if os.path.exists(os.path.join(BASE_DIR, "data", "weather_log.csv")) else os.path.join(BASE_DIR, "data", "weather_cloud.csv")
NEWS_PATH = os.path.join(BASE_DIR, "data", "news_log.csv")
RANK_PATH = os.path.join(BASE_DIR, "data", "ranking_log.csv")
IPO_PATH = os.path.join(BASE_DIR, "data", "ipo_log.csv")


@st.cache_data(ttl=3600)
def load_weather_data(path, mtime):
    df = pd.read_csv(path)
    piv = df.pivot_table(index="日付", columns="名称", values="昨日比(%)").fillna(0)
    st_df = df[df["カテゴリ"].str.startswith("テーマ") | (df["カテゴリ"] == "日経主力")]
    lu = st_df[st_df["昨日比(%)"] >= 14.5][["日付", "名称", "コード", "現在値", "昨日比(%)"]].copy()
    sm = lu.groupby(["名称", "コード"]).agg(急騰回数=("日付", "count"), 直近の発生日=("日付", "max"), 最大上昇率=("昨日比(%)", "max")).reset_index().sort_values(["急騰回数", "直近の発生日"], ascending=[False, False])
    sm["最大上昇率"] = sm["最大上昇率"].map(lambda x: f"+{x:.1f}%")
    return df, piv, lu, sm


st.markdown("""<style>.stApp{background-color:#ffffff;color:#111827;}.np-mast{border-bottom:3px double #111827;padding:4px 4px 14px 4px;margin-bottom:14px;background:#ffffff;}.np-meta{display:flex;justify-content:space-between;font-size:12px;color:#374151;border-bottom:1px solid #cbd5e1;padding-bottom:4px;margin-bottom:8px;flex-wrap:wrap;gap:6px;}.np-title{font-family:Yu Mincho,Hiragino Mincho ProN,serif;font-size:30px;font-weight:900;letter-spacing:0.12em;color:#111827;text-align:center;line-height:1.2;}.np-sub{text-align:center;font-size:12px;color:#4b5563;margin-top:4px;letter-spacing:0.06em;}.np-sec{border-left:4px solid #111827;padding:8px 12px;margin:24px 0 12px 0;font-size:19px;font-weight:900;color:#111827;background:#f8fafc;letter-spacing:0.04em;}.np-badge{background:#111827;color:#ffffff;padding:2px 8px;font-size:12px;font-weight:700;margin-right:8px;vertical-align:middle;}.np-lead{border-left:4px solid #94a3b8;padding:12px 16px;background:#f8fafc;margin-bottom:18px;}.np-lead-h{font-size:21px;font-weight:900;color:#111827;line-height:1.4;margin-bottom:8px;}.np-lead-b{font-size:14.5px;font-weight:400;color:#334155;line-height:1.75;}</style>""",unsafe_allow_html=True)
def np_sec(badge,title):
    st.markdown(f"<div class=np-sec><span class=np-badge>{badge}</span>{title}</div>",unsafe_allow_html=True)
if not os.path.exists(CSV_PATH):
    st.warning("右上の「最新紙面を更新」ボタンを押してください。")
    st.stop()
df,piv,limit_up_df,summary_lu=load_weather_data(CSV_PATH,os.path.getmtime(CSV_PATH))
dates=sorted(df["日付"].unique(),reverse=True)
db_mode="ローカル20年DB" if os.path.basename(CSV_PATH)=="weather_log.csv" else "クラウド5年DB"
PAGES=["📰 日本株マーケット新聞","📈 投資シミュレーター","🗄️ データ・検証管理"]
qp_p=st.query_params.get("page","")
if "nav_radio" not in st.session_state or qp_p!=st.session_state.get("_last_qp",""):
    st.session_state["nav_radio"]=qp_p if qp_p in PAGES else PAGES[0]
    st.session_state["_last_qp"]=qp_p
st.sidebar.markdown("### 🧭 メニュー切替")
sel_p=st.sidebar.radio("画面を選択",PAGES,key="nav_radio",label_visibility="collapsed")
if sel_p!=st.session_state.get("_last_qp",""):
    st.session_state["_last_qp"]=sel_p
    st.query_params["page"]=sel_p
    st.rerun()
st.sidebar.divider()
if sel_p==PAGES[0]:
    st.sidebar.markdown("### 🗞️ 紙面設定・データ")
    selected_date=st.sidebar.selectbox("📅 発行日（観測日）を選択",dates)
    day_df=df[df["日付"]==selected_date]
    st.sidebar.markdown(f"**接続DB:** {db_mode}\n\n**収録日数:** {len(dates):,}日分\n\n**監視銘柄:** {len(day_df)}銘柄")
    if st.sidebar.button("🔄 最新紙面を更新（全センサー観測）",type="primary",width="stretch"):
        pbar=st.sidebar.progress(0,text="0% - 観測準備中...")
        try:
            weather_main.update_prices_only(progress_cb=lambda p,t:pbar.progress(p,text=t))
            pbar.progress(50,text="50% - 日銀・要人・防衛ニュース取得中...")
            news_sensor.fetch_news()
            pbar.progress(75,text="75% - 値上がり・ストップ高・熱気取得中...")
            ranking_sensor.fetch_rankings()
            pbar.progress(90,text="90% - 2026年IPO情報を取得中...")
            ipo_sensor.fetch_ipo()
            st.cache_data.clear()
            pbar.progress(100,text="100% - 更新完了！")
        except Exception as e:
            st.sidebar.error(f"更新エラー: {e}")
        st.rerun()
elif sel_p==PAGES[1]:
    import simulator_view
    simulator_view.render_simulator()
    st.stop()
elif sel_p==PAGES[2]:
    import data_admin_view
    data_admin_view.render_data_admin(BASE_DIR,CSV_PATH,dates,db_mode,np_sec)
    st.stop()
m=day_df[day_df["カテゴリ"]=="天気(外部)"].set_index("名称")
themes=day_df[day_df["カテゴリ"].str.startswith("テーマ")].sort_values("先週比(%)",ascending=False)
sectors=day_df[day_df["カテゴリ"]=="業種ETF"].sort_values("先週比(%)",ascending=False)
v_val=float(m.loc["恐怖指数連動(VIXY)","昨日比(%)"]) if "恐怖指数連動(VIXY)" in m.index else 0.0
s_val=float(m.loc["米国半導体(SOXX)","昨日比(%)"]) if "米国半導体(SOXX)" in m.index else 0.0
fx_val=float(m.loc["ドル円(USD/JPY)","現在値"]) if "ドル円(USD/JPY)" in m.index else 0.0
@st.cache_data(ttl=1800,show_spinner=False)
def fetch_n225_live():
    try:
        import yfinance as yf
        h=yf.Ticker("^N225").history(period="5d")
        if len(h).__ge__(2):
            c0,c1=float(h["Close"].iloc[-1]),float(h["Close"].iloc[-2])
            return c0,(c0-c1)/c1*100.0
    except Exception:
        pass
    return 0.0,0.0
if "日経平均株価" in m.index and float(m.loc["日経平均株価","現在値"]).__gt__(0):
    nk_val,nk_chg=float(m.loc["日経平均株価","現在値"]),float(m.loc["日経平均株価","昨日比(%)"])
else:
    nk_val,nk_chg=fetch_n225_live()
def c_jp(val):
    return "#dc2626" if val.real.__gt__(0) else ("#2563eb" if val.real.__lt__(0) else "#111827")
nk_col=c_jp(nk_chg)
s_col=c_jp(s_val)
v_col="#2563eb" if v_val.__ge__(3.0) else "#dc2626"
v_txt=f"⚠️ 警戒風（不安指数 {v_val:+.2f}%急上昇）" if v_val.__ge__(3.0) else f"☀️ 穏やか（不安指数 {v_val:+.2f}%低下）"
top_s_txt=f"{sectors.iloc[0][chr(21517)+chr(31216)].replace(chr(12304)+chr(26989)+chr(31278)+chr(12305),str())} ({sectors.iloc[0][chr(20808)+chr(36913)+chr(27604)+chr(40)+chr(37)+chr(41)]:+.1f}%)" if not sectors.empty else "-"
bot_s_txt=f"{sectors.iloc[-1][chr(21517)+chr(31216)].replace(chr(12304)+chr(26989)+chr(31278)+chr(12305),str())} ({sectors.iloc[-1][chr(20808)+chr(36913)+chr(27604)+chr(40)+chr(37)+chr(41)]:+.1f}%)" if not sectors.empty else "-"
nk_mean="👉 強気相場：新規買いを積極的に検討" if nk_chg>=1.0 else ("👉 様子見相場：無理な新規買いは控える" if nk_chg>-0.5 else ("👉 下落相場：新規買いは見送り推奨" if nk_chg>-2.0 else "👉 暴落警戒：新規買い禁止・現金防衛"))
semi_mean="👉 日本の半導体・ハイテク株に追い風" if s_val>=1.0 else ("👉 日本の半導体・ハイテク株は材料難" if s_val>-1.0 else "👉 日本の半導体・ハイテク株は売り警戒")
fx_mean="👉 輸出・防衛株に追い風（小売・食品は逆風）" if fx_val>=155.0 else ("👉 小売・食品株に追い風（輸出株は逆風）" if 0<fx_val<=145.0 else "👉 為替による業種偏りなし")
v_mean="👉 海外勢の投げ売り警戒（日本株も連れ安注意）" if v_val>=3.0 else "👉 海外からの投げ売りリスク低（日本市場は崩れにくい）"
sec_mean=f"👉 資金は「{sectors.iloc[0][chr(21517)+chr(31216)].replace(chr(12304)+chr(26989)+chr(31278)+chr(12305),str())}」に集中（弱気業種は回避）" if not sectors.empty else "👉 資金移動は小幅"
m_c1,m_c2=st.columns([4.2,1])
with m_c1:
    st.markdown(f"""<div style="font-size:12px;color:#374151;padding-top:8px;">📅 発行日：<b>{selected_date}</b> ｜ {db_mode}（全{len(dates):,}日収録） ｜ 日本株 気象観測・市場分析紙</div>""",unsafe_allow_html=True)
with m_c2:
    if st.button("🔄 最新データを観測",type="primary",width="stretch",key="top_obs_btn"):
        pbar=st.progress(0,text="0% - 観測準備中...")
        try:
            weather_main.update_prices_only(progress_cb=lambda p,t:pbar.progress(p,text=t))
            pbar.progress(50,text="50% - ニュース取得中...")
            news_sensor.fetch_news()
            pbar.progress(75,text="75% - ランキング取得中...")
            ranking_sensor.fetch_rankings()
            pbar.progress(90,text="90% - IPO情報取得中...")
            ipo_sensor.fetch_ipo()
            st.cache_data.clear()
            pbar.progress(100,text="100% - 完了！")
        except Exception as e:
            st.error(f"更新エラー: {e}")
        st.rerun()
st.markdown(f"""<div class=np-mast style="margin-top:4px;"><div class=np-title>日本株 気象観測新聞</div><div class=np-sub>KABU WEATHER DAILY ― 市場の風向き・資金循環・過去20年検証</div></div>""",unsafe_allow_html=True)
st.markdown(f"""<div style="display:grid;grid-template-columns:repeat(5,1fr);border-bottom:1px solid #e2e8f0;padding-bottom:10px;background:#ffffff;margin-bottom:16px;font-size:13px;"><div style="padding:8px 10px;border-right:1px solid #cbd5e1;"><div style="font-size:13px;color:#475569;font-weight:400;margin-bottom:4px;">🇯🇵 日本：日経平均株価</div><div style="font-size:20px;font-weight:900;line-height:1.2;color:{nk_col};">{nk_val:,.0f}円 ({nk_chg:+.2f}%)</div><div style="font-size:12.5px;color:#1e293b;font-weight:600;margin-top:6px;line-height:1.4;">{nk_mean}</div></div><div style="padding:8px 10px;border-right:1px solid #cbd5e1;"><div style="font-size:13px;color:#475569;font-weight:400;margin-bottom:4px;">🇺🇸 海外：米国半導体指数</div><div style="font-size:20px;font-weight:900;line-height:1.2;color:{s_col};">{s_val:+.2f}%</div><div style="font-size:12.5px;color:#1e293b;font-weight:600;margin-top:6px;line-height:1.4;">{semi_mean}</div></div><div style="padding:8px 10px;border-right:1px solid #cbd5e1;"><div style="font-size:13px;color:#475569;font-weight:400;margin-bottom:4px;">🇺🇸 海外：ドル円為替</div><div style="font-size:20px;font-weight:900;line-height:1.2;color:#111827;">{fx_val:.2f}円</div><div style="font-size:12.5px;color:#1e293b;font-weight:600;margin-top:6px;line-height:1.4;">{fx_mean}</div></div><div style="padding:8px 10px;border-right:1px solid #cbd5e1;"><div style="font-size:13px;color:#475569;font-weight:400;margin-bottom:4px;">🇺🇸 海外：市場の不安度（VIX系）</div><div style="font-size:17px;font-weight:900;color:{v_col};line-height:1.2;">{v_txt}</div><div style="font-size:12.5px;color:#1e293b;font-weight:600;margin-top:6px;line-height:1.4;">{v_mean}</div></div><div style="padding:8px 10px;"><div style="font-size:13px;color:#475569;font-weight:400;margin-bottom:4px;">🇯🇵 日本：国内業種トップ / ワースト</div><div style="font-size:13px;font-weight:800;"><span style="color:#dc2626;">▲{top_s_txt}</span> / <span style="color:#2563eb;">▼{bot_s_txt}</span></div><div style="font-size:12.5px;color:#1e293b;font-weight:600;margin-top:6px;line-height:1.4;">{sec_mean}</div></div></div>""",unsafe_allow_html=True)
whale_plus=[]
try:
    wdf=whale_sensor.get_whale_status()
    for _,wr in wdf[wdf["代表銘柄1ヶ月騰落(%)"].__ge__(2.0)].iterrows():
        whale_plus.append(str(wr["投資家・機関"])+" "+str(wr["注目・主力銘柄"]))
except Exception:
    pass
whale_text=" ".join(whale_plus)
hot_codes=set()
if os.path.exists(RANK_PATH):
    try:
        rdf_now=pd.read_csv(RANK_PATH)
        for txt in rdf_now[rdf_now["日付"]==selected_date]["概要"].astype(str):
            hot_codes.add(txt.split(" ")[0])
    except Exception:
        pass
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_stock_news(q_name):
    try:
        import urllib.parse, feedparser
        q = urllib.parse.quote(f"{q_name} 株")
        url = f"https://google.com{q}{amp}hl=ja{amp}gl=JP{amp}ceid=JP:ja"
        feed = feedparser.parse(url)
        titles = [e.title.split(" - ")[0] for e in feed.entries[:2]]
        return " ／ ".join(titles) if titles else ""
    except Exception:
        return ""

def calc_scores(sub_df):
    rows = []
    for _, row in sub_df.iterrows():
        name = str(row["名称"])
        code_clean = str(row["コード"]).replace(".T", "")
        w_chg = float(row["先週比(%)"])
        d_chg = float(row["昨日比(%)"])
        score = 50.0
        reasons = []
        score += max(min(w_chg * 2.5, 25), -25)
        score += max(min(d_chg * 2.0, 15), -15)
        if w_chg >= 3.0:
            reasons.append(f"資金流入強(週{w_chg:+.1f}%)")
        elif w_chg <= -2.0:
            reasons.append(f"資金流出(週{w_chg:+.1f}%)")
        if v_val >= 3.0:
            if any(k in name for k in ["医薬品", "食品", "情報通信", "電力", "防衛", "通信", "鉄道"]):
                score += 15; reasons.append("警戒風下の避難先")
            elif any(k in name for k in ["半導体", "暗号資産", "小売", "不動産", "宇宙"]):
                score -= 12; reasons.append("VIXY急騰の逆風")
        if any(k in name for k in ["半導体", "電機", "電線"]):
            if s_val >= 1.0:
                score += 15; reasons.append(f"SOXX追い風({s_val:+.1f}%)")
            elif s_val <= -1.0:
                score -= 18; reasons.append(f"SOXX急落の逆風({s_val:+.1f}%)")
        if fx_val >= 155.0 and any(k in name for k in ["自動車", "商社", "電機", "防衛", "機械"]):
            score += 10; reasons.append("円安メリット")
        elif 0 < fx_val <= 145.0 and any(k in name for k in ["小売", "運輸", "食品", "電力", "紙パ"]):
            score += 10; reasons.append("円高メリット")
        short_name = name.split("】")[-1]
        if short_name in whale_text:
            score += 12; reasons.append("大口海流プラス")
        if code_clean in hot_codes:
            score += 12; reasons.append("ランキング熱気圏内")
        score = int(round(max(min(score, 99), 1)))
        rank_label = "★★★ 最重要" if score >= 75 else ("★★☆ 注目" if score >= 62 else ("★☆☆ 中立" if score >= 45 else "⚠️ 警戒"))
        if w_chg >= 12.0 or d_chg >= 7.0:
            timing_label = "🚨 全力で利益確定を優先（新規買い厳禁）"
        elif w_chg >= 8.0 or d_chg >= 5.0:
            timing_label = "💰 保有株の利益確定を優先（新規買い×）"
        elif 4.0 <= w_chg < 8.0 and d_chg > 0:
            timing_label = "🚀 順張り買い（すでに上昇中・勢いに乗る）"
        elif 1.5 <= w_chg < 4.0 and d_chg >= -0.5:
            timing_label = "🟢 絶好の買い場（上がり始めの初動・一番お得）"
        elif w_chg >= 2.5 and d_chg <= 0.0:
            timing_label = "🔄 次の買い場待ち（上昇途中の小休止）"
        elif -1.0 <= w_chg < 1.5 and score >= 60:
            timing_label = "🌱 買うにはまだ早い（追い風あり・動き出し前）"
        else:
            timing_label = "❄️ 新規買いは見送り（下降トレンド中）"
        base_r = "・".join(reasons[:2]) if reasons else "特段の悪材料なし"
        if d_chg >= 5.0 and score < 45:
            memo = f"【🚨 反落警戒｜保有中なら朝一で利確検討】今日は {d_chg:+.2f}% と急騰して終わったけれど、その後の外部悪化（{"・".join(reasons)}）が直撃！明日の朝は利益確定売りが降ってくる警戒が高い場面。"
        elif timing_label == "🟢 絶好の買い場（上がり始めの初動・一番お得）":
            memo = f"【目安期間：2週間〜1ヶ月｜🎯 利確サイン：週間+8〜12%到達で半分〜7割利確／撤退：直近安値割れ】資金が入り始めた初動（週{w_chg:+.1f}%／昨日{d_chg:+.1f}%）。高値掴みになりにくく、伸びたときの値幅が大きい。（要因：{base_r}）"
        elif timing_label == "🚀 順張り買い（すでに上昇中・勢いに乗る）":
            memo = f"【目安期間：数日〜2週間｜🎯 利確サイン：週間+9〜12%到達（過熱点灯）で利益確定／撤退：前日終値割れ】すでに強い上昇トレンドが確立（週{w_chg:+.1f}%／昨日{d_chg:+.1f}%）。勢いに乗れる一方、すでに上昇途中のため短期決戦になりやすく、反落時の早めの利確・撤退判断が必要です。（要因：{base_r}）"
        elif timing_label == "🔄 次の買い場待ち（上昇途中の小休止）":
            memo = f"【目安期間：1〜3週間｜🎯 利確サイン：直近高値超え後の週間+8%到達／撤退：週間マイナス転落】上昇トレンドの中の小休止（週{w_chg:+.1f}%／昨日{d_chg:+.1f}%）。再び動き出すのを待つ場面。（要因：{base_r}）"
        elif w_chg >= 12.0 or d_chg >= 7.0:
            memo = f"【🚨 全力利確サイン点灯中｜新規買い厳禁】すでに週間 {w_chg:+.1f}%（昨日比 {d_chg:+.1f}%）と急騰済みで天井警戒圏。保有中なら利益確定を最優先、新規の飛びつきは高値掴みリスク大。"
        elif w_chg >= 8.0 or d_chg >= 5.0:
            memo = f"【💰 分割利確サイン点灯中（5〜7割確定目安）｜新規控えめ】週間 {w_chg:+.1f}%（昨日比 {d_chg:+.1f}%）とかなり過熱。保有中なら半分〜7割の利益確定を検討する場面。（要因：{base_r}）"
        elif -1.0 <= w_chg < 2.5 and score >= 60:
            memo = f"【目安期間：1ヶ月〜3ヶ月｜🎯 利確サイン：動意づいて+10%前後で分割利確／撤退：スコア60未満低下】株価はまだ横ばい圏（週{w_chg:+.1f}%）だが、{base_r}の追い風が揃い始めた先回り候補。"
        elif w_chg <= -3.0 and score < 45:
            memo = f"【🛑 新規見送り・下降トレンド】週間 {w_chg:+.1f}% と資金流出が続いており、さらに{base_r}の逆風。明確な底打ちサインが出るまで手出し無用。"
        else:
            memo = f"【様子見｜方向感待ち】週間 {w_chg:+.1f}% / 昨日比 {d_chg:+.1f}%。{base_r}。寄り付き後の値動きを見て方向感を確認したい場面。"
        rows.append({"重要度": rank_label, "タイミング": timing_label, "合致スコア": score, "対象銘柄・業種": f"{name} ({row["コード"]})", "検索名": short_name, "コード": row["コード"], "終値(円)": f"{float(row["現在値"]):,.0f}円", "昨日比(%)": d_chg, "先週比(%)": w_chg, "明日の作戦メモ": memo})
    return pd.DataFrame(rows).sort_values("合致スコア", ascending=False)

targets_df = day_df[day_df["カテゴリ"].isin(["業種ETF"]) | day_df["カテゴリ"].str.startswith("テーマ")].copy()
rank_df = calc_scores(targets_df)
top10 = rank_df.head(10).copy()
bot10 = rank_df.tail(10).sort_values("合致スコア", ascending=True).copy()
for idx_r, r_item in top10.iterrows():
    nw = fetch_stock_news(r_item["検索名"])
    if nw:
        top10.at[idx_r, "明日の作戦メモ"] += f"{lt}br{gt}{lt}span style='color:#0f766e;font-size:12px;'{gt}📰 最新ニュース材料：{nw}{lt}/span{gt}"
for idx_r, r_item in bot10.iterrows():
    nw = fetch_stock_news(r_item["検索名"])
    if nw:
        bot10.at[idx_r, "明日の作戦メモ"] += f"{lt}br{gt}{lt}span style='color:#991b1b;font-size:12px;'{gt}📰 最新ニュース材料：{nw}{lt}/span{gt}"


@st.cache_data(ttl=3600, show_spinner=False)
def calc_backtest_5pct(df_all):
    sub = df_all[df_all["カテゴリ"].isin(["業種ETF"]) + df_all["カテゴリ"].str.startswith("テーマ")].copy()
    dates = sorted(sub["日付"].unique())[-260:]
    if len(dates) < 10:
        return None
    sub = sub[sub["日付"].isin(set(dates))].sort_values(["コード", "日付"])
    sub["score"] = 50.0 + (sub["先週比(%)"] * 2.5).clip(-25, 25) + (sub["昨日比(%)"] * 2.0).clip(-15, 15)
    sub["future_max_5d"] = sub.groupby("コード")["現在値"].transform(lambda x: x.shift(-1).rolling(5, min_periods=1).max().shift(-4))
    sub["max_gain_5d"] = (sub["future_max_5d"] - sub["現在値"]) / sub["現在値"] * 100.0
    valid = sub.dropna(subset=["max_gain_5d"])
    top_picks = valid[valid["score"] >= 75]
    if top_picks.empty:
        return None
    surge_rate = (top_picks["max_gain_5d"] >= 5.0).mean() * 100.0
    plus_rate = (top_picks["max_gain_5d"] > 0.0).mean() * 100.0
    avg_max = top_picks["max_gain_5d"].mean()
    init_picks = valid[(valid["score"] >= 65) * valid["先週比(%)"].between(1.5, 3.99) * (valid["昨日比(%)"] >= -0.5)]
    ride_picks = top_picks[top_picks["先週比(%)"].between(4.0, 7.99) * (top_picks["昨日比(%)"] > 0)]
    init_sr = (init_picks["max_gain_5d"] >= 5.0).mean() * 100.0 if not init_picks.empty else 0.0
    ride_sr = (ride_picks["max_gain_5d"] >= 5.0).mean() * 100.0 if not ride_picks.empty else 0.0
    return {"total": len(top_picks), "surge_rate": surge_rate, "plus_rate": plus_rate, "avg_max": avg_max, "init_sr": init_sr, "init_n": len(init_picks), "ride_sr": ride_sr, "ride_n": len(ride_picks)}


def render_2row_table(df_sub, accent_bg):
    css='<style>.kw-acc summary{list-style:none;cursor:pointer;display:flex;align-items:center;padding:8px 10px;font-size:13px;border-bottom:1px solid #e2e8f0;transition:background .15s;}.kw-acc summary::-webkit-details-marker{display:none;}.kw-acc summary:hover{background:#f8fafc;}.kw-acc[open] summary{border-bottom:none;background:#f8fafc;}.kw-memo{padding:10px 14px;font-size:14px;color:#1e293b;line-height:1.65;font-weight:500;border-bottom:1px solid #cbd5e1;}</style>'
    hdr='<div style="display:flex;padding:6px 10px;font-size:12px;font-weight:bold;color:#334155;background:#f1f5f9;border-bottom:2px solid #cbd5e1;"><div style="width:11%;">重要度</div><div style="width:28%;">今の行動目安</div><div style="width:6%;text-align:right;">スコア</div><div style="width:25%;padding-left:10px;">対象銘柄・業種</div><div style="width:10%;text-align:right;">終値</div><div style="width:10%;text-align:right;">昨日比</div><div style="width:10%;text-align:right;">先週比</div></div>'
    h=[css+'<div style="overflow-x:auto;border:1px solid #e2e8f0;border-radius:8px;margin-bottom:14px;font-family:sans-serif;"><div style="min-width:680px;">'+hdr]
    for _,r in df_sub.iterrows():
        dc='#dc2626' if r['昨日比(%)']>0 else ('#2563eb' if r['昨日比(%)']<0 else '#475569')
        wc='#dc2626' if r['先週比(%)']>0 else ('#2563eb' if r['先週比(%)']<0 else '#475569')
        row_html='<div style="width:11%;font-weight:bold;">'+str(r['重要度'])+'</div><div style="width:28%;">'+str(r['タイミング'])+'</div><div style="width:6%;text-align:right;font-weight:bold;">'+str(r['合致スコア'])+'</div><div style="width:25%;padding-left:10px;font-weight:bold;">'+str(r['対象銘柄・業種'])+' <span style="font-size:10px;color:#94a3b8;">▼</span></div><div style="width:10%;text-align:right;">'+str(r['終値(円)'])+'</div><div style="width:10%;text-align:right;color:'+dc+';font-weight:bold;">'+f"{r['昨日比(%)']:+.2f}%"+'</div><div style="width:10%;text-align:right;color:'+wc+';font-weight:bold;">'+f"{r['先週比(%)']:+.2f}%"+'</div>'
        h.append('<details class="kw-acc"><summary>'+row_html+'</summary><div class="kw-memo" style="background:'+accent_bg+';">💬 '+str(r['明日の作戦メモ'])+'</div></details>')
    h.append('</div></div>')
    st.markdown(''.join(h),unsafe_allow_html=True)


def judge_10stage(w_chg,d_chg,score=60):
    if w_chg.__ge__(12.0) or d_chg.__ge__(7.0): return "🚨 全力利確・天井警戒"
    if w_chg.__ge__(9.0) or d_chg.__ge__(5.0): return "💰 大幅利確・7割確定ライン"
    if w_chg.__ge__(6.5) or d_chg.__ge__(3.5): return "💵 分割利確・半分確定ライン"
    if (4.0).__le__(w_chg).__and__(w_chg.__lt__(6.5)) and d_chg.__gt__(0): return "🚀 まだ伸びる・ホールド継続"
    if (1.5).__le__(w_chg).__and__(w_chg.__lt__(4.0)) and d_chg.__ge__(-0.5): return "🟢 絶好の買い場・上がり始め"
    if (-1.0).__le__(w_chg).__and__(w_chg.__lt__(1.5)) and score.__ge__(60): return "🌱 先回り買い場・発射直前"
    if w_chg.__ge__(2.5) and d_chg.__le__(-0.5): return "🔄 一服中・下げ止まり待ち"
    if w_chg.__lt__(0) and d_chg.__ge__(2.0): return "⚠️ 反発売り場・戻り売り警戒"
    if w_chg.__le__(-2.0) and score.__lt__(45): return "❄️ 売り優勢・手出し無用（下降中）"
    return "⚖️ 様子見・方向感待ち"
if True:
    up_sec_cnt=int((sectors["先週比(%)"].__gt__(0)).sum()) if not sectors.empty else 0
    if v_val.__ge__(3.0) or (nk_chg.__lt__(-1.5) and s_val.__lt__(-1.5)):
        mkt_badge,mkt_bg,mkt_col,mkt_msg="⚠️ 売り警戒・利益確定優先（守り重視）","#eff6ff","#2563eb","市場の不安度上昇や海外市場の悪化が見られ、新規買いは控えめに保有株の利益確定・防衛を優先したい地合い。"
    elif nk_chg.__ge__(2.0) or (up_sec_cnt.__ge__(14) and s_val.__ge__(1.5)):
        mkt_badge,mkt_bg,mkt_col,mkt_msg="💰 全面高・分割利確どき（上がりすぎ注意）","#fef2f2","#dc2626","幅広い業種に資金が流入する強い相場。すでに大きく利益が乗っている銘柄は半分〜7割ほど利益確定しつつ流れに乗る場面。"
    elif v_val.__lt__(1.5) and (s_val.__gt__(0) or up_sec_cnt.__ge__(9)):
        mkt_badge,mkt_bg,mkt_col,mkt_msg="🟢 買い場優勢・積極攻め時（追い風地合い）","#fef2f2","#dc2626","市場の不安度が落ち着き、資金流入業種が優勢。上がり始めの強い業種・個別株を狙いやすい買い場環境。"
    else:
        mkt_badge,mkt_bg,mkt_col,mkt_msg="🔄 一服中・選別買い（下げ止まり見極め）","#f8fafc","#111827","強弱が入り混じる模様眺めムード。無理な高値追いは避け、資金が集まる強い業種に絞って下げ止まりを待つ局面。"
    st.markdown(f"""<div style="border-left:5px solid {mkt_col};background:{mkt_bg};padding:12px 16px;margin-bottom:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;"><div><div style="font-size:12.5px;color:#64748b;font-weight:400;margin-bottom:2px;">明日の行動方針（観測指標に基づく参考目安）</div><div style="font-size:22px;font-weight:900;color:{mkt_col};line-height:1.3;">{mkt_badge}</div></div><div style="font-size:14.5px;color:#334155;font-weight:400;line-height:1.6;">{mkt_msg}</div></div>""",unsafe_allow_html=True)
    wind_dir="追い風" if s_val.__gt__(0) else "向かい風"
    top_t_name=themes.iloc[0]["名称"] if not themes.empty else "主要テーマ"
    top_t_w=float(themes.iloc[0]["先週比(%)"]) if not themes.empty else 0.0
    top_s_name=sectors.iloc[0]["名称"] if not sectors.empty else "主力業種"
    top_s_w=float(sectors.iloc[0]["先週比(%)"]) if not sectors.empty else 0.0
    lead_h=f"米半導体{s_val:+.2f}%、日本ハイテクに{wind_dir} ― 資金は『{top_s_name}』へ集中"
    lead_b=f"外部環境では米国半導体株指数が昨日比{s_val:+.2f}%、ドル円は{fx_val:.2f}円で推移。個別銘柄では『{top_t_name}』が先週比{top_t_w:+.2f}%と最も強い資金流入を集め、業種別では『{top_s_name}』（先週比{top_s_w:+.2f}%）が相場を牽引している。"
    st.markdown(f"""<div class=np-lead><div style="font-size:12.5px;color:#64748b;font-weight:400;margin-bottom:4px;">判断の理由・市場の風向き</div><div class=np-lead-h>{lead_h}</div><div class=np-lead-b>{lead_b}</div></div>""",unsafe_allow_html=True)
    np_sec("今日の厳選候補","高値づかみ回避リスト（追い風あり・まだ過熱していない銘柄）")
    st.markdown("<div style='font-size:13.5px;color:#334155;margin:-4px 0 10px 0;line-height:1.6;'>下の「注目候補 TOP10」から、<b>すでに急騰しすぎた天井警戒銘柄</b>や<b>下降中の銘柄</b>を自動で除外し、今からでも検討しやすい「絶好の買い場（初動）・順張り買い（上昇中）（スコア70点以上）」だけを残した厳選リストです。<b>【優先順位】迷ったら「🟢 絶好の買い場（初動）」を優先してください。</b>「🚀 順張り買い」はすでに上昇途中のため、<b>数日〜2週間の短期決戦（早めの利確・撤退判断が必要）</b>になりやすい特徴があります。※数年持つ長期投資用ではありません。（観測指標に基づく参考目安）</div>",unsafe_allow_html=True)
    pk=rank_df[(rank_df["合致スコア"]>=70)&(rank_df["タイミング"].str.contains("絶好の買い場|順張り買い",na=False))].copy()
    pk["_prio"]=pk["タイミング"].apply(lambda x:0 if "絶好の買い場" in str(x) else 1)
    pk=pk.sort_values(["_prio","合致スコア"],ascending=[True,False]).drop(columns=["_prio"])
    if len(pk)>0:
        st.success(f"現在、過熱感なく追い風が吹いている候補が {len(pk)} 銘柄あります（各行をタップすると理由が開きます）")
        render_2row_table(pk,"#f0fdf4")
    else:
        st.info("本日、過熱感なく追い風が吹いている候補（スコア70点以上・絶好の買い場/順張り買い）はありません。無理に動かず様子見が合理的です。")
    np_sec("結論①・注目候補","明日の注目候補 TOP10（タップで理由を展開）")
    render_2row_table(top10,"#fef2f2")
    np_sec("結論②・警戒候補","明日の警戒候補 WORST10（タップで理由を展開）")
    render_2row_table(bot10,"#eff6ff")
    np_sec("一面・総合速報","本日の重要マーケットニュース（各分野ヘッドライン）")
    if os.path.exists(NEWS_PATH):
        ndf=pd.read_csv(NEWS_PATH)
        day_news=ndf[ndf["日付"]==selected_date]
        if not day_news.empty:
            nc_list=st.columns(4)
            for idx,cat in enumerate(["🇺🇸 米国株・海外市況","🏦 日銀・金利","🎙️ 要人発言","🛡️ 防衛・国策"]):
                with nc_list[idx]:
                    st.markdown(f"**{cat}**")
                    for _,r in day_news[day_news["カテゴリ"]==cat].head(3).iterrows():
                        st.markdown(f"・[{r[chr(12479)+chr(12452)+chr(12488)+chr(12523)]}]({r[chr(12522)+chr(12531)+chr(12463)]})")
if True:
    np_sec("市況面・内外指数","日米主要株価指数・為替・外部環境一覧（最新観測値）")
    m_disp=day_df[day_df["カテゴリ"]=="天気(外部)"][["名称","現在値","昨日比(%)","先週比(%)"]].copy()
    if not m_disp.empty:
        st.dataframe(m_disp.style.map(lambda v:"color: #dc2626; font-weight: bold;" if isinstance(v,(int,float)) and v.__gt__(0) else ("color: #2563eb; font-weight: bold;" if isinstance(v,(int,float)) and v.__lt__(0) else ""),subset=["昨日比(%)","先週比(%)"]).format({"昨日比(%)":"{:+,.2f}%","先週比(%)":"{:+,.2f}%"}),width="stretch",hide_index=True)
    np_sec("市況面・図表","業種ETF ＆ 注目上位・下位銘柄の騰落比較グラフ")
    top_bot_themes=pd.concat([themes.head(15),themes.tail(15)]).drop_duplicates()
    chart_df=pd.concat([sectors,top_bot_themes]).sort_values("先週比(%)",ascending=False).set_index("名称")[["先週比(%)","昨日比(%)"]]
    st.bar_chart(chart_df,horizontal=True,stack=False,height=780)
    c_m1,c_m2=st.columns(2)
    with c_m1:
        np_sec("市況面・業種","TOPIX-17業種ETF 上下ランキング")
        sec_disp=sectors[["名称","現在値","昨日比(%)","先週比(%)"]].copy()
        sec_disp.insert(1,"売買・利確目安",sec_disp.apply(lambda r:judge_10stage(float(r["先週比(%)"]),float(r["昨日比(%)"]),65 if float(r["先週比(%)"]).__gt__(0) else 40),axis=1))
        st.dataframe(sec_disp,width="stretch",hide_index=True)
    with c_m2:
        np_sec("市況面・主力","日経225・注目個別銘柄（先週比順）")
        sub1=day_df[day_df["カテゴリ"].str.startswith("テーマ").__or__(day_df["カテゴリ"]=="日経主力")].sort_values("先週比(%)",ascending=False)
        st.dataframe(sub1[["名称","コード","現在値","昨日比(%)","先週比(%)"]],width="stretch",hide_index=True)
if True:
    st.caption("※本スコアおよびタイミング判定は観測指標から自動算出した参考目安であり、将来の値動きを保証したり売買を指示するものではありません。")
    np_sec("銘柄面・統計参考","観測指標に基づく行動別・期間別 参考目安（2022-2026 未知期間監査）")
    st.markdown("**【確率モデル監査サマリー】** 2006〜2026年・220銘柄（未知テスト 2022–2026年・250,420件）の終値ベース検証結果です。")
    c_p1,c_p2,c_p3=st.columns(3)
    c_p1.metric("約1ヶ月で +10%以上 急騰する確率（上位銘柄）","34.98%（約3回に1回）","普段は約5回に1回(21.6%) → 1.62倍にアップ")
    c_p2.metric("約3ヶ月で +30%以上 大化けする確率（上位銘柄）","21.80%（約4.5回に1回）","普段は約10回に1回(9.7%) → 2.25倍にアップ")
    c_p3.metric("約1ヶ月で -5%以上 下がる危険を当てる確率","50.52%（約2回に1回）","普段は約3回に1回(35.8%) → 1.41倍（危険回避の目安）")
    st.info("💡【この数字の読み方】上位グループでも残り約65%（3回に2回）は+10%までは届きません。「100%当たる予言」ではなく、普段より有利なサイコロを振り続けるための目安です。下の表は、外れて下がった銘柄も全部まとめて平均した1ヶ月後の成績です。")
    act_df=pd.DataFrame([{"シグナル帯":"最上位帯 (Decile 10)","すぐ参入 事前期待":"+1.73%","すぐ参入 未知実績":"+3.11%","値下がり待ち到達目安(-3%/5日)":"40.6%","値下がり待ち 事前期待":"+0.87%","値下がり待ち 未知実績":"+1.31%","見送り・現金待機":"0.00%"},{"シグナル帯":"上位帯 (Decile 8)","すぐ参入 事前期待":"+0.65%","すぐ参入 未知実績":"+1.82%","値下がり待ち到達目安(-3%/5日)":"30.9%","値下がり待ち 事前期待":"+0.23%","値下がり待ち 未知実績":"+0.64%","見送り・現金待機":"0.00%"},{"シグナル帯":"中位帯 (Decile 5)","すぐ参入 事前期待":"+0.74%","すぐ参入 未知実績":"+1.43%","値下がり待ち到達目安(-3%/5日)":"-","値下がり待ち 事前期待":"+0.23%","値下がり待ち 未知実績":"+0.41%","見送り・現金待機":"0.00%"},{"シグナル帯":"下位帯 (Decile 1)","すぐ参入 事前期待":"+0.32%","すぐ参入 未知実績":"+0.87%","値下がり待ち到達目安(-3%/5日)":"-","値下がり待ち 事前期待":"+0.21%","値下がり待ち 未知実績":"+0.33%","見送り・現金待機":"0.00%"}])
    st.dataframe(act_df.style.map(lambda v:"color: #dc2626; font-weight: bold;" if isinstance(v,str) and v.startswith("+") else ""),width="stretch",hide_index=True)
    st.caption("※前提・制約：H=20営業日（CSV営業日基準）、往復取引コスト0.20%控除後、リスク調整後効用（LamES=0.5）基準。値下がり待ち到達目安は指値約定率ではなく日次終値ベースの一時到達率の代理指標です。監視220銘柄の生存者ユニバースによる観測指標に基づく参考目安であり、投資助言ではありません。")
    import prod_monitor_view; prod_monitor_view.render_prod_monitor(BASE_DIR, np_sec)
    np_sec("銘柄面・需給熱気","突風・値上がり率・アクセス熱気ランキング")
    if os.path.exists(RANK_PATH):
        rdf=pd.read_csv(RANK_PATH)
        day_r=rdf[rdf["日付"]==selected_date]
        if not day_r.empty:
            rcols=st.columns(3)
            for idx,cat in enumerate(["🚀 値上がり率TOP10","⚡ 突風(ストップ高/気配)","🔥 注目・アクセス熱気TOP10"]):
                with rcols[idx]:
                    st.markdown(f"**{cat}**")
                    sub_r=day_r[day_r["カテゴリ"]==cat][["順位","概要"]]
                    if not sub_r.empty:
                        st.dataframe(sub_r,width="stretch",hide_index=True)
                    else:
                        st.caption("該当データなし（市場時間外など）")
    np_sec("銘柄面・大口海流","大口機関投資家・有名投資家の海流（1ヶ月トレンド）")
    st.dataframe(whale_sensor.get_whale_status(),width="stretch",hide_index=True)
    st.markdown("🔗 **一次情報・公式データベース直通リンク**: [EDINET (金融庁・大量保有報告書)](https://edinet-fsa.go.jp) ・ [GPIF 最新の運用状況](https://gpif.go.jp) ・ [SEC 13F (米国機関投資家)](https://sec.gov)")
if True:
    np_sec("分析面・実力検証","「★★★ 最重要（75点以上）」判定銘柄の1週間以内 +5%急騰検証（直近1年）")
    bt_res=calc_backtest_5pct(df)
    if bt_res:
        cb1,cb2,cb3=st.columns(3)
        cb1.metric("🔥 +5%以上 急騰達成率",f"{bt_res[chr(115)+chr(117)+chr(114)+chr(103)+chr(101)+chr(95)+chr(114)+chr(97)+chr(116)+chr(101)]:.1f}%",f"対象 {bt_res[chr(116)+chr(111)+chr(116)+chr(97)+chr(108)]}件")
        cb2.metric("📈 1週間以内の最高上昇平均",f"{bt_res[chr(97)+chr(118)+chr(103)+chr(95)+chr(109)+chr(97)+chr(120)]:+.2f}%")
        cb3.metric("🔴 一度でもプラス圏になった確率",f"{bt_res[chr(112)+chr(108)+chr(117)+chr(115)+chr(95)+chr(114)+chr(97)+chr(116)+chr(101)]:.1f}%")
        st.write(f"・**🟢 絶好の買い場（上がり始めの初動・一番お得）** の+5%急騰率：**{bt_res[chr(105)+chr(110)+chr(105)+chr(116)+chr(95)+chr(115)+chr(114)]:.1f}%**（対象 {bt_res[chr(105)+chr(110)+chr(105)+chr(116)+chr(95)+chr(110)]}件）　／　**🚀 順張り買い（すでに上昇中・勢いに乗る）** の+5%急騰率：**{bt_res[chr(114)+chr(105)+chr(100)+chr(101)+chr(95)+chr(115)+chr(114)]:.1f}%**（対象 {bt_res[chr(114)+chr(105)+chr(100)+chr(101)+chr(95)+chr(110)]}件）")
    np_sec("分析面・答え合わせ","過去TOP10銘柄の短期〜長期 成績検証（翌日・1ヶ月・3ヶ月・半年・9ヶ月・1年）")
    all_dates_sorted=sorted(df["日付"].unique())
    if selected_date in all_dates_sorted:
        cur_idx=all_dates_sorted.index(selected_date)
        today_close_map=dict(zip(day_df["コード"],day_df["現在値"].astype(float)))
        today_chg_map=dict(zip(day_df["コード"],day_df["昨日比(%)"].astype(float)))
        horizons=[("📅 翌日(前回)",1,True),("🗓️ 1ヶ月前",20,False),("🗓️ 3ヶ月前",60,False),("🗓️ 半年(6ヶ月前)",125,False),("🗓️ 9ヶ月前",185,False),("🗓️ 1年前",250,False)]
        avail_h=[(lbl,off,is_1d) for lbl,off,is_1d in horizons if cur_idx.__ge__(off)]
        if avail_h:
            sel_h=st.radio("検証期間を選択",[x[0] for x in avail_h],horizontal=True)
            lbl,off,is_1d=[x for x in avail_h if x[0]==sel_h][0]
            past_d=all_dates_sorted[cur_idx-off]
            past_df=df[df["日付"]==past_d]
            past_t=past_df[past_df["カテゴリ"].isin(["業種ETF"]).__or__(past_df["カテゴリ"].str.startswith("テーマ"))].copy()
            if not past_t.empty:
                past_top=calc_scores(past_t).head(10)
                res_rows=[]
                for _,pr in past_top.iterrows():
                    c=pr["コード"]
                    p_close=float(pr["終値(円)"].replace("円","").replace(",",""))
                    if is_1d and c in today_chg_map:
                        ret_pct=float(today_chg_map[c])
                        c_now=today_close_map.get(c,p_close)
                        res_rows.append({"当時のTOP10銘柄":pr["対象銘柄・業種"],"当時終値":f"{p_close:,.0f}円","本日終値":f"{c_now:,.0f}円","騰落率(%)":ret_pct})
                    elif (not is_1d) and c in today_close_map and p_close.__gt__(0):
                        c_now=today_close_map[c]
                        ret_pct=(c_now-p_close)/p_close*100.0
                        res_rows.append({"当時のTOP10銘柄":pr["対象銘柄・業種"],"当時終値":f"{p_close:,.0f}円","本日終値":f"{c_now:,.0f}円","騰落率(%)":ret_pct})
                if res_rows:
                    df_r=pd.DataFrame(res_rows)
                    avg_r=df_r["騰落率(%)"].mean()
                    win_r=int(df_r["騰落率(%)"].gt(0).sum())
                    best_r=df_r.loc[df_r["騰落率(%)"].idxmax()]
                    st.write(f"📌 基準日：**{past_d}** → 発行日：**{selected_date}** ｜ 平均騰落率：**{avg_r:+.2f}%** ｜ 勝率：**{win_r}/{len(df_r)}勝** ｜ 最高：**{best_r[chr(24403)+chr(26178)+chr(12398)+chr(84)+chr(79)+chr(80)+chr(49)+chr(48)+chr(37528)+chr(26564)]}（{best_r[chr(39472)+chr(33853)+chr(29575)+chr(40)+chr(37)+chr(41)]:+.2f}%）**")
                    st.dataframe(df_r.style.map(lambda v:"color: #dc2626; font-weight: bold;" if v.__gt__(0) else ("color: #2563eb; font-weight: bold;" if v.__lt__(0) else ""),subset=["騰落率(%)"]).format({"騰落率(%)":"{:+,.2f}%"}),width="stretch",hide_index=True)
    np_sec("分析面・類似相場","過去の類似気象パターン検索 ＆ 翌日急騰銘柄（過去20年・5,211日分対応）")
    if selected_date in piv.index and len(piv).__gt__(2):
        all_dates_list=list(piv.index)
        mat=piv.values
        t_idx=all_dates_list.index(selected_date)
        t_vec=mat[t_idx]
        t_norm=np.linalg.norm(t_vec)
        if t_norm.__gt__(0):
            norms=np.linalg.norm(mat,axis=1)*t_norm
            sims=np.where(norms.__gt__(0),(mat@t_vec)/norms,0.0)
            sims[t_idx]=-1.0
            top_indices=np.argsort(sims)[::-1][:10]
            sim_rows=[]
            for idx in top_indices:
                d_str=all_dates_list[idx]
                sim_val=float(sims[idx])
                next_top="（翌日データなし）"
                if (idx+1).__lt__(len(all_dates_list)):
                    next_d=all_dates_list[idx+1]
                    next_s=piv.iloc[idx+1].sort_values(ascending=False)
                    top3=[f"{k}({v:+.1f}%)" for k,v in next_s.head(3).items() if v!=0]
                    if top3:
                        next_top=f"{next_d}: "+" / ".join(top3)
                sim_rows.append({"類似していた過去日":d_str,"気象類似度(%)":round(sim_val*100,1),"その翌日に最も上昇した上位3銘柄":next_top})
            st.dataframe(pd.DataFrame(sim_rows),width="stretch",hide_index=True)
    np_sec("分析面・急騰履歴","過去のストップ高水準（1日 +14.5%以上）回数＆発生日履歴")
    if not summary_lu.empty:
        c1,c2=st.columns([1.2,1])
        with c1:
            st.markdown("**🏆 ストップ高水準（+14.5%以上）回数ランキング**")
            st.dataframe(summary_lu,width="stretch",hide_index=True)
        with c2:
            st.markdown("**📅 銘柄別の発生日カレンダー検索**")
            tgt=st.selectbox("履歴を見たい銘柄を選択",summary_lu["名称"].tolist())
            h=limit_up_df[limit_up_df["名称"]==tgt][["日付","現在値","昨日比(%)"]].sort_values("日付",ascending=False)
            h["昨日比(%)"]=h["昨日比(%)"].map(lambda x:f"+{x:.2f}%")
            st.dataframe(h,width="stretch",hide_index=True)
if True:
    np_sec("特集面・新規上場","2026年 直近IPO銘柄の現在値・動向 ＆ 新規上場速報")
    if os.path.exists(IPO_PATH):
        idf=pd.read_csv(IPO_PATH)
        ci1,ci2=st.columns(2)
        with ci1:
            st.markdown("**📈 2026年 直近IPO銘柄の現在値・動向**")
            sub_i1=idf[idf["区分"]=="直近IPO銘柄(2026)"][["コード・日付","銘柄・タイトル","詳細"]]
            sub_i1.columns=["コード","銘柄名","市場・株価"]
            st.dataframe(sub_i1,width="stretch",hide_index=True)
        with ci2:
            st.markdown("**📰 IPOスケジュール・公開価格決定ニュース**")
            sub_i2=idf[idf["区分"]=="IPO予定・速報"]
            if not sub_i2.empty:
                for _,ir in sub_i2.iterrows():
                    st.markdown(f"- [{ir[chr(37528)+chr(26564)+chr(12539)+chr(12479)+chr(12452)+chr(12488)+chr(12523)]}]({ir[chr(35443)+chr(32048)]})")
            else:
                st.caption("直近の新規公開ニュースを取得待ちです。")
    else:
        st.info("左サイドバーの「最新紙面を更新」ボタンを押すと最新のIPO情報が取得されます。")
