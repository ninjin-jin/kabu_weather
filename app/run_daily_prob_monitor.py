import os,sys,time,json,subprocess,datetime,pandas as pd
LOG_P=os.path.join("data","external","prod_pipeline_run.log")
def wlog(msg):
 os.makedirs(os.path.dirname(LOG_P),exist_ok=True)
 line=f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
 open(LOG_P,"a",encoding="utf-8").write(line+chr(10));print(line,flush=True)
def run_step(name,script,env):
 t0=time.time();wlog(f"START step={name} script={script}")
 r=subprocess.run([sys.executable,"-B",script],env=env)
 dt=round(time.time()-t0,2);wlog(f"END step={name} rc={r.returncode} elapsed={dt}s")
 return r.returncode
def main():
 mon_only=("--monitor-only" in sys.argv)
 eval_sc=os.environ.get("PROD_EVAL_SCRIPT",os.path.join("app","prod_prob_eval.py"))
 mon_sc=os.environ.get("PROD_MON_SCRIPT",os.path.join("app","prod_monitor.py"))
 env=os.environ.copy();env["PYTHONUTF8"]="1"
 wlog(f"PIPELINE_BEGIN mode={'monitor-only' if mon_only else 'full'}")
 if not mon_only:
  rc=run_step("prob_eval",eval_sc,env)
  if rc!=0: wlog(f"PIPELINE_ABORT step=prob_eval rc={rc}");return rc
 rc=run_step("prod_monitor",mon_sc,env)
 if rc!=0: wlog(f"PIPELINE_ABORT step=prod_monitor rc={rc}");return rc
 pr=pd.read_csv(os.path.join("data","external","prod_latest_probs.csv"),encoding="utf-8")
 wlog(f"PIPELINE_SUCCESS target_date={pr['日付'].iloc[0]} n_stocks={len(pr)}");return 0
if __name__=="__main__": sys.exit(main())
def main():
 mon_only=("--monitor-only" in sys.argv)
 eval_sc=os.environ.get("PROD_EVAL_SCRIPT",os.path.join("app","prod_prob_eval.py"))
 mon_sc=os.environ.get("PROD_MON_SCRIPT",os.path.join("app","prod_monitor.py"))
 env=os.environ.copy();env["PYTHONUTF8"]="1"
 wlog(f"PIPELINE_BEGIN mode={'monitor-only' if mon_only else 'full'}")
 if not mon_only:
  rc=run_step("prob_eval",eval_sc,env)
  if rc!=0: wlog(f"PIPELINE_ABORT step=prob_eval rc={rc}");return rc
 rc=run_step("prod_monitor",mon_sc,env)
 if rc!=0: wlog(f"PIPELINE_ABORT step=prod_monitor rc={rc}");return rc
 pr=pd.read_csv(os.path.join("data","external","prod_latest_probs.csv"),encoding="utf-8")
 wlog(f"PIPELINE_SUCCESS target_date={pr['日付'].iloc[0]} n_stocks={len(pr)}");return 0
if __name__=="__main__": sys.exit(main())
