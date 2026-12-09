import os
import streamlit as st
import prod_monitor_view

def render_data_admin(base_dir,csv_path,dates,db_mode,np_sec):
    st.markdown("### 🗄️ データ・検証管理")
    st.caption("観測データベースの収録状況・日次自動パイプライン・本番モデルの監視ステータスを一元確認する管理画面です。")
    c1,c2,c3=st.columns(3)
    c1.metric("接続データベース",db_mode,os.path.basename(csv_path))
    c2.metric("収録営業日数",str(len(dates))+chr(26085)+chr(20998),str(dates[0]) if dates else chr(45))
    c3.metric("運用フェーズ","実運用データ蓄積中","新機能開発停止・検証専念")
    st.divider()
    prod_monitor_view.render_prod_monitor(base_dir,np_sec)
    st.divider()
    st.markdown("#### 📋 確定監査ベースライン（変更禁止・参考記録）")
    st.write("- 短期20日 上昇到達（+10%以上 / T1_Once / 25特徴量）: 上位10%的中率 34.98%（ベース 21.64%・1.62倍）")
    st.write("- 中期60日 上昇到達（+30%以上 / T2_Once / 25特徴量）: 上位10%的中率 21.80%（ベース 9.69%・2.25倍）")
    st.write("- 短期20日 下落警戒（-5%以下 / T3_Risk_Once / 本番29特徴量 M0_F8）: PR-AUC 0.4224 / 上位10%的中率 50.52%")
