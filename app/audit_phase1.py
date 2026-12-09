nl,sep=chr(10),chr(124)
import os, sys, numpy as np, pandas as pd
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "weather_log.csv")
def preflight_check(df):
    print("=== [PRE-CHECK 1] DATA and CALENDAR INTEGRITY ===")
    parsed_dt = pd.to_datetime(df["日付"], format="%Y-%m-%d", errors="coerce")
    bad_cnt = int(parsed_dt.isna().sum())
    print("Invalid date rows:", bad_cnt)
    if bad_cnt.__gt__(0):
        print(df[parsed_dt.isna()].head(5)); sys.exit(1)
    df = df.copy(); df["dt"] = parsed_dt
    all_dates = sorted(df["dt"].unique())
    sub = df[df["カテゴリ"].str.startswith("テーマ")].copy()
    miss_td = sorted(set(all_dates) - set(sub["dt"].unique()))
    print("Calendar dates:", len(all_dates), all_dates[0].strftime("%Y-%m-%d"), "to", all_dates[-1].strftime("%Y-%m-%d"), sep, "0-theme dates:", len(miss_td))
    dup_mask = sub.duplicated(subset=["dt", "コード"], keep=False)
    print("Theme rows:", len(sub), sep, "Unique symbols:", sub["コード"].nunique(), sep, "Dup rows:", int(dup_mask.sum()))
    if int(dup_mask.sum()).__gt__(0):
        print(sub[dup_mask].head(5)); sys.exit(1)
    nc = sub.groupby("コード")["名称"].nunique()
    print("Multi-name codes:", len(nc[nc.__gt__(1)]))
    if len(nc[nc.__gt__(1)]).__gt__(0):
        [print("  Multi-name:", mc, sorted(sub[sub["コード"]==mc]["名称"].unique())) for mc in nc[nc.__gt__(1)].index]
    num_val = pd.to_numeric(sub["現在値"], errors="coerce")
    bad_p = int(num_val.isna().sum() + np.isinf(num_val.fillna(0)).sum() + (num_val.__le__(0)).sum())
    print("Abnormal price rows:", bad_p)
    if bad_p.__gt__(0):
        sys.exit(1)
    sub["現在値"] = num_val.astype(float)
    d_to_i = {d: i for i, d in enumerate(all_dates)}
    sub["di"] = sub["dt"].map(d_to_i)
    g_sym = sub.groupby("コード").agg(name=("名称","last"),first_dt=("dt","min"),last_dt=("dt","max"),obs_cnt=("dt","count"),first_i=("di","min"),last_i=("di","max")).reset_index()
    g_sym["inspan_miss"] = (g_sym["last_i"] - g_sym["first_i"] + 1) - g_sym["obs_cnt"]
    print("Symbols min/med/max:", int(g_sym["obs_cnt"].min()), int(g_sym["obs_cnt"].median()), int(g_sym["obs_cnt"].max()), sep, "IPO_after_2007:", int((g_sym["first_dt"].__gt__(pd.Timestamp("2007-01-10"))).sum()), sep, "inspan_miss_cand_syms:", int((g_sym["inspan_miss"].__gt__(0)).sum()))
    return sub.drop(columns=["di"]), all_dates, g_sym
def verify_jump_dates(piv, nm_map, target_map, label_title):
    print(nl + "=== [PRE-CHECK 2] JUMP DATE VERIFICATION:", label_title, "===")
    all_d = list(piv.index)
    d_to_i = {d: i for i, d in enumerate(all_d)}
    excluded = []
    for code, d_list in target_map.items():
        if code not in piv.columns:
            print("WARNING: code not found:", code); continue
        for d_str in d_list:
            dt_c = pd.to_datetime(d_str, format="%Y-%m-%d", errors="coerce")
            if pd.isna(dt_c) or dt_c not in d_to_i or d_to_i[dt_c] == 0:
                print("WARNING: date missing or first day:", code, d_str); continue
            idx = d_to_i[dt_c]
            dt_p = all_d[idx - 1]
            p_p, p_c = piv.loc[dt_p, code], piv.loc[dt_c, code]
            if pd.isna(p_p) or pd.isna(p_c):
                print("WARNING: adjacent price missing:", code, dt_p.strftime("%Y-%m-%d"), p_p, "to", d_str, p_c); continue
            pct_in = (float(p_c) - float(p_p)) / float(p_p) * 100.0
            next_s = "next=N/A"
            if (idx + 1).__lt__(len(all_d)):
                dt_n = all_d[idx + 1]
                p_n = piv.loc[dt_n, code]
                if pd.notna(p_n) and float(p_c).__gt__(0):
                    pct_out = (float(p_n) - float(p_c)) / float(p_c) * 100.0
                    next_s = f"next={dt_n.strftime(chr(37)+chr(89)+chr(45)+chr(37)+chr(109)+chr(45)+chr(37)+chr(100))} ({float(p_n):.2f}, {pct_out:+.2f}%)"
            st_lbl = "MATCH(ge45%)" if abs(pct_in).__ge__(45.0) else "WARN(lt45%)"
            print(f"  [{st_lbl}] {code} ({nm_map.get(code,chr(39)+chr(39))}) {dt_p.strftime(chr(37)+chr(89)+chr(45)+chr(37)+chr(109)+chr(45)+chr(37)+chr(100))} ({float(p_p):.2f}) to {d_str} ({float(p_c):.2f}) [{pct_in:+.2f}%]", sep, next_s)
            excluded.append((dt_c, code))
    if "9201.T" in piv.columns:
        print("  [JAL 9201.T 2012-09-10 ~ 2012-09-25 Daily Calendar Trace]")
        for jd, jv in piv.loc[pd.Timestamp("2012-09-10"):pd.Timestamp("2012-09-25"), "9201.T"].items():
            print("   ", jd.strftime("%Y-%m-%d"), ":", f"{float(jv):.2f}" if pd.notna(jv) else "NaN")
    print("  Confirmed excluded points:", [(d.strftime("%Y-%m-%d"), c) for d, c in excluded])
    return excluded
