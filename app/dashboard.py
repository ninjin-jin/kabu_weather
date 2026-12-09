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


h1, h2 = st.columns([3, 1])
with h1:
    st.title("🧭 日本株・総合気象サマリー")
with h2:
    st.write("")
    if st.button("🔄 最新データを観測", type="primary", width="stretch"):
        pbar = st.progress(0, text="🚀 0% - 観測準備中...")
        try:
            weather_main.update_prices_only(progress_cb=lambda p, t: pbar.progress(p, text=t))
            pbar.progress(50, text="📰 50% - 日銀・要人・防衛ニュースを取得中...")
            news_sensor.fetch_news()
            pbar.progress(75, text="⚡ 75% - 値上がり・ストップ高・SNS熱気を取得中...")
            ranking_sensor.fetch_rankings()
            pbar.progress(90, text="🆕 90% - 2026年IPO・新規上場情報を取得中...")
            ipo_sensor.fetch_ipo()
            st.cache_data.clear()
            pbar.progress(100, text="🎉 100% - 全センサーのデータ更新が完了しました！")
        except Exception as e:
            st.error(f"⚠️ 更新中にエラーが発生しました: {e}")
        st.rerun()

if not os.path.exists(CSV_PATH):
    st.warning("右上の「最新データを観測」ボタンを押してください。")
    st.stop()

df, piv, limit_up_df, summary_lu = load_weather_data(CSV_PATH, os.path.getmtime(CSV_PATH))
dates = sorted(df["日付"].unique(), reverse=True)
selected_date = st.sidebar.selectbox("📅 観測日を選択", dates)
day_df = df[df["日付"] == selected_date]
st.sidebar.info(f"📚 蓄積された気象ログ日数: **{len(dates):,}日分**\n\n📊 監視対象: **{len(day_df)}銘柄**")

m = day_df[day_df["カテゴリ"] == "天気(外部)"].set_index("名称")
themes = day_df[day_df["カテゴリ"].str.startswith("テーマ")].sort_values("先週比(%)", ascending=False)
sectors = day_df[day_df["カテゴリ"] == "業種ETF"].sort_values("先週比(%)", ascending=False)

c1, c2, c3, c4 = st.columns(4)
with c1:
    if "恐怖指数連動(VIXY)" in m.index:
        v = float(m.loc["恐怖指数連動(VIXY)", "昨日比(%)"])
        st.metric(
            "🌤️ 全体地合い (VIXY)",
            "⚠️ 警戒風" if v >= 3.0 else "☀️ 穏やか",
            f"昨日比 {v:+.2f}%",
            delta_color="inverse",
        )
with c2:
    if "米国半導体(SOXX)" in m.index:
        s = float(m.loc["米国半導体(SOXX)", "昨日比(%)"])
        fx = m.loc["ドル円(USD/JPY)", "現在値"] if "ドル円(USD/JPY)" in m.index else 0
        st.metric("🚀 外部の風 (米半導体)", f"SOXX {s:+.2f}%", f"ドル円 {fx}円")
with c3:
    if not themes.empty:
        top_t = themes.iloc[0]
        st.metric(
            "🔥 最強銘柄 (先週比)",
            top_t["名称"],
            f"{top_t['先週比(%)']:+.2f}% (昨日 {top_t['昨日比(%)']:+.2f}%)",
        )
with c4:
    if not sectors.empty:
        top_s, bot_s = sectors.iloc[0], sectors.iloc[-1]
        st.metric(
            "📊 業種トップ / ワースト",
            f"{top_s['名称'].replace('【業種】', '')} {top_s['先週比(%)']:+.1f}%",
            f"最弱: {bot_s['名称'].replace('【業種】', '')} {bot_s['先週比(%)']:+.1f}%",
            delta_color="off",
        )

summary = []
s_val = float(m.loc["米国半導体(SOXX)", "昨日比(%)"]) if "米国半導体(SOXX)" in m.index else 0.0
v_val = float(m.loc["恐怖指数連動(VIXY)", "昨日比(%)"]) if "恐怖指数連動(VIXY)" in m.index else 0.0
fx_val = float(m.loc["ドル円(USD/JPY)", "現在値"]) if "ドル円(USD/JPY)" in m.index else 0.0

