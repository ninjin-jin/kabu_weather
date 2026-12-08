from datetime import datetime
import os
import re
import time
import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANK_CSV = os.path.join(BASE_DIR, "data", "ranking_log.csv")

KABUTAN = "https://" + "kabutan.jp"
YFINANCE_JP = "https://" + "finance.yahoo.co.jp"

SOURCES = [
    ("🚀 値上がり率TOP10", KABUTAN + "/warning/?mode=2_1", "kabutan"),
    ("⚡ 突風(ストップ高/気配)", KABUTAN + "/warning/?mode=3_1", "kabutan"),
    ("🔥 注目・アクセス熱気TOP10", YFINANCE_JP + "/stocks/ranking/bbs?market=all&term=daily", "yahoo"),
]


def fetch_rankings():
    today = datetime.now().strftime("%Y-%m-%d")
    rows = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )
    }

    for cat, url, site_type in SOURCES:
        try:
            r = requests.get(url, headers=headers, timeout=15)
            r.encoding = "utf-8"
            soup = BeautifulSoup(r.text, "html.parser")
            seen = set()

            if site_type == "kabutan":
                for tr in soup.find_all("tr"):
                    cells = [
                        c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])
                    ]
                    code_idx = -1
                    for i, val in enumerate(cells[:5]):
                        if re.match(r"^[0-9][0-9A-Z]{3}$", val):
                            code_idx = i
                            break

                    if code_idx != -1 and len(cells) > code_idx + 1:
                        code = cells[code_idx]
                        name = cells[code_idx + 1]
                        if code not in seen and name:
                            seen.add(code)
                            details = [
                                c
                                for c in cells[code_idx + 2 : code_idx + 7]
                                if c and c not in ("掲示板", "チャート", "ニュース")
                            ]
                            sub = " / ".join(details[:3])
                            rows.append({
                                "日付": today,
                                "カテゴリ": cat,
                                "順位": len(seen),
                                "概要": f"{code} {name} ({sub})" if sub else f"{code} {name}",
                            })
                            if len(seen) >= 10:
                                break

            elif site_type == "yahoo":
                for tr in soup.find_all("tr"):
                    text_all = tr.get_text(" ", strip=True)
                    m_code = re.search(r"\b([0-9][0-9A-Z]{3})\b", text_all)
                    if not m_code:
                        continue
                    code = m_code.group(1)
                    if code in seen:
                        continue

                    name = ""
                    for a in tr.find_all("a"):
                        t = a.get_text(strip=True)
                        if t and t != code and not t.isdigit() and "掲示板" not in t:
                            name = t
                            break

                    if name:
                        seen.add(code)
                        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                        extra = [c for c in cells[2:6] if c and name not in c]
                        sub = " / ".join(extra[:2])
                        rows.append({
                            "日付": today,
                            "カテゴリ": cat,
                            "順位": len(seen),
                            "概要": f"{code} {name} ({sub})" if sub else f"{code} {name}",
                        })
                        if len(seen) >= 10:
                            break

            time.sleep(1.0)
        except Exception as e:
            print(f"⚠️ {cat} 取得エラー: {e}")

    df = pd.DataFrame(rows)
    if not df.empty:
        os.makedirs(os.path.dirname(RANK_CSV), exist_ok=True)
        if not os.path.exists(RANK_CSV) or os.path.getsize(RANK_CSV) == 0:
            df.to_csv(RANK_CSV, index=False, encoding="utf-8-sig")
        else:
            ex = pd.read_csv(RANK_CSV)
            ex = ex[ex["日付"] != today]
            pd.concat([ex, df], ignore_index=True).to_csv(
                RANK_CSV, index=False, encoding="utf-8-sig"
            )
    return df


if __name__ == "__main__":
    res = fetch_rankings()
    print(f"✅ {len(res)}件のランキング・熱気データを取得しました！")
    if not res.empty:
        print(res.to_string(index=False))
