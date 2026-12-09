import os,csv,json,hashlib,datetime
OUT_DIR='data/external'
def verify():
 rep={'verified_at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds'),'series':{},'manifest_checked':0,'status':'PASS'}
 for freq in ('weekly','monthly','yearly'):
  p=os.path.join(OUT_DIR,f'jpx_flow_{freq}.csv')
  assert os.path.exists(p),f'MISSING_{p}'
  rows=list(csv.DictReader(open(p,'r',encoding='utf-8')))
  assert len(rows)>0,f'EMPTY_{freq}'
  seen=set()
  for r in rows:
   assert r['freq']==freq,f'FREQ_MIX:{r}'
   assert r['period_id'] not in seen,f'DUP_PERIOD:{r}'
   seen.add(r['period_id'])
   ps,pe,pub,av=[datetime.date.fromisoformat(r[k]) for k in ('period_start','period_end','est_publish_date','available_date')]
   assert ps<=pe<pub<av,f'PIT_ORDER_FAIL:{r}'
   assert av.weekday()<5,f'AVAIL_WEEKEND:{r}'
   is_,ib,ds,db,ts,tb,nv,gv=[int(r[k]) for k in ('inst_sell','inst_buy','ind_sell','ind_buy','total_sell','total_buy','net_value','gross_value')]
   assert is_+ds==ts and ib+db==tb,f'SUB_SUM_FAIL:{r}'
   assert tb-ts==nv and ts+tb==gv,f'ARITH_FAIL:{r}'
   if gv>0:assert abs(float(r['f6'])-(nv/gv))<1e-11,f'F6_FAIL:{r}'
  rep['series'][freq]={'rows':len(rows),'first_period':rows[0]['period_id'],'last_period':rows[-1]['period_id'],'first_avail':rows[0]['available_date'],'last_avail':rows[-1]['available_date']}
 mp=os.path.join(OUT_DIR,'jpx_manifest.csv')
 mrows=list(csv.DictReader(open(mp,'r',encoding='utf-8')))
 for m in mrows:
  assert os.path.exists(m['saved_path']),f'MISSING_RAW:{m}'
  h=hashlib.sha256(open(m['saved_path'],'rb').read()).hexdigest()
  assert h==m['sha256'],f'SHA_MISMATCH:{m}'
 rep['manifest_checked']=len(mrows)
 rp=os.path.join(OUT_DIR,'jpx_pit_audit_report.json')
 json.dump(rep,open(rp,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
 print('PIT_AUDIT_PASS:',json.dumps(rep,ensure_ascii=False))
if __name__=='__main__':verify()
