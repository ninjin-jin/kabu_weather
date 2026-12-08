import os, pandas as pd
p_full = os.path.join("data", "weather_log.csv")
p_cloud = os.path.join("data", "weather_cloud.csv")
if os.path.exists(p_full):
    df = pd.read_csv(p_full)
    dates = sorted(df["日付"].unique())
    keep = set(dates[-1250:])
    df[df["日付"].isin(keep)].to_csv(p_cloud, index=False, encoding="utf-8-sig")
    print("Cloud CSV updated:", len(keep), "days")
