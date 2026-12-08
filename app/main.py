from datetime import datetime
import os
import config
import ipo_sensor
import news_sensor
import pandas as pd
import ranking_sensor
import yfinance as yf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
CSV_PATH = os.path.join(DATA_DIR, "weather_log.csv")


def fetch_all_fast(groups, progress_cb=None):
    all_tickers = []
    for _, targets in groups:
        for code in targets.values():
            if code != "7205.T":
                all_tickers.append(code)
    all_tickers = list(dict.fromkeys(all_tickers))

    # 50銘柄ずつ小分けにして通信詰まりを完全防止
    chunk_size = 50
    chunks = [all_tickers[i : i + chunk_size] for i in range(0, len(all_tickers), chunk_size)]
    price_map = {}

    for idx, chunk in enumerate(chunks):
        if progress_cb:
            pct = 10 + int((idx / max(len(chunks), 1)) * 40)
            progress_cb(pct, f"📡 {pct}% - 株価・指数を取得中 ({idx + 1}/{len(chunks)}ブロック)...")
        try:
            raw = yf.download(
                chunk,
                period="1mo",
                group_by="ticker",
                progress=False,
                threads=False,
                timeout=10,
            )
            for code in chunk:
                try:
                    if len(chunk) == 1:
                        h = raw["Close"].dropna()
                    else:
                        if code not in raw.columns.get_level_values(0):
                            continue
                        h = raw[code]["Close"].dropna()
                    if len(h) >= 6:
                        price_map[code] = (float(h.iloc[-1]), float(h.iloc[-2]), float(h.iloc[-6]))
                except Exception:
                    pass
        except Exception as e:
            print(f"⚠️ ブロック{idx + 1}取得エラー: {e}")

    res = []
    for cat, targets in groups:
        for name, code in targets.items():
            if code in price_map:
                cur, p1d, p1w = price_map[code]
                res.append({
                    "カテゴリ": cat,
                    "名称": name,
                    "コード": code,
                    "現在値": round(cur, 2),
                    "昨日比(%)": round((cur - p1d) / p1d * 100, 2),
                    "先週比(%)": round((cur - p1w) / p1w * 100, 2),
                })
    return res


def update_prices_only(progress_cb=None):
    today = datetime.now().strftime("%Y-%m-%d")
    groups = [
        ("天気(外部)", config.MACRO_TARGETS),
        ("日経主力", config.NIKKEI_CORE),
        ("業種ETF", config.SECTORS),
        ("テーマ(注目)", config.THEMES),
    ]
    rows = fetch_all_fast(groups, progress_cb=progress_cb)
    df = pd.DataFrame(rows)
    if not df.empty:
        df.insert(0, "日付", today)
        if not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0:
            df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
        else:
            ex = pd.read_csv(CSV_PATH)
            ex = ex[ex["日付"] != today]
            pd.concat([ex, df], ignore_index=True).to_csv(
                CSV_PATH, index=False, encoding="utf-8-sig"
            )
    return len(df)


def main():
    print("📡 株価・指数データ（日経225＋全業種）を分割取得中...")
    cnt = update_prices_only()
    print(f"✅ 株価・指数 {cnt}件の保存完了")
    print("📰 ニュースセンサー稼働中...")
    news_sensor.fetch_news()
    print("⚡ ランキング・熱気センサー稼働中...")
    ranking_sensor.fetch_rankings()
    print("🆕 IPOセンサー稼働中...")
    ipo_sensor.fetch_ipo()
    print("🎉 全センサーのデータ更新が完了しました！")


if __name__ == "__main__":
    main()