def run_audit(piv, nm_map, g_sym, jump_pairs, mode_title):
    all_d = list(piv.index)
    test_start_dt = pd.Timestamp("2022-01-01")
    fut_idx = [i for i, d in enumerate(all_d) if d.__ge__(test_start_dt)]
    if not fut_idx:
        print("ERROR: No dates ge 2022-01-01"); sys.exit(1)
    split_i = min(fut_idx)
    first_map = dict(zip(g_sym["コード"], g_sym["first_dt"]))
    last_map = dict(zip(g_sym["コード"], g_sym["last_dt"]))
    dt_s = pd.Series(all_d, index=all_d)
    pre_m = pd.DataFrame({c: dt_s.__lt__(first_map[c]) for c in piv.columns}, index=all_d)
    post_m = pd.DataFrame({c: dt_s.__gt__(last_map[c]) for c in piv.columns}, index=all_d)
    jump_ev = pd.DataFrame(False, index=piv.index, columns=piv.columns)
    for dt_v, c in jump_pairs:
        jump_ev.loc[dt_v, c] = True
    print(nl + "=== [PHASE 1 AUDIT]", mode_title, "===")
    for h, th in [(20, 10), (60, 30), (90, 50), (250, 100)]:
        if (split_i - h).__le__(0) or (len(all_d) - h).__le__(split_i):
            print("ERROR: insufficient calendar for H=", h); continue
        tr_d = all_d[:split_i - h]
        te_d = all_d[split_i:len(all_d) - h]
        base_ok = piv.notna().__and__(piv.__gt__(0))
        fut_p_ok = pd.concat([(piv.notna().__and__(piv.__gt__(0))).shift(-k, fill_value=False) for k in range(1, h + 1)]).groupby(level=0).all().reindex(all_d)
        fut_no_j = pd.concat([(~jump_ev).shift(-k, fill_value=False) for k in range(1, h + 1)]).groupby(level=0).all().reindex(all_d)
        win_ok = base_ok.__and__(fut_p_ok).__and__(fut_no_j)
        fut_max = pd.concat([piv.shift(-k) for k in range(1, h + 1)]).groupby(level=0).max().reindex(all_d)
        ret_once = ((fut_max - piv) / piv * 100.0).where(win_ok)
        ret_end = ((piv.shift(-h) - piv) / piv * 100.0).where(win_ok)
        tr_lt = all_d[all_d.index(tr_d[-1]) + h]
        te_lt = all_d[all_d.index(te_d[-1]) + h]
        print(nl + f"[H={h:3d}d / +{th:3d}%] Purge={h}d (before2022={tr_lt.__lt__(test_start_dt)})", sep, f"TailExcl={h}d (exactEnd={(all_d.index(te_d[-1])+h)==(len(all_d)-1)})")
        print("  TRAIN:", tr_d[0].strftime("%Y-%m-%d"), "to", tr_d[-1].strftime("%Y-%m-%d"), "(target:", tr_lt.strftime("%Y-%m-%d"), ")", sep, "TEST:", te_d[0].strftime("%Y-%m-%d"), "to", te_d[-1].strftime("%Y-%m-%d"), "(target:", te_lt.strftime("%Y-%m-%d"), ")")
        ex_t = tr_d[-1]
        v_codes = [c for c in piv.columns if bool(win_ok.loc[ex_t, c])]
        if not v_codes:
            print("  SAMPLE TRACE: None valid on", ex_t.strftime("%Y-%m-%d"))
        else:
            ec = v_codes[0]; eti = all_d.index(ex_t); p0 = float(piv.loc[ex_t, ec])
            sl = piv.iloc[eti + 1:eti + h + 1][ec]; mdt = sl.idxmax(); mp = float(sl.max())
            edt = all_d[eti + h]; ep = float(piv.loc[edt, ec])
            ro, re = ret_once.loc[ex_t, ec], ret_end.loc[ex_t, ec]
            print(f"  TRACE ({ec}): t={ex_t.strftime(chr(37)+chr(89)+chr(45)+chr(37)+chr(109)+chr(45)+chr(37)+chr(100))}({p0:.1f}) max={mp:.1f}@{mdt.strftime(chr(37)+chr(89)+chr(45)+chr(37)+chr(109)+chr(45)+chr(37)+chr(100))}({(mp-p0)/p0*100:+.2f}%, Once={str(bool(ro.__ge__(th))) if pd.notna(ro) else chr(78)+chr(97)+chr(78)}) end={ep:.1f}@{edt.strftime(chr(37)+chr(89)+chr(45)+chr(37)+chr(109)+chr(45)+chr(37)+chr(100))}({(ep-p0)/p0*100:+.2f}%, End={str(bool(re.__ge__(th))) if pd.notna(re) else chr(78)+chr(97)+chr(78)})")
        for s_name, d_list in [("TRAIN", tr_d), ("TEST ", te_d)]:
            bs, prs, pos, fps, ws = base_ok.loc[d_list], pre_m.loc[d_list], post_m.loc[d_list], fut_p_ok.loc[d_list], win_ok.loc[d_list]
            e_pre = int((~bs.__and__(prs)).sum().sum())
            e_post = int((~bs.__and__(pos)).sum().sum())
            e_in = int((~bs.__and__(~prs).__and__(~pos)).sum().sum())
            e_fg = int((bs.__and__(~fps)).sum().sum())
            e_jp = int((bs.__and__(fps).__and__(~ws)).sum().sum())
            n_obs = int(ws.sum().sum())
            v_syms = ws.columns[ws.any()]
            if n_obs == 0 or len(v_syms) == 0:
                print(" ", s_name, "n_obs=0 (cannot compute)"); continue
            oh = (ret_once.loc[d_list, v_syms].__ge__(th)).where(ws[v_syms])
            eh = (ret_end.loc[d_list, v_syms].__ge__(th)).where(ws[v_syms])
            oc, ec_n = int(oh.sum().sum()), int(eh.sum().sum())
            sc = ws[v_syms].sum(); so = oh.sum() / sc * 100.0; se = eh.sum() / sc * 100.0
            print(f"  {s_name} syms={len(v_syms):3d} excl(pre={e_pre:6d}, inspan={e_in:4d}, post={e_post:4d}, fut_gap={e_fg:5d}, jump={e_jp:4d}) valid={n_obs:6d}")
            print(f"        Once={oc:5d} (all={oc/n_obs*100:5.2f}%, sym_mean={so.mean():5.2f}%, sym_med={so.median():5.2f}%)", sep, f"End={ec_n:5d} (all={ec_n/n_obs*100:5.2f}%, sym_mean={se.mean():5.2f}%, sym_med={se.median():5.2f}%)")
if __name__ == "__main__":
    raw_df = pd.read_csv(CSV_PATH)
    sub_df, all_dates, g_sym_df = preflight_check(raw_df)
    jp_dates = sorted(sub_df["dt"].unique())
    piv_df = sub_df.pivot(index="dt", columns="コード", values="現在値").reindex(jp_dates)
    name_map = dict(zip(g_sym_df["コード"], g_sym_df["name"]))
    base_j = {"2269.T": ["2009-03-12", "2009-04-01"], "9201.T": ["2010-01-13", "2010-01-20", "2010-01-29", "2010-02-01", "2010-02-02", "2012-09-19"]}
    sens_j = {"3350.T": ["2016-09-28", "2024-04-09"]}
    vb = verify_jump_dates(piv_df, name_map, base_j, "BASE DISCONTINUITIES")
    vs = verify_jump_dates(piv_df, name_map, sens_j, "3350.T SENSITIVITY")
    run_audit(piv_df, name_map, g_sym_df, vb, "MAIN (3350.T kept)")
    run_audit(piv_df, name_map, g_sym_df, vb + vs, "SENSITIVITY (3350.T 2 dates masked)")