if "米国半導体(SOXX)" in m.index:
    wind_dir = "追い風" if s_val > 0 else "向かい風"
    summary.append(f"・米半導体(SOXX)が **{s_val:+.2f}%** と動いており、日本のハイテク株には**{wind_dir}**です。")
if not themes.empty:
    top_t = themes.iloc[0]
    summary.append(f"・個別銘柄では **{top_t['名称']}** が先週比 **{top_t['先週比(%)']:+.2f}%** で最も資金を集めています。")
if not sectors.empty:
    top_s = sectors.iloc[0]
    summary.append(f"・業種ローテーションでは **{top_s['名称']}**（先週比 **{top_s['先週比(%)']:+.2f}%**）が相対的に優位です。")
st.info("\n".join(summary))

with st.expander("🧭 明日の気象合致度ランキング（重要度・タイミング判定 TOP10 / WORST10）", expanded=True):
    whale_plus = []
    try:
        wdf = whale_sensor.get_whale_status()
        for _, wr in wdf[wdf["代表銘柄1ヶ月騰落(%)"] >= 2.0].iterrows():
            whale_plus.append(str(wr["投資家・機関"]) + " " + str(wr["注目・主力銘柄"]))
    except Exception:
        pass
    whale_text = " ".join(whale_plus)

    hot_codes = set()
    if os.path.exists(RANK_PATH):
        try:
            rdf_now = pd.read_csv(RANK_PATH)
            for txt in rdf_now[rdf_now["日付"] == selected_date]["概要"].astype(str):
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
                timing_label = "🚨 もう遅い・天井警戒"
            elif w_chg >= 8.0 or d_chg >= 5.0:
                timing_label = "🔥 かなり過熱・利確注意"
            elif 4.0 <= w_chg < 8.0 and d_chg > 0:
                timing_label = "🚀 まだ間に合う・波乗り中"
            elif 1.5 <= w_chg < 4.0 and d_chg >= -0.5:
                timing_label = "🟢 ちょうどいい・上昇初期"
            elif w_chg >= 2.5 and d_chg <= -0.5:
                timing_label = "🔄 一服中・再出発待ち"
            elif -1.0 <= w_chg < 1.5 and score >= 60:
                timing_label = "🌱 まだ早い・発射待ち"
            else:
                timing_label = "❄️ まだ触らない・下降中"
            base_r = "・".join(reasons[:2]) if reasons else "特段の悪材料なし"
            if d_chg >= 5.0 and score < 45:
                memo = f"今日は {d_chg:+.2f}% と急騰して終わったけれど、その後の外部悪化（{"・".join(reasons)}）が直撃！明日の朝は一転して利益確定売りが降ってくる反落警戒が高い場面。"
            elif timing_label == "🟢 ちょうどいい・上昇初期":
                memo = f"【上昇初期】資金が入り始めた初動（週{w_chg:+.1f}%／昨日{d_chg:+.1f}%）。高値掴みになりにくく、伸びたときの値幅が大きい。外れても傷が浅いのが魅力。（要因：{base_r}）"
            elif timing_label == "🚀 まだ間に合う・波乗り中":
                memo = f"【波乗り中】すでに強い上昇トレンドが確立（週{w_chg:+.1f}%／昨日{d_chg:+.1f}%）。流れに素直に乗れるためそのまま伸びる確率が高い王道パターン。（要因：{base_r}）"
            elif w_chg >= 12.0 or d_chg >= 7.0:
                memo = f"すでに週間 {w_chg:+.1f}%（昨日比 {d_chg:+.1f}%）と急騰済みでかなり過熱。今から新規で飛びつくには高値掴みリスクが高い状態。"
            elif -1.0 <= w_chg < 2.5 and score >= 60:
                memo = f"株価はまだ横ばい圏（週{w_chg:+.1f}%）だが、{base_r}の追い風が揃い始めた入り口。発射前の先回り候補。"
            elif w_chg <= -3.0 and score < 45:
                memo = f"週間 {w_chg:+.1f}% と資金流出が続いており、さらに{base_r}の逆風。明確な底打ちサインが出るまで手出し無用。"
            else:
                memo = f"週間 {w_chg:+.1f}% / 昨日比 {d_chg:+.1f}%。{base_r}。寄り付き後の値動きを見て方向感を確認したい場面。"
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

    all_dates_sorted = sorted(df["日付"].unique())
    if selected_date in all_dates_sorted:
        cur_idx = all_dates_sorted.index(selected_date)
        today_close_map = dict(zip(day_df["コード"], day_df["現在値"].astype(float)))
        today_chg_map = dict(zip(day_df["コード"], day_df["昨日比(%)"].astype(float)))
        horizons = [("📅 翌日(前回)", 1, True), ("🗓️ 1ヶ月前", 20, False), ("🗓️ 3ヶ月前", 60, False), ("🗓️ 半年(6ヶ月前)", 125, False), ("🗓️ 9ヶ月前", 185, False), ("🗓️ 1年前", 250, False)]
        avail_h = [(lbl, off, is_1d) for lbl, off, is_1d in horizons if cur_idx >= off]
        if avail_h:
            prev_d1 = all_dates_sorted[cur_idx - 1]
            p1_df = df[df["日付"] == prev_d1]
            p1_t = p1_df[p1_df["カテゴリ"].isin(["業種ETF"]) + p1_df["カテゴリ"].str.startswith("テーマ")].copy()
            hdr_txt = f"🎯 【短期〜長期 答え合わせ】過去TOP10銘柄を今日（{selected_date}）まで持っていたら？（翌日・1ヶ月・3ヶ月・半年・9ヶ月・1年）"
            if not p1_t.empty:
                p1_top = calc_scores(p1_t).head(10)
                h1 = [float(today_chg_map[c]) for c in p1_top["コード"] if c in today_chg_map]
                if h1:
                    hdr_txt = f"🎯 【短期〜長期 答え合わせ】前回TOP10は今日 {sum(h1)/len(h1):+.2f}%（勝率 {sum(1 for x in h1 if x>0)}/{len(h1)}勝）｜1ヶ月〜1年後の成績も確認"
            with st.expander(hdr_txt, expanded=False):
                htabs = st.tabs([x[0] for x in avail_h])
                for htab, (lbl, off, is_1d) in zip(htabs, avail_h):
                    with htab:
                        past_d = all_dates_sorted[cur_idx - off]
                        past_df = df[df["日付"] == past_d]
                        past_t = past_df[past_df["カテゴリ"].isin(["業種ETF"]) + past_df["カテゴリ"].str.startswith("テーマ")].copy()
                        if not past_t.empty:
                            past_top = calc_scores(past_t).head(10)
                            res_rows = []
                            for _, pr in past_top.iterrows():
                                c = pr["コード"]
                                p_close = float(pr["終値(円)"].replace("円", "").replace(",", ""))
                                if is_1d and c in today_chg_map:
                                    ret_pct = float(today_chg_map[c])
                                    c_now = today_close_map.get(c, p_close)
                                    res_rows.append({"当時のTOP10銘柄": pr["対象銘柄・業種"], "当時終値": f"{p_close:,.0f}円", "本日終値": f"{c_now:,.0f}円", "騰落率(%)": ret_pct})
                                elif (not is_1d) and c in today_close_map and p_close > 0:
                                    c_now = today_close_map[c]
                                    ret_pct = (c_now - p_close) / p_close * 100.0
                                    res_rows.append({"当時のTOP10銘柄": pr["対象銘柄・業種"], "当時終値": f"{p_close:,.0f}円", "本日終値": f"{c_now:,.0f}円", "騰落率(%)": ret_pct})
                            if res_rows:
                                df_r = pd.DataFrame(res_rows)
                                avg_r = df_r["騰落率(%)"].mean()
                                win_r = int((df_r["騰落率(%)"] > 0).sum())
                                best_r = df_r.loc[df_r["騰落率(%)"].idxmax()]
                                st.write(f"📌 基準日：**{past_d}** → 本日：**{selected_date}** ｜ 平均騰落率：**{avg_r:+.2f}%** ｜ 勝率：**{win_r}/{len(df_r)}勝** ｜ 最高：**{best_r['当時のTOP10銘柄']}（{best_r['騰落率(%)']:+.2f}%）**")
                                st.dataframe(df_r.style.map(lambda v: "color: #dc2626; font-weight: bold;" if v > 0 else ("color: #2563eb; font-weight: bold;" if v < 0 else ""), subset=["騰落率(%)"]).format({"騰落率(%)": "{:+.2f}%"}), width="stretch", hide_index=True)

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

    bt_res = calc_backtest_5pct(df)
    if bt_res:
        with st.expander(f"📊 【実力検証】「★★★ 最重要」判定銘柄が1週間以内に +5%以上急騰した勝率 → {bt_res['surge_rate']:.1f}%（直近1年・全{bt_res['total']}件）", expanded=False):
            c_b1, c_b2, c_b3 = st.columns(3)
            c_b1.metric("🔥 +5%以上 急騰達成率", f"{bt_res['surge_rate']:.1f}%")
            c_b2.metric("📈 1週間以内の最高上昇平均", f"{bt_res['avg_max']:+.2f}%")
            c_b3.metric("🟢 一度でもプラス圏になった確率", f"{bt_res['plus_rate']:.1f}%")
            st.write(f"・**🟢 ちょうどいい・上昇初期** の+5%急騰率：**{bt_res['init_sr']:.1f}%**（対象 {bt_res['init_n']}件）")
            st.write(f"・**🚀 まだ間に合う・波乗り中** の+5%急騰率：**{bt_res['ride_sr']:.1f}%**（対象 {bt_res['ride_n']}件）")

    def render_2row_table(df_sub, accent_bg):
        css='<style>.kw-acc summary{list-style:none;cursor:pointer;display:flex;align-items:center;padding:8px 10px;font-size:13px;border-bottom:1px solid #e2e8f0;transition:background .15s;}.kw-acc summary::-webkit-details-marker{display:none;}.kw-acc summary:hover{background:#f8fafc;}.kw-acc[open] summary{border-bottom:none;background:#f8fafc;}.kw-memo{padding:10px 14px;font-size:14px;color:#1e293b;line-height:1.65;font-weight:500;border-bottom:1px solid #cbd5e1;}</style>'
        hdr='<div style="display:flex;padding:6px 10px;font-size:12px;font-weight:bold;color:#334155;background:#f1f5f9;border-bottom:2px solid #cbd5e1;"><div style="width:13%;">重要度</div><div style="width:24%;">タイミング</div><div style="width:8%;text-align:right;">スコア</div><div style="width:25%;padding-left:10px;">対象銘柄・業種</div><div style="width:10%;text-align:right;">終値</div><div style="width:10%;text-align:right;">昨日比</div><div style="width:10%;text-align:right;">先週比</div></div>'
        h=[css+'<div style="overflow-x:auto;border:1px solid #e2e8f0;border-radius:8px;margin-bottom:14px;font-family:sans-serif;"><div style="min-width:680px;">'+hdr]
        for _,r in df_sub.iterrows():
            dc='#dc2626' if r['昨日比(%)']>0 else ('#2563eb' if r['昨日比(%)']<0 else '#475569')
            wc='#dc2626' if r['先週比(%)']>0 else ('#2563eb' if r['先週比(%)']<0 else '#475569')
            row_html='<div style="width:13%;font-weight:bold;">'+str(r['重要度'])+'</div><div style="width:24%;">'+str(r['タイミング'])+'</div><div style="width:8%;text-align:right;font-weight:bold;">'+str(r['合致スコア'])+'</div><div style="width:25%;padding-left:10px;font-weight:bold;">'+str(r['対象銘柄・業種'])+' <span style="font-size:10px;color:#94a3b8;">▼</span></div><div style="width:10%;text-align:right;">'+str(r['終値(円)'])+'</div><div style="width:10%;text-align:right;color:'+dc+';font-weight:bold;">'+f"{r['昨日比(%)']:+.2f}%"+'</div><div style="width:10%;text-align:right;color:'+wc+';font-weight:bold;">'+f"{r['先週比(%)']:+.2f}%"+'</div>'
            h.append('<details class="kw-acc"><summary>'+row_html+'</summary><div class="kw-memo" style="background:'+accent_bg+';">💬 '+str(r['明日の作戦メモ'])+'</div></details>')
        h.append('</div></div>')
        st.markdown(''.join(h),unsafe_allow_html=True)

    st.success('🟢 **追い風・重要度トップ10（気になる銘柄をタップすると作戦メモが開きます）**')
    render_2row_table(top10,'#dcfce7')

    st.error('🔴 **向かい風・警戒ワースト10（気になる銘柄をタップすると警戒メモが開きます）**')
    render_2row_table(bot10,'#fee2e2')

    st.caption("※本スコアおよびタイミング判定は観測指標から自動算出した参考目安であり、将来の値動きを保証したり売買を指示するものではありません。")
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📊 テーマ・業種・主力",
    "⚡ 突風・ランキング・SNS熱気",
    "🆕 IPO・直近上場",
    "📈 視覚比較グラフ",
    "📰 最新ニュース",
    "🌊 海流・大口プロ動向",
    "🕰️ 類似相場アナライザー",
])

