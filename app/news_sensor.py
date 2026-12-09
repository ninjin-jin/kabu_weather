from datetime import datetime
import os, requests, feedparser, yfinance as yf, pandas as pd
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS_CSV = os.path.join(BASE_DIR, "data", "news_log.csv")
def get_yf_news(codes, cat, today, limit=3):
    out = []
    for code in codes:
        for n in (yf.Ticker(code).news or [])[:limit]:
            c = n.get("content", n)
            title = c.get("title", "")
            link = c.get("canonicalUrl", {}).get("url", "") if isinstance(c.get("canonicalUrl"), dict) else c.get("link", "")
            if title:
                out.append({"日付": today, "カテゴリ": cat, "タイトル": title, "リンク": link})
    return out
def fetch_rss(url, cat, today):
    out = []
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        feed = feedparser.parse(r.content)
        for e in feed.entries[:6]:
            out.append({"日付": today, "カテゴリ": cat, "タイトル": e.title, "リンク": e.link})
    except Exception:
        pass
    return out
def fetch_news():
    today = datetime.now().strftime("%Y-%m-%d")
    rows = []
    r1 = fetch_rss("https://yahoo.co.jp", "🏦 日銀・金利", today)
    rows.extend(r1 if r1 else get_yf_news(["8306.T", "7203.T"], "🏦 日銀・金利", today))
    r2 = fetch_rss("https://yahoo.co.jp", "🎙️ 要人発言", today)
    rows.extend(r2 if r2 else get_yf_news(["NVDA", "8035.T"], "🎙️ 要人発言", today))
    rows.extend(get_yf_news(["7011.T", "7012.T"], "🛡️ 防衛・国策", today))
    import urllib.parse
    q_us = urllib.parse.quote("米国株 NYダウ ナスダック")
    r_us = fetch_rss(f"https://google.com{q_us}&hl=ja&gl=JP&ceid=JP:ja", "🇺🇸 米国株・海外市況", today)
    rows.extend(r_us if r_us else get_yf_news(["^GSPC", "NVDA"], "🇺🇸 米国株・海外市況", today))
    df = pd.DataFrame(rows).drop_duplicates(subset=["タイトル"])
    if not df.empty:
        if not os.path.exists(NEWS_CSV) or os.path.getsize(NEWS_CSV) == 0:
            df.to_csv(NEWS_CSV, index=False, encoding="utf-8-sig")
        else:
            ex = pd.read_csv(NEWS_CSV)
            ex = ex[ex["日付"] != today]
            pd.concat([ex, df], ignore_index=True).to_csv(NEWS_CSV, index=False, encoding="utf-8-sig")
    return df
if __name__ == "__main__":
    res = fetch_news()
    print(f"✅ {len(res)}件のニュースを取得・保存しました！")