import os, pandas as pd
p_full = os.path.join("data", "weather_log.csv")
p_cloud = os.path.join("data", "weather_cloud.csv")
if os.path.exists(p_full) and os.path.exists(p_cloud):
    df1 = pd.read_csv(p_full)
    df2 = pd.read_csv(p_cloud)
    df = pd.concat([df2, df1]).drop_duplicates(subset=["日付", "コード"], keep="last")
    dates = sorted(df["日付"].unique())
    df[df["日付"].isin(set(dates[-1250:]))].to_csv(p_cloud, index=False, encoding="utf-8-sig")
    print("Cloud CSV merged:", len(dates[-1250:]), "days")