with tab1:
    l, r = st.columns(2)
    with l:
        st.markdown("#### 🔥 日経225・注目個別銘柄（先週比順）")
        sub1 = day_df[
            day_df["カテゴリ"].str.startswith("テーマ") | (day_df["カテゴリ"] == "日経主力")
        ].sort_values("先週比(%)", ascending=False)
        st.dataframe(sub1[["名称", "コード", "現在値", "昨日比(%)", "先週比(%)"]], width="stretch", hide_index=True)
    with r:
        st.markdown("#### 📊 TOPIX-17業種ETF 上下ランキング")
        st.dataframe(sectors[["名称", "現在値", "昨日比(%)", "先週比(%)"]], width="stretch", hide_index=True)

with tab2:
    if os.path.exists(RANK_PATH):
        rdf = pd.read_csv(RANK_PATH)
        day_r = rdf[rdf["日付"] == selected_date]
        if not day_r.empty:
            rcols = st.columns(3)
            for idx, cat in enumerate(["🚀 値上がり率TOP10", "⚡ 突風(ストップ高/気配)", "🔥 注目・アクセス熱気TOP10"]):
                with rcols[idx]:
                    st.markdown(f"**{cat}**")
                    sub_r = day_r[day_r["カテゴリ"] == cat][["順位", "概要"]]
                    if not sub_r.empty:
                        st.dataframe(sub_r, width="stretch", hide_index=True)
                    else:
                        st.caption("現在該当データなし（市場時間外など）")

