# CHANGELOG

## - 2026-12-08
- 初期構成作成

## - 2026-12-08
- 米国指標ティッカーをETF(SOXX, QQQ, IEF, VIXY)へ変更
- 風向き自動判定コメントとCSVの日次追記・同日上書き更新処理を追加

## - 2026-12-08
- StreamlitによるWebダッシュボード (`app/dashboard.py`) と起動用 `ダッシュボード起動.bat` を追加

## - 2026-12-08
- ダッシュボードの比較グラフを横棒グラフ(horizontal=True)に変更しラベル視認性を改善

## - 2026-12-08
- 棒グラフの積み上げ(stack)を解除(stack=False)し、先週比が高い順に表示するよう改善

## - 2026-12-08
- Streamlit最新仕様(width="stretch")に対応し警告を解消、batの最小化起動に対応

## - 2026-12-08
- 日銀・要人発言・防衛ニュースを取得・蓄積する `app/news_sensor.py` を追加しダッシュボードに統合

## - 2026-12-08
- 画面最上部に4大サマリーカードと3行自動解説を配置し、詳細をタブ切り替え式に刷新

## - 2026-12-08
- 値上がり率・特別気配・SNS掲示板熱気を取得する `app/ranking_sensor.py` を追加しダッシュボードに統合

## - 2026-12-08
- 有名投資家・GPIF動向と1ヶ月トレンドを表示する `app/whale_sensor.py` と `🌊 海流・大口プロ動向` タブを追加

## [2026-12-08] �����L���O�Z���T�[���S�����E�����̕������\��p�l���ǉ�
- ranking_sensor.py�̃n�C�u���b�h�擾�Ή���dashboard.py�ւ�2�񕗌����V�i���I����p�l�������������B

