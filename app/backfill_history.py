import os
import config
import pandas as pd
import yfinance as yf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "weather_log.csv")


def backfill(period="20y"):
    groups = [
        ("天気(外部)", config.MACRO_TARGETS),
        ("日経主力", config.NIKKEI_CORE),
        ("業種ETF", config.SECTORS),
        ("テーマ(注目)", config.THEMES),
    ]
    all_tickers = []
    for _, targets in groups:
        for code in targets.values():
            if code != "7205.T":
                all_tickers.append(code)
    all_tickers = list(dict.fromkeys(all_tickers))

    print(f"⏳ 過去{period}分の全{len(all_tickers)}銘柄データを一括ダウンロード中（約15〜30秒かかります）...")
    chunk_size = 50
    chunks = [all_tickers[i : i + chunk_size] for i in range(0, len(all_tickers), chunk_size)]
    close_dict = {}

    for idx, chunk in enumerate(chunks):
        print(f"  📡 ブロック {idx + 1}/{len(chunks)} 取得中...")
        raw = yf.download(
            chunk,
            period=period,
            group_by="ticker",
            progress=False,
            threads=False,
            timeout=20,
        )
        for code in chunk:
            try:
                if len(chunk) == 1:
                    s = raw["Close"].dropna()
                else:
                    if code not in raw.columns.get_level_values(0):
                        continue
                    s = raw[code]["Close"].dropna()
                if not s.empty:
                    s.index = pd.to_datetime(s.index).strftime("%Y-%m-%d")
                    close_dict[code] = s
            except Exception:
                pass

    print("🧮 全日付の昨日比(%)・先週比(%)を一括計算中...")
    records = []
    for cat, targets in groups:
        for name, code in targets.items():
            if code not in close_dict:
                continue
            s = close_dict[code]
            # 同じ日付の重複を除去してソート
            s = s[~s.index.duplicated(keep="last")].sort_index()
            p1d = s.pct_change(1) * 100
            p1w = s.pct_change(5) * 100
            df_t = pd.DataFrame({
                "日付": s.index,
                "カテゴリ": cat,
                "名称": name,
                "コード": code,
                "現在値": s.round(2),
                "昨日比(%)": p1d.round(2),
                "先週比(%)": p1w.round(2),
            }).dropna()
            records.append(df_t)

    full_df = pd.concat(records, ignore_index=True)

    # すでに今日保存した最新データがあれば優先して残す
    if os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 0:
        ex = pd.read_csv(CSV_PATH)
        existing_dates = set(ex["日付"].unique())
        full_df = full_df[~full_df["日付"].isin(existing_dates)]
        final_df = pd.concat([full_df, ex], ignore_index=True)
    else:
        final_df = full_df

    final_df = final_df.sort_values(["日付", "カテゴリ", "名称"]).reset_index(drop=True)
    final_df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"🎉 完了！合計 {final_df['日付'].nunique()}日分（計 {len(final_df):,}行）の気象ログを構築しました！")


if __name__ == "__main__":
    backfill("20y")