with tab3:
    st.markdown("#### 🆕 直近IPO銘柄（2026年上場）＆ 新規上場速報")
    if os.path.exists(IPO_PATH):
        idf = pd.read_csv(IPO_PATH)
        c_ipo1, c_ipo2 = st.columns(2)
        with c_ipo1:
            st.markdown("**📈 2026年 直近IPO銘柄の現在値・動向**")
            sub_i1 = idf[idf["区分"] == "直近IPO銘柄(2026)"][["コード・日付", "銘柄・タイトル", "詳細"]]
            sub_i1.columns = ["コード", "銘柄名", "市場・株価"]
            st.dataframe(sub_i1, width="stretch", hide_index=True)
        with c_ipo2:
            st.markdown("**📰 IPOスケジュール・公開価格決定ニュース**")
            sub_i2 = idf[idf["区分"] == "IPO予定・速報"]
            if not sub_i2.empty:
                for _, ir in sub_i2.iterrows():
                    st.markdown(f"- [{ir['銘柄・タイトル']}]({ir['詳細']})")
            else:
                st.caption("直近の新規公開ニュースを取得待ちです。")
    else:
        st.info("右上の「最新データを観測」ボタンを押すと最新のIPO情報が取得されます。")

with tab4:
    st.markdown("#### 📈 業種ETF ＆ 注目上位・下位銘柄の騰落比較")
    top_bot_themes = pd.concat([themes.head(15), themes.tail(15)]).drop_duplicates()
    chart_df = (
        pd.concat([sectors, top_bot_themes])
        .sort_values("先週比(%)", ascending=False)
        .set_index("名称")[["先週比(%)", "昨日比(%)"]]
    )
    st.bar_chart(chart_df, horizontal=True, stack=False, height=850)

