# kabu_weather プロジェクト完成版引き継ぎ資料（運用フェーズ移行版）

## 1. プロジェクトの目的と現在のシステム全体構成
- 目的: 日本株（220銘柄・2006〜2026年日次DB `data/weather_log.csv`）の気象観測・資金循環・確率モデル評価および実運用監視・ダッシュボード可視化。
- 全体フロー: `auto_run.bat` / `観測スタート.bat` -> `app/main.py`（価格・指標更新）-> `app/run_daily_prob_monitor.py` -> `app/prod_prob_eval.py`（本番推論）-> `app/prod_monitor.py`（監視・20営業日後照合・期間集計）-> `app/dashboard.py` + `app/prod_monitor_view.py`（画面表示）。

## 2. 各モデルの特徴量構成
- `T3_Risk_Once`（短期20日下落警戒 -5%以下）: 29特徴量（`M0_Base25` + F8 4指標：`f8_cs1`, `f8_iqr20`, `f8_mvol`, `f8_vreg`）を採用（A案本番反映）。
- `T1_Once`（短期20日上昇到達 +10%以上）: 現行 25特徴量（`M0_Base25`）を維持。
- `Ret20_10`（行動別期待値・FastLogistic(0.1)）: 現行 25特徴量（`M0_Base25`）を維持。

## 3. F8の定義・算出方法・データ依存関係
- 依存データ: `data/weather_log.csv` のみ（外部API追加依存なし、Point-in-Timeリークゼロ `pit_max_diff: 0.0`）。
- 4指標定義: `f8_cs1`（当日リターン銘柄間標準偏差・断面分散）、`f8_iqr20`（20日リターン四分位範囲）、`f8_mvol`（市場平均20日実現ボラティリティ）、`f8_vreg`（市場ボラティリティ長期比レジーム）。
- 実装コード抜粋（`app/prod_prob_eval.py`）:
```python
f8_df=pd.DataFrame(dict(f8_cs1=ret1.std(axis=1),f8_iqr20=mom20.quantile(0.75,axis=1)-mom20.quantile(0.25,axis=1),f8_mvol=mv,f8_vreg=mv/mv.rolling(60,min_periods=60).mean()-1),index=sd)

pnl=pnl.reset_index().rename(columns=dict(level_0="日付",level_1="コード")).merge(ef.reset_index().rename(columns=dict(index="日付")),on="日付",how="left").merge(f8_df.reset_index().rename(columns=dict(index="日付")),on="日付",how="left")

sfc=list(fm.keys());c25=sfc+list(ef.columns);c8=["f8_cs1","f8_iqr20","f8_mvol","f8_vreg"];c29=c25+c8

f8_ref=pd.read_csv("data/external/step1b_daily_feats.csv").set_index("日付")[c8];pit_max_diff=float(np.nanmax(np.abs(f8_df.values-f8_ref.reindex(sd).values)))

rep=dict(date=ld,n_stocks=len(out_df),feat_counts=dict(T1_Once=len(c25),Ret20_10=len(c25),T3_Risk_Once=len(c29)),f8_cols=c8,pit_max_diff=pit_max_diff,na_count=int(out_df.isna().sum().sum()),t1_exact_match=bool(np.allclose(p_t1_b,p_t1_n,atol=1e-12)),r20_exact_match=bool(np.allclose(p_r20_b,p_r20_n,atol=1e-12)),t3_changed=bool(not np.allclose(p_t3_b,p_t3_n,atol=1e-6)),t3_mean_before=float(p_t3_b.mean()),t3_mean_after=float(p_t3_n.mean()));open("data/external/prod_f8_verification.json","w",encoding="utf-8").write(json.dumps(rep,indent=2));print(json.dumps(rep,indent=2))

```

## 4. Step 1-A〜Step 4の実施内容と検証結果
- Step 1-A〜1-C（検証済・本番反映 `430f05e`）: 未知テスト2022-2026（250,420件）で `T3_Risk_Once` にF8追加を検証（PR-AUC `0.4224`, Top10Hit `50.52%`, 60日ブロックブートストラップ勝率 `100.0%`, 95%CI `[+1.76%, +4.47%]`）。`T1_Once`/`Ret20_10` は完全一致検証済。
- Step 2（検証済 `151db5d`）: `app/prod_monitor.py` 実装（日次スナップショット・20営業日後実績照合・異常検知・`overall`/`monthly`/`yearly`集計、全6テストPASS）。
- Step 3（検証済 `5f011d2`）: `app/run_daily_prob_monitor.py` 実装および `app/auto_run.bat`・`観測スタート.bat` 統合（全7テストPASS）。
- Step 4（検証済 `2c4daf9`）: `app/prod_monitor_view.py` 作成・`app/dashboard.py` 統合（今日の警戒状況・事後実績照合・稼働状態を過去検証50.52%と明確分離）。

