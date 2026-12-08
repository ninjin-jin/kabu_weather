from datetime import datetime
import os
import re
import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IPO_CSV = os.path.join(BASE_DIR, "data", "ipo_log.csv")

KABUTAN = "https://" + "kabutan.jp"
URL_THEME_IPO = KABUTAN + "/themes/?theme=2026%E5%B9%B4%E3%81%AEIPO"
URL_NEWS_IPO = KABUTAN + "/news/?b=n&search=%E6%96%B0%E8%A6%8F%E5%85%AC%E9%96%8B"


def fetch_ipo():
    today = datetime.now().strftime("%Y-%m-%d")
    rows = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )
    }

    # 1. 2026年直近IPO銘柄の株価・騰落動向を取得
    try:
        r = requests.get(URL_THEME_IPO, headers=headers, timeout=15)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")
        seen = set()
        for tr in soup.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            code_idx = -1
            for i, val in enumerate(cells[:3]):
                if re.match(r"^[0-9][0-9A-Z]{3}$", val):
                    code_idx = i
                    break
            if code_idx != -1 and len(cells) > code_idx + 1:
                code = cells[code_idx]
                name = cells[code_idx + 1]
                if code not in seen and name:
                    seen.add(code)
                    details = [c for c in cells[code_idx + 2 : code_idx + 6] if c and c != "掲示板"]
                    rows.append({
                        "取得日": today,
                        "区分": "直近IPO銘柄(2026)",
                        "コード・日付": code,
                        "銘柄・タイトル": name,
                        "詳細": " / ".join(details[:3]),
                    })
                    if len(seen) >= 20:
                        break
    except Exception as e:
        print(f"⚠️ 直近IPO銘柄取得エラー: {e}")

    # 2. これから上場・公開価格決定のIPO速報ニュースを取得
    try:
        r2 = requests.get(URL_NEWS_IPO, headers=headers, timeout=15)
        r2.encoding = "utf-8"
        soup2 = BeautifulSoup(r2.text, "html.parser")
        news_cnt = 0
        for a in soup2.find_all("a", href=True):
            txt = a.get_text(strip=True)
            if ("新規公開" in txt or "新規上場" in txt) and len(txt) > 10:
                rows.append({
                    "取得日": today,
                    "区分": "IPO予定・速報",
                    "コード・日付": today,
                    "銘柄・タイトル": txt,
                    "詳細": KABUTAN + a["href"] if a["href"].startswith("/") else a["href"],
                })
                news_cnt += 1
                if news_cnt >= 10:
                    break
    except Exception as e:
        print(f"⚠️ IPO速報取得エラー: {e}")

    df = pd.DataFrame(rows)
    if not df.empty:
        os.makedirs(os.path.dirname(IPO_CSV), exist_ok=True)
        df.to_csv(IPO_CSV, index=False, encoding="utf-8-sig")
    return df


if __name__ == "__main__":
    res = fetch_ipo()
    print(f"✅ {len(res)}件のIPO情報を取得しました！")
    if not res.empty:
        print(res.head(8).to_string(index=False))