with tab5:
    if os.path.exists(NEWS_PATH):
        ndf = pd.read_csv(NEWS_PATH)
        day_news = ndf[ndf["日付"] == selected_date]
        if not day_news.empty:
            ncols = st.columns(3)
            for idx, cat in enumerate(["🏦 日銀・金利", "🎙️ 要人発言", "🛡️ 防衛・国策"]):
                with ncols[idx]:
                    st.markdown(f"**{cat}**")
                    for _, r in day_news[day_news["カテゴリ"] == cat].iterrows():
                        st.markdown(f"- [{r['タイトル']}]({r['リンク']})")

with tab6:
    st.markdown("#### 🐋 大口機関投資家・有名投資家の海流（1ヶ月トレンド）")
    st.dataframe(whale_sensor.get_whale_status(), width="stretch", hide_index=True)
    st.markdown(
        "🔗 **一次情報・公式データベース直通リンク**: "
        "[EDINET (金融庁・大量保有報告書)](https://edinet-fsa.go.jp) ・ "
        "[GPIF 最新の運用状況](https://gpif.go.jp) ・ "
        "[SEC 13F (米国機関投資家)](https://sec.gov)"
    )

with tab7:
    st.markdown("#### 🕰️ 過去の類似気象パターン検索 ＆ 翌日値動きの類推（過去20年・5,211日分対応）")
    st.caption(
        "全5,211日分の気象データから、選択日と騰落パターンが最も似ていた過去の日トップ10を瞬時に検索し、その翌日に急騰した銘柄を表示します。"
    )
    if selected_date in piv.index and len(piv) > 2:
        all_dates_list = list(piv.index)
        mat = piv.values
        t_idx = all_dates_list.index(selected_date)
        t_vec = mat[t_idx]
        t_norm = np.linalg.norm(t_vec)

        if t_norm > 0:
            norms = np.linalg.norm(mat, axis=1) * t_norm
            sims = np.where(norms > 0, (mat @ t_vec) / norms, 0.0)
            sims[t_idx] = -1.0  # 自分自身を除外

            top_indices = np.argsort(sims)[::-1][:10]
            sim_rows = []
            for idx in top_indices:
                d_str = all_dates_list[idx]
                sim_val = float(sims[idx])
                next_top = "（翌日データなし）"
                if idx + 1 < len(all_dates_list):
                    next_d = all_dates_list[idx + 1]
                    next_s = piv.iloc[idx + 1].sort_values(ascending=False)
                    top3 = [f"{k}({v:+.1f}%)" for k, v in next_s.head(3).items() if v != 0]
                    if top3:
                        next_top = f"{next_d}: " + " / ".join(top3)
                sim_rows.append({
                    "類似していた過去日": d_str,
                    "気象類似度(%)": round(sim_val * 100, 1),
                    "その翌日に最も上昇した上位3銘柄": next_top,
                })
            st.dataframe(pd.DataFrame(sim_rows), width="stretch", hide_index=True)
    st.divider()
    st.markdown("#### 💥 過去のストップ高水準（1日 +14.5%以上）回数＆発生日履歴")
    if not summary_lu.empty:
        c1, c2 = st.columns([1.2, 1])
        with c1:
            st.markdown("**🏆 ストップ高水準（+14.5%以上）回数ランキング**")
            st.dataframe(summary_lu, width="stretch", hide_index=True)
        with c2:
            st.markdown("**📅 銘柄別の発生日カレンダー検索**")
            tgt = st.selectbox("履歴を見たい銘柄を選択", summary_lu["名称"].tolist())
            h = limit_up_df[limit_up_df["名称"] == tgt][["日付", "現在値", "昨日比(%)"]].sort_values("日付", ascending=False)
            h["昨日比(%)"] = h["昨日比(%)"].map(lambda x: f"+{x:.2f}%")
            st.dataframe(h, width="stretch", hide_index=True)