## [2026-12-08] config.py�̊Ď��e�[�}�E�Ǝ�ETF�啝�g�[
- AI�����́E�d�͌����E���Z�����E���Ў����E�G���^��IP�E�Í����Y��6�e�[�}(18����)����ю�v�Ǝ�ETF5�{��ǉ��B

## [2026-12-08] main.py�ꊇ�_�E�����[�h�̒ʐM�ҋ@����
- yf.download��threads=False�Etimeout=10�ɕύX���A�X�V�{�^���������̒x���������B

## [2026-12-08] �X�V�{�^���̃��A���^�C�����i�s�o�[�\���ƃn���O����
- subprocess�Ăяo����p�~���Ast.progress�ɂ��15%��55%��80%��100%�̒i�K�i���\���������B

## [2026-12-08] �����̕������\����d�v�x�������N�E���v�X�R�A�����L���O�\�֍��V
- �O�����E�g�����h�E����C���E�����L���O�M�C�𐔒l�����ăg�b�v5�E���[�X�g5��\������悤���P�B

## [2026-12-08] ���o225�ԗ��E���v�x�����L���OTOP10���EIPO�^�u����
- main.py��dashboard.py��ipo_sensor�𓝍����A7�^�u�\������э��v�x�����L���OTOP10/WORST10�\���֊g���B

## [2026-12-08] ���o225�f�[�^��50���������_�E�����[�h�Ɛi���o�[�A��
- main.py��50�����`�����N�����擾��progress_cb�𓱓����A��ʖ����X�V���̒ʐM�l�܂�������B

## [2026-12-08] �C�ۍ��v�x�����L���O�Ƀ^�C�~���O����i�ߔM�E���q���E���������ځj���ǉ�
- ��T��E�����E�X�R�A����u??�ߔM(���l�x��)�v�u??���q��(�����茗)�v�u??�����E�����ڌ��v����������\���B

## [2026-12-08] �ގ�����A�i���C�U�[��NumPy�s�񍂑����ƃ^�C�~���O�\�L���P
- 5,211�����̗ގ��x�������s�񉉎Z�ƃL���b�V����0.05�b�֍��������A�^�C�~���O�\�L�𒼊��I�ȃ��x���։��P�B

## [2026-12-08] �ߋ��̃X�g�b�v�������i+14.5%�ȏ�j�񐔃����L���O��������������ǉ�
- tab7�ɉߋ�20�N�f�[�^���璊�o���������ʋ}���񐔃����L���O�Ɣ������ꗗ�J�����_�[�������B

## [2026-12-08] �C�ۍ��v�x�����L���O�ɏI�l(�~)�ƍ����(%)��ǉ�
- �����̍�헧�ėp�Ƀ����L���O�\�֏I�l(�~)�ƍ����(%)�̗��ǉ��\���B

## [2026-12-08] �C�ۍ��v�x�����L���O���c���сi�㉺2�i�j���C�A�E�g�֕ύX
- ���X�N���[�����������A�I�l�E�����E��T��E���荪���̑S�񂪈�ڂŊm�F�ł���悤�c�z�u�֕ύX�B

## [2026-12-08] �����L���O�\�Ɂu�����̍�탁���i���R����R�����g���������j�v������
- ���ԍ��M���b�v�i���{�}����̕č��}���j��g�����h���x�������R�ȓ��{��ō����������ǉ��B

## [2026-12-08] �����L���O�\����1�s�X�}�[�g�o�[�{�N���b�N�W�J�v���_�E���`���֕ύX
- st.expander�ɂ��܂肽����UI���̗p���A�ꗗ���ƍ�탁���S���̓ǂ݂₷���𗼗��B

## [2026-12-08] �����L���O�ꗗ�\�i���X�N���[���Ȃ��j�ƍ�탁���v���_�E���̃n�C�u���b�hUI����
- ���l7��̃N���[���Ȉꗗ�\�ƁA�I������̍�탁����S���\������v���_�E���`���֍œK���B

## [2026-12-08] �����L���O�\�̍s�N���b�N�A���ō�탁����\������UI�֍��V
- st.dataframe��on_select�@�\�ɂ��A�ꗗ�\�̌����ڂ�ۂ����܂ܑI���s�̍�탁���������ɓW�J�����悤���P�B

## [2026-12-08] ��������A�R�[�f�B�I���ɂ��u�^���Ƀ|�R�b�ƊJ����ꗗ�\�vUI����
- �s�N���b�N�ŊY�������̐^���ɍ�탁�����J���铙�����񃊃X�g�`���֍��V�B

## [2026-12-08] ���������ɋɏ������ŉ����\������HTML2�i�g�݃e�[�u��������
- ���l�s�̒�����7�񌋍��̋ɏ���������s��z�u���A�X�N���[�������őS��񂪈�ڗđR�ɂȂ�UI�֍��V�B

## [2026-12-08] ���������ɋɏ������ŉ����\������HTML2�i�g�݃e�[�u��������
- �`�F�b�N�{�b�N�X�I������p�~���A���l�s�̒�����7�񌋍��̋ɏ������i11px�j����s���펞�\������2�i�g��UI�֕ύX�B

## [2026-12-08] �����s�^�b�v�ő����ɍ�탁�����J����A�R�[�f�B�I��UI�֐i��
- HTML��details/summary�^�O���̗p���A���i��1�s�ŃX�b�L���\�����A�C�ɂȂ�������N���b�N����Ɨ΁E�Ԃ̍�탁�����|�R�b�ƓW�J����d�l�ɕύX�B
- ��탁���̃t�H���g�T�C�Y��12px����14px�֊g�債���F��������B
- �u�㏸�����v�u�g��蒆�v�̍�탁���ɓ����E�����b�g�𒼊��I�ȓ��{��Ŗ��L�B

## [2026-12-09] �j���[�X�����R�t���E�O��TOP10�������킹�E24���Ԋ��S�����L�^������
- �A�R�[�f�B�I���̍�탁�����ɖ������Ƃ̍ŐV�j���[�X���o���������\������@�\��ǉ��B
- �O��TOP10�����̓����������E�������W�v����u�������킹�p�l���v��ǉ��B
- GitHub Actions�i����16:15�j�����Windows�^�X�N�X�P�W���[���i����16:30�j�ɂ�銮�S�����X�V���\�z�B
- �u������ �ŏd�v�v���������1�T�Ԉȓ���+5%�ȏ�}�������ߋ������i���͌��؃p�l���j��ǉ��B
- �������킹�e�[�u���̓���������{����i�㏸���ԁE�������j�ɐF�������A�㏸�����̋}���B�����W�v�����P�B
- �������킹�p�l����1�����E3�����E���N�E9�����E1�N��̒ǐՐ��у^�u��ǉ��B
- 2026-12-09: UI�S�̂��u���{�� �C�ۊϑ��V���v���ʃf�U�C���i��ʁE�s���ʁE�����ʁE���͖ʁE���W�ʂ�5�ʍ\���A�����ʁE�׌r���E���{����̐�/����A���d�l�X�g�����j�֑S�ʍ��V 


## [2026-12-09] 日本株 気象観測新聞UIへの刷新・日米主要指数の自動取得追加
- UI全体を白紙面・細罫線・日本株基準色統一の「日本株 気象観測新聞」5面構成へ刷新
- 題字横のメタバー右端に「最新データを観測」ボタンを配置し操作性を改善
- config.pyとnews_sensor.pyに日経平均・NYダウ・S&P500・ナスダック総合および米国株ニュースを追加


## [2026-12-09] 日本株 気象観測新聞UIへの刷新・日米主要指数の自動取得追加
- UI全体を白紙面・細罫線・日本株基準色統一の「日本株 気象観測新聞」5面構成へ刷新
- 題字横のメタバー右端に「最新データを観測」ボタンを配置し操作性を改善
- config.pyとnews_sensor.pyに日経平均・NYダウ・S&P500・ナスダック総合および米国株ニュースを追加


## [2026-12-09] 気象観測新聞UI刷新・日米指数追加・フェーズ1データ監査完了
- UI全体を白紙面・細罫線・日本株基準色統一の「日本株 気象観測新聞」5面構成へ刷新し、発行日横メタバーへ観測ボタンを配置
- 一面注目株・警戒株をTOP10/WORST10全順位表示へ拡張し、横文字指標（SOXX/VIXY）を直感的な日本語表記へ統一
- config.pyとnews_sensor.pyに日経平均・NYダウ・S&P500・ナスダック総合および米国株ニュースを追加
- 読み取り専用監査スクリプト(app/audit_phase1.py)を構築・実行し、日本株営業日(4,905日)・不連続点8日・20日+10%等の厳密ベースラインを確定

## [2026-12-09] 読み取り専用検証スクリプト app/audit_phase2.py の構築と高速化修正
- app/audit_phase2.py を新規作成し、学習データ(758,548件)と未知テストデータ(250,420件)に対する5モデル比較検証処理を実装
- app/audit_phase2.py の FastKNN 距離行列計算における参照サンプル上限(3000->800, 2000->600)と推論バッチサイズ(5000->25000)を修正し、全ターゲット完走へ高速化

## [2026-12-09] フェーズ2補完検証（app/audit_phase2.py フック追加・app/audit_phase2_ext.py 新規作成）
- 変更前の app/audit_phase2.py を backups/audit_phase2_before_patch_20261209.py へ永久退避し、未丸め基準値JSON(backups/phase2_once_baseline_exact.json)を生成
- app/audit_phase2.py に既存Once型の多層SHA-256ハッシュ(shape/dtype/sha256)と未丸めfloat64誤差照合フックを追加し、MAX_ABS_DIFF=0.000e+00(完全一致)を確認
- app/audit_phase2_ext.py を新規作成し、T2_Onceの60営業日後評価(PortExRet60d=+3.36%)・End型3ターゲット独立マスク評価・LOO補助診断・暫定カレンダー基準ペア同期ブロック95%CI・年別xターゲット別層化20%抽出(3シード一貫比較)を実装


## [2026-12-09] フェーズ3検証（app/audit_phase3.py 行動価値評価エンジンの構築と検証）
- 読み取り専用検証スクリプト app/audit_phase3.py を新規作成し、既存10種のデータ・特徴量・ラベルSHA-256ハッシュの完全一致再現性ゲートを実装
- 学習期間(<=2021-10-05)Out-of-Fold確率デシルと一時値下がり到達後の独立残存リターン分布を構築し、未知テスト期間(2022-2026)で行動別期待リターン(Decile10: 今買う+3.11% vs 値下がり待ち+1.31% vs 見送り0.00%)を検証

## Phase 3: Action-Value Evaluation (2026-12-09)
- Added `app/audit_phase3.py` for H=20d action-value audit (A1: Immediate Entry, A2: Wait-for-Dip -3%/5d, A3: Hold Cash; 0.10%x2 cost, LamES=0.5).
- Verified exact 10/10 SHA-256 input/label hash parity with `backups/phase2_once_baseline_exact.json`.
- Evaluated Decile 1..10 ex-ante E[A], U(A), qDip, and out-of-sample 2022-2026 realized returns.

- Phase 4: Integrate Phase 2/3 action-value audit metrics and disclaimers into app/dashboard.py
- Phase 4 polish: Clarify Top10 hit rate, universe-relative excess return labels, and highlight positive values in red

- Phase 5 & 1-Page UI Refactor (2026-12-09):
  - Created and executed standalone Phase 5 action-value evaluation script (app/phase5_action_eval.py) for 220 stocks.
  - Converted dashboard from 5-tab layout to 1-page vertical scroll with explicit Japan/US labels and conclusion-first order (backup: backups/dashboard_before_1page_20261209.py).
  - Fixed today conclusion dataframe reference and column names in app/dashboard.py (2026-12-09).
  - Fixed flat-day timing label fallback (d_chg <= 0.0 classified as pause instead of downtrend) in app/dashboard.py.
  - Removed all duplicate sections (TOP10/WORST10 tables and bottom news list) in app/dashboard.py.
  - Added plain-Japanese interpretation lines to the top 4-column summary bar in app/dashboard.py.
  - Separated US Semiconductor and USD/JPY into distinct columns (5-column layout) and clarified actionable market impacts in app/dashboard.py.
  - Enhanced typography hierarchy (font sizes, weights, and contrast) across dashboard.py.
  - Separated muted small labels from bold headlines and enlarged 5-column header text to 13px in app/dashboard.py.
  - Simplified borders across dashboard.py, keeping double-line strictly under the masthead.
  - Replaced horizontal-scrolling dataframe in today conclusion section with full-width 2-row table to eliminate text truncation.
  - Clarified the purpose and description of the curated pickup section in app/dashboard.py.
  - Added explicit holding-period guidance (short-to-medium term: 1 week to 1 month) to description and action memos in app/dashboard.py.
  - Added explicit holding periods and take-profit/stop-loss exit signals to all timing categories in app/dashboard.py.
  - Widened action column and updated timing labels to plain-meaning descriptions in app/dashboard.py.
  - Differentiated initial breakout buy vs momentum trend buy labels in app/dashboard.py.
  - Prioritized initial breakout buys in curated pickup sorting and added short-term battle risk notes for momentum buys in app/dashboard.py.

- UI/UX Polish & Handoff Checkpoint (2026-12-09 16:32):
  - Split top summary bar into 5 independent columns with plain-Japanese actionable impacts.
  - Improved typography contrast, simplified divider lines (keeping double-line strictly under masthead), and removed horizontal scroll truncation in curated pickup table.
  - Clarified buy vs. sell subjects, take-profit exit signals, holding periods, initial-buy priority, and short-term battle risks for momentum buys.
  - Prepared updated handoff prompt for next session.

## 2026-12-09 16:57 - 追加特徴量調査・Step 1-A仕様確定＆環境チェック停止報告
- 目的変数（Phase 3：20営業日後終値+10%以上）・PIT結合・欠損処理（学習期間中央値＋IQR＋欠損フラグ）・20営業日パージ付きウォークフォワード検証の設計仕様を確定。
- JPX投資部門別売買状況の無料アーカイブ調査完了（2016年1月第1週〜現在取得可、二市場[東京・名古屋]系列採用、2026-09-29以降新形式確認）。
- Step 1-A実行前環境チェック実施：`pandas 3.1.2` / `numpy 2.5.5` 確認、`openpyxl` / `xlrd` 未インストール（MISSING）のため指示通り `pip install` せず停止報告。

## [2026-12-09 17:19] Step 1-A完了（JPX投資部門別売買状況の取得・PIT監査PASS）＆ Step 1-B調査完了
- 隔離ディレクトリ `data/external/raw/tmp/_vendor_xlrd` に `xlrd==2.0.2` を限定導入（既存Python 3.14 / pandas 3.1.2 / numpy 2.5.5 無変更）。
- JPX公式Webアーカイブ全14ページを走査し、週次は直近5週分のみ・月次は当年のみ・年次は2016〜2025年のみ公開されている実測事実を確認。
- `app/exp_step1a_fetch_jpx_flow.py` および `app/exp_step1a_verify_pit.py` を新規作成・実行し、`PIT_AUDIT_PASS`（週次5件・月次11件・年次10件・マニフェスト26件のSHA256・1千円単位検算・PIT時間順序すべて合格）を達成。
- 2006〜2026年全期間検証可能な第1候補として財務省「対外及び対内証券売買契約等の状況（週次・指定報告機関ベース）」`week.csv`（2005年1月〜2026年11月・全1,143週・欠損ゼロ）を実測特定し、ChatGPTよりStep 1-B（F6b・F7・F8）実験実装・AB比較評価の承認を取得。

## [2026-12-09 17:33] Step 1-B完了（F6b・F7・F8特徴量構築・PIT監査・2022–2026未知テストAB比較評価）
- 財務省「対外及び対内証券売買契約等の状況（週次・指定報告機関ベース）」`week.csv`（全1,142週・2005-01-09〜2026-11-28・SHA256記録済）をパースし、1億円単位検算（取得-処分=ネット）および公表日（週終了日+5日＝木曜8:50）PITアラインを完了（`data/external/mof_f6b_weekly.csv`）。
- 既存 `data/weather_log.csv` のみから算出可能な `F7`（市場内部騰落・幅4指標）および `F8`（銘柄間分散・ボラティリティレジーム4指標）をPIT厳守で構築し、`data/external/step1b_daily_feats.csv` へ出力。
- `backups/phase2_once_baseline_exact.json` とのハッシュ完全一致（`M0_HASH:PASS`）を確認した上で、2022–2026未知テスト（250,420件）同一条件AB比較を実行（`data/external/step1b_ab_report.json`）。
- 比較結果：`F8`（銘柄間分散・ボラレジーム）単独追加（`M0_F8`）が短期20日上昇（`T1_Once`：PR-AUC 0.3299→0.3371、Top10%的中率 35.13%→35.19%、超過リターン +1.02%→+1.04%）および短期20日下落警戒（`T3_Risk_Once`：PR-AUC 0.4035→0.4224、Top10%的中率 47.22%→50.52%）の全指標を改善し最有力採用候補に確定（`F6b`・`F7`・`M0_All`は不採用）。

## [2026-12-09 17:40] Step 1-C完了＆A案本番反映（T3_Risk_OnceのみF8 29特徴量採用・全7項目検証PASS）
- `app/exp_step1c_eval.py` にて2022–2026未知テストの年別推移・60日ブロックブートストラップ1,000回95%CI・Phase 5行動別期待値AB比較を実施（`data/external/step1c_final_report.json`）。
- `T3_Risk_Once`（短期20日下落警戒-5%以下）は `F8` 追加で全5年間の的中率が向上し、ブロックブートストラップ勝率100.0%（PR-AUC差分 95%CI `[+0.0148, +0.0318]`、上位10%的中率差分 `[+1.76%, +4.47%]`）を達成。一方、`T1_Once` と `Ret20_10` は有意差なしのため現行25特徴量を据え置き。
- A案承認に基づき変更前バックアップ（`backups/prod_before_f8_20261209/`）保全の上、本番推論・検証エンジン `app/prod_prob_eval.py` を実装。`T3_Risk_Once` のみ29特徴量、`T1_Once`・`Ret20_10` は25特徴量を維持し、全220銘柄推論（`data/external/prod_latest_probs.csv`）および全7項目検証（`data/external/prod_f8_verification.json`）に完全合格。

## [2026-12-09 17:45] Step 2完了 本番監視・20営業日後実績照合・異常検知・月次/年次集計（app/prod_monitor.py）実装
- 既存予測ロジック（`app/prod_prob_eval.py`）や日次バッチには手を触れず、外側から日次記録・20営業日後照合・異常検知を行う `app/prod_monitor.py` を新規作成（変更前バックアップ `backups/prod_monitor_before_agg_20261209.py` 保全）。
- 評価済みデータ（20営業日経過後）のみを対象に、予測日ベース（`overall`・`YYYY-MM` 月次・`YYYY` 年次）で TP/FP/FN/TN、的中率（Precision）、見逃し率（FNR）、誤警戒率（FDR）、再現率（Recall）および母数・評価不能フラグ・サンプル不足注意を出力。
- 合成データ手計算照合・分母0（null処理）・未評価除外・期間合計一致・冪等性・本番JSON互換性の全6項目テスト（`ALL_6_TESTS_PASS`）および初回稼働（2026-12-09、status: OK）を確認。

## [2026-12-09 17:48] Step 3完了 日次推論・監視パイプライン統合（app/run_daily_prob_monitor.py・auto_run.bat・観測スタート.bat）
- タスクスケジューラ `\KabuWeatherDaily`（毎日16:30実行 `app/auto_run.bat`）および手動起動 `観測スタート.bat` を調査し、変更前バックアップ（`backups/auto_run_before_monitor_20261209.bat`, `backups/observe_start_before_monitor_20261209.bat`）を保全した上で統合ランナー `app/run_daily_prob_monitor.py` を連携。
- `prod_prob_eval.py` 正常終了（rc=0）時のみ `prod_monitor.py` を実行、失敗時は終了コードを引き継いで即異常終了。`--monitor-only` による監視単独復旧と構造化実行ログ（`data/external/prod_pipeline_run.log`）を実装。
- 正常系・予測失敗時スキップ・監視失敗時異常終了・同一日再実行重複なし・監視単独復旧・220銘柄整合の全7項目テスト（`ALL_7_PIPELINE_TESTS_PASS`）に合格。

## [2026-12-09 17:50] Step 2〜3総括・次チャット引き継ぎ（本番監視・月次/年次集計・日次パイプライン統合完了）
- `app/prod_monitor.py`（日次スナップショット・20営業日後実績照合・異常検知・overall/monthly/yearly集計）および `app/run_daily_prob_monitor.py`（日次推論→監視の安全統合・`--monitor-only`復旧・`auto_run.bat`/`観測スタート.bat`連携）の実装・全テスト合格・GitHub反映（`151db5d`, `5f011d2`）を完了。
- 次フェーズ（Step 4）として、検証済みの実績値と日々の警戒情報・監視ステータスを明確に分離した上で `app/dashboard.py` へ表示拡張する準備が完了。

## [2026-12-09 18:05] Step 4完了・ダッシュボードへ本番警戒状況＆事後実績照合セクションを統合
- `app/prod_monitor_view.py` を新規作成し、`app/dashboard.py` へ「本日の短期20日下落警戒状況（T3_Risk_Once / F8 4指標 / 上位10%警戒銘柄）」「実運用後の事後実績照合（overall/monthly/yearly・未評価分離・サンプル不足注意）」「本番監視・日次パイプライン稼働状態」を表示拡張。
- 過去検証実績（50.52%）と実運用後の事後実績（現在評価待ち1日）を明確に分離し、構文・データ読込テスト完了。

## [2026-12-09 18:10] 全工程（Step 1〜4）完了総括・次チャット引き継ぎ（コミット 2c4daf9）
- `app/prod_monitor_view.py` および `app/dashboard.py` にて、本日の短期20日下落警戒状況（T3_Risk_Once / F8 4指標 / 上位10%警戒銘柄）、実運用後の事後実績照合（overall/monthly/yearly・未評価分離）、本番監視稼働状態の表示を統合し GitHub 反映（`2c4daf9`）完了。
- これにて追加特徴量導入プロジェクト（Step 1〜4）の全基盤構築が完了し、日常の自動観測・運用フェーズへ移行。

## [2026-12-09 18:15] 完成版プロジェクト引き継ぎ資料 HANDOVER.md 作成・運用フェーズ移行
- Step 1-C〜Step 4 の全実装・検証結果・F8仕様・自動実行/復旧手順・バックアップ一覧・運用監視項目を網羅した `HANDOVER.md` を作成し、新機能開発を一旦停止して実運用データ蓄積・検証フェーズへ移行。

## [2026-12-09 18:25] ダッシュボード統計・警戒ラベルのやさしい日本語表現への改善
- `app/dashboard.py` と `app/prod_monitor_view.py` の統計表示を「約5回に1回(21.6%)→約3回に1回(34.98%・1.62倍)」「残り約65%は届かない」など直感的な表現に更新し、下落警戒の確定実績も `50.52%`（1.41倍）へ統一。

## [2026-12-09 18:25] セッション総括・次チャット引き継ぎ（UIやさしい日本語改善＆運用フェーズ継続）
- `app/dashboard.py` および `app/prod_monitor_view.py` の統計表示を「約5回に1回(21.6%)→約3回に1回(34.98%・1.62倍)」「残り約65%は届かない」など直感的な日本語へ改善し、下落警戒の確定数値も `50.52%`（1.41倍）へ統一。
- 新機能開発は停止中。今後は日次自動観測による実運用データ蓄積と20営業日後・60営業日後の実績照合を継続。

## [2026-12-09 18:30] 画面構成・サイドバーナビゲーション改修（新聞維持・シミュレーター/データ管理入口追加）
- `app/dashboard.py` に左サイドバーの3画面切替メニュー（日本株マーケット新聞 / 投資シミュレーター / データ・検証管理）を追加。初回起動時は新聞画面を初期表示し、`st.query_params` と `st.session_state` により前回選択画面を復元。
- `app/simulator_view.py`（将来拡張用8モードの入口レイアウト・計算ロジック未実装）および `app/data_admin_view.py`（DB状況・本番監視・確定監査ベースライン入口）を新規作成。
- バックアップを `backups/dashboard_before_sidebar_20261209.py` に保全。既存新聞機能・予測モデル・日次バッチへの影響なし。

## [2026-12-09 18:30] 画面構成・サイドバーナビゲーション改修（新聞維持・シミュレーター/データ管理入口追加）
- `app/dashboard.py` に左サイドバーの3画面切替メニュー（日本株マーケット新聞 / 投資シミュレーター / データ・検証管理）を追加。初回起動は新聞画面、リロードやブラウザの戻る・進む操作でも `st.query_params` と `nav_radio` 状態が完全同期。
- `app/simulator_view.py`（将来拡張用8モード入口・計算未実装）および `app/data_admin_view.py`（DB状況・本番監視・確定監査ベースライン入口）を新規作成。
- バックアップ保全済。既存新聞機能・予測モデル・日次バッチへの影響なし。

## [2026-12-09 18:35] セッション総括・次チャット引き継ぎ（サイドバー3画面ナビゲーション改修完了＆最終監査済）
- `app/dashboard.py` の左サイドバーへ3画面切替メニュー（日本株マーケット新聞 / 投資シミュレーター / データ・検証管理）を実装。初回表示は新聞画面、リロードおよびブラウザの戻る・進む操作でも `key=nav_radio` と `st.query_params` が完全同期し、新聞専用サイドバーも新聞画面のみで表示。
- `app/simulator_view.py`（将来拡張用8モード入口・計算未実装）および `app/data_admin_view.py`（DB収録状況・本番監視・確定監査ベースライン入口）を新規作成・構文および実機動作確認完了。

## 2026-12-09 18:46 - 投資シミュレーター中核エンジン・UI実装完了
- app/simulator_engine.py 新規作成（過去の新聞サイン再現・時点バックテスト・翌営業日終値約定・往復コスト0.20%・業種ETF1口/日本個別株100株単元）
- app/simulator_view.py 実装完了（区分A基本再現・売買履歴CSV・保有期間分析・年別税制・ドローダウン・日経平均比較・区分B改善比較）

## 2026-12-09 19:03 - 投資シミュレーター要因分解・区分Bアブレーション機能実装
- app/simulator_engine.py 拡張（売買履歴への買い起点記録、区分B用 tp_mode/buy_mode パラメータ追加、区分Aは完全維持）
- app/simulator_view.py 拡張（タブ4へ売却理由別・買い起点別の損益分解表、タブ8へB0〜B6一括アブレーション比較ボタンと買いシグナル選択を追加）