## 5. 本番推論・監視・実績照合・月次年次集計の実行方法
- 一括実行（通常）: `py -B appun_daily_prob_monitor.py`
- 推論単独: `py -B app\prod_prob_eval.py` -> `data/external/prod_latest_probs.csv` 出力
- 監視・集計単独: `py -B app\prod_monitor.py` -> `data/external/prod_monitor_status.json` 出力

## 6. 日次自動実行の仕組みと復旧方法
- 自動起動: Windowsタスクスケジューラ `\KabuWeatherDaily`（毎日16:30 `app/auto_run.bat`）および手動 `観測スタート.bat` が `main.py` 正常終了後に `run_daily_prob_monitor.py` を自動実行。
- 復旧方法: 推論成功後に監視のみ失敗した場合は `py -B appun_daily_prob_monitor.py --monitor-only` で再集計可能。ログは `data/external/prod_pipeline_run.log` を確認。

## 7. ダッシュボードの構成とデータ読み込み元
- `app/dashboard.py`（1ページ縦スクロール新聞構成）から `app/prod_monitor_view.py` を呼び出し、表示時に推論を再実行せず `data/external/prod_monitor_status.json`、`data/external/prod_latest_probs.csv`、`data/external/prod_pipeline_run.log` を安全に読み込む（欠損時もクラッシュしない設計）。

## 8. Gitの最新コミットと変更ファイル
```text
fd79c6f docs(changelog): summarize Step 1-4 completion and transition to operation phase
2c4daf9 feat(dashboard): add production risk monitor and post-eval section (Step 4)
9351a01 docs(changelog): summarize Step 2-3 monitoring and pipeline integration for handoff
5f011d2 feat(pipeline): integrate daily prob_eval and prod_monitor into auto_run and manual batch
151db5d feat(monitor): add prod_monitor with daily snapshot, 20d evaluation, anomaly detection, and monthly/yearly metrics
430f05e feat(prod): deploy F8 features exclusively to T3_Risk_Once (29 feats) with full verification
```
- 作業ツリー状態（既存未コミット変更は保護・未変更）:
```text
M data/news_log.csv
 M data/ranking_log.csv
?? app/exp_step1b_eval_ab.py
?? backups/auto_run_before_monitor_20261209.bat
?? backups/dashboard_before_monitor_20261209.py
?? backups/observe_start_before_monitor_20261209.bat
?? backups/prod_before_f8_20261209/
?? backups/prod_monitor_before_agg_20261209.py
?? data/external/mof_week_parsed.csv
?? data/external/prod_pipeline_run.log
?? data/external/raw/
```

## 9. バックアップの場所と復元方法
- `backups/` 配下に全変更前スナップショットを保全済（復元時は対象ファイルを上書きコピー）:
```text
audit_phase2_before_patch_20261209.py
audit_phase2_before_patch_20261209_134207.py
auto_run_before_monitor_20261209.bat
dashboard_before_1page_20261209.py
dashboard_before_monitor_20261209.py
dashboard_before_phase4_20261209.py
observe_start_before_monitor_20261209.bat
phase2_once_baseline_exact.json
prod_before_f8_20261209
prod_monitor_before_agg_20261209.py
```

## 10. 既知の制約・統計上の注意点・今後の監視項目
- 運用方針: 新機能開発を停止し、実運用データ蓄積と検証に専念。
- 統計上の注意点: 実運用事後実績は現在 `resolved_dates: 0, pending_dates: 1`（評価待ち）。20営業日後・60営業日後は初期動作確認であり、サンプル不足の段階では過度に精度を断定しない。Top10的中率だけでなく再現率（Recall）・見逃し率（FNR）・誤警戒率（FDR）・確率校正（予測確率平均41.87%と実発生率の乖離）を監視する。
- 表現規約: 投資助言・売却指示表現は禁止（観測指標に基づく参考目安・リスク再点検情報として扱う）。
