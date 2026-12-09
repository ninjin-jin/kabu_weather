import os,re,sys,csv,hashlib,zipfile,datetime,urllib.request,urllib.parse,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.abspath('data/external/raw/tmp/_vendor_xlrd'))
import xlrd
BASE='https://www'+'.jpx.co.jp/markets/statistics-equities/investor-type/'
PAGES=[('weekly','index.html'),('monthly','00-01.html'),('yearly','00-02.html')]
RAW_DIR='data/external/raw/jpx'
OUT_DIR='data/external'
def col_idx(ref):
 n=0
 for ch in ref:
  if ch.isalpha():n=n*26+(ord(ch.upper())-64)
  else:break
 return n-1
def parse_xlsx(b):
 import io
 zf=zipfile.ZipFile(io.BytesIO(b))
 wb=ET.fromstring(zf.read('xl/workbook.xml'))
 rels=ET.fromstring(zf.read('xl/_rels/workbook.xml.rels'))
 rm={r.attrib['Id']:r.attrib['Target'] for r in rels}
 sh=[(s.attrib['name'],rm[[v for k,v in s.attrib.items() if k.endswith('}id')][0]]) for s in wb.iter() if s.tag.endswith('}sheet')]
 assert sh,'NO_SHEET'
 ss=[''.join(t.text or '' for t in si.iter() if t.tag.endswith('}t')) for si in ET.fromstring(zf.read('xl/sharedStrings.xml')).iter() if si.tag.endswith('}si')] if 'xl/sharedStrings.xml' in zf.namelist() else []
 p=sh[0][1].lstrip('/');p=p if p.startswith('xl/') else 'xl/'+p
 sx=ET.fromstring(zf.read(p))
 grid={}
 for r in sx.iter():
  if r.tag.endswith('}row'):
   rn=int(r.attrib['r'])-1;grid[rn]={}
   for c in r:
    if c.tag.endswith('}c'):
     cn=col_idx(c.attrib['r']);t=c.attrib.get('t')
     v=ss[int(c[0].text)] if t=='s' and len(c) else (''.join(x.text or '' for x in c.iter() if x.tag.endswith('}t')) if t=='inlineStr' else (c[0].text if len(c) else None))
     grid[rn][cn]=v
 assert any('千円' in str(v) for r in grid.values() for v in r.values()),'UNIT_NOT_SENYEN'
 f_col=None
 for rn in range(min(10,len(grid))):
  for cn,v in grid.get(rn,{}).items():
   if v and '海外投資家' in str(v):f_col=cn;break
  if f_col is not None:break
 assert f_col is not None,'NO_FOREIGNER_HEADER'
 hdr_row=max(rn for rn in range(min(12,len(grid))) if any(str(v).strip()=='売 Sales' for v in grid.get(rn,{}).values()))
 assert grid[hdr_row].get(f_col)=='売 Sales' and grid[hdr_row].get(f_col+1)=='買 Purchases','BAD_INST_COLS'
 assert grid[hdr_row].get(f_col+4)=='売 Sales' and grid[hdr_row].get(f_col+5)=='買 Purchases','BAD_IND_COLS'
 val_row=None;mkt_ok=False
 for rn in sorted(grid):
  if any('二市場' in str(v) for v in grid[rn].values()):mkt_ok=True
  if mkt_ok and any('金額' in str(v) for v in grid[rn].values()):val_row=rn;break
 assert val_row is not None,'NO_2MKT_VAL_ROW'
 r=grid[val_row]
 return int(r[f_col]),int(r[f_col+1]),int(r[f_col+4]),int(r[f_col+5])
def num(v):return int(str(v).replace(',','').strip())
def parse_xls(b):
 bk=xlrd.open_workbook(file_contents=b)
 assert 'Tokyo & Nagoya' in bk.sheet_names(),'NO_2MKT_SHEET'
 sh=bk.sheet_by_name('Tokyo & Nagoya')
 assert '二市場' in str(sh.cell_value(0,0)) and '[金額]' in str(sh.cell_value(0,0)),'NOT_VAL_SHEET'
 assert any('千円' in str(sh.cell_value(4,j)) for j in range(sh.ncols)),'NOT_SENYEN'
 top_s=top_b=top_net=top_tot=inst_s=inst_b=ind_s=ind_b=None
 for r in range(sh.nrows):
  a,b_c,c_c=str(sh.cell_value(r,0)).strip(),str(sh.cell_value(r,1)).strip(),str(sh.cell_value(r,2)).strip()
  if a=='海外投資家' and b_c=='売り':
   top_s=num(sh.cell_value(r,4))
   if str(sh.cell_value(r,6)).strip():top_net=num(sh.cell_value(r,6))
  elif a=='Foreigners' and b_c=='買い':
   top_b=num(sh.cell_value(r,4))
   if str(sh.cell_value(r,6)).strip():top_net=num(sh.cell_value(r,6))
  elif b_c=='合計' and top_s is not None and top_tot is None:top_tot=num(sh.cell_value(r,4))
  elif a=='法人 Institutions':inst_s,inst_b=num(sh.cell_value(r,3)),num(sh.cell_value(r,5))
  elif a=='個人 Individuals':ind_s,ind_b=num(sh.cell_value(r,3)),num(sh.cell_value(r,5))
 assert None not in (top_s,top_b,top_net,top_tot,inst_s,inst_b,ind_s,ind_b),'MISSING_XLS_CELL'
 assert inst_s+ind_s==top_s and inst_b+ind_b==top_b,'SUB_SUM_MISMATCH'
 assert top_b-top_s==top_net and top_s+top_b==top_tot,'TOP_ARITH_MISMATCH'
 return inst_s,inst_b,ind_s,ind_b
import calendar
def add_bdays(d,n):
 cur=d
 while n>0:
  cur+=datetime.timedelta(days=1)
  if cur.weekday()<5:n-=1
 return cur
def parse_period(freq,fn):
 m=re.search(r'stock_1_w_(\d{8})_(\d{8})\.xlsx$',fn)
 if freq=='weekly' and m:
  s=datetime.date.fromisoformat(f'{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:8]}')
  e=datetime.date.fromisoformat(f'{m.group(2)[:4]}-{m.group(2)[4:6]}-{m.group(2)[6:8]}')
  pub=add_bdays(e,5);return f'{s}_to_{e}',s.isoformat(),e.isoformat(),pub.isoformat(),add_bdays(pub,1).isoformat()
 m=re.search(r'stock_(?:val_)?1_m(?:20)?(\d{2})(\d{2})\.(?:xlsx|xls)$',fn)
 if freq=='monthly' and m:
  y,mo=2000+int(m.group(1)),int(m.group(2));last=calendar.monthrange(y,mo)[1]
  s,e=datetime.date(y,mo,1),datetime.date(y,mo,last);pub=add_bdays(e,6)
  return f'{y}{mo:02d}',s.isoformat(),e.isoformat(),pub.isoformat(),add_bdays(pub,1).isoformat()
 m=re.search(r'stock_val_1_y(\d{2})\.xls$',fn)
 if freq=='yearly' and m:
  y=2000+int(m.group(1));s,e=datetime.date(y,1,1),datetime.date(y,12,31);pub=add_bdays(e,7)
  return str(y),s.isoformat(),e.isoformat(),pub.isoformat(),add_bdays(pub,1).isoformat()
 return None
def run():
 fetched_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')
 man_path=os.path.join(OUT_DIR,'jpx_manifest.csv')
 existing={}
 if os.path.exists(man_path):
  for r in csv.DictReader(open(man_path,'r',encoding='utf-8')):existing[(r['freq'],r['filename'],r['sha256'])]=r
 man_rows=list(existing.values())
 freq_rows={'weekly':[],'monthly':[],'yearly':[]}
 for freq,pg in PAGES:
  html=urllib.request.urlopen(BASE+pg,timeout=20).read().decode('utf-8','ignore')
  links=[x for x in re.findall(r"href=[\x27\x22]([^\x27\x22]+)[\x27\x22]",html,re.I) if x.lower().endswith(('.xlsx','.xls'))]
  os.makedirs(os.path.join(RAW_DIR,freq),exist_ok=True)
  for lk in links:
   fu=urllib.parse.urljoin(BASE+pg,lk);fn=os.path.basename(fu);pinfo=parse_period(freq,fn)
   if not pinfo:continue
   pid,pstart,pend,pub_dt,avail_dt=pinfo
   b=urllib.request.urlopen(fu,timeout=20).read();sha=hashlib.sha256(b).hexdigest()
   raw_p=os.path.join(RAW_DIR,freq,fn)
   if os.path.exists(raw_p):
    old_sha=hashlib.sha256(open(raw_p,'rb').read()).hexdigest()
    if old_sha==sha:status='UNCHANGED'
    else:
     ts=datetime.datetime.now().strftime('%Y%m%d%H%M%S');base_n,ext=os.path.splitext(fn)
     raw_p=os.path.join(RAW_DIR,freq,f'{base_n}_rev{ts}{ext}');open(raw_p,'wb').write(b);status='REVISION'
   else:
    open(raw_p,'wb').write(b);status='NEW'
   inst_s,inst_b,ind_s,ind_b=parse_xlsx(b) if fn.lower().endswith('.xlsx') else parse_xls(b)
   tot_s,tot_b=inst_s+ind_s,inst_b+ind_b;net_v,gross_v=tot_b-tot_s,tot_s+tot_b
   if gross_v==0:status='ZERO_TRADE';f6=''
   else:f6=f'{net_v/gross_v:.12f}'
   freq_rows[freq].append({'freq':freq,'period_id':pid,'period_start':pstart,'period_end':pend,'est_publish_date':pub_dt,'available_date':avail_dt,'unit':'1000_yen','inst_sell':inst_s,'inst_buy':inst_b,'ind_sell':ind_s,'ind_buy':ind_b,'total_sell':tot_s,'total_buy':tot_b,'net_value':net_v,'gross_value':gross_v,'f6':f6,'source_file':fn,'sha256':sha})
   if (freq,fn,sha) not in existing:
    man_rows.append({'freq':freq,'period_id':pid,'filename':fn,'saved_path':raw_p,'source_url':fu,'est_publish_date':pub_dt,'fetched_at':fetched_at,'available_date':avail_dt,'sha256':sha,'status':status})
 for freq,rows in freq_rows.items():
  rows.sort(key=lambda x:x['period_start'])
  out_p=os.path.join(OUT_DIR,f'jpx_flow_{freq}.csv')
  cols=['freq','period_id','period_start','period_end','est_publish_date','available_date','unit','inst_sell','inst_buy','ind_sell','ind_buy','total_sell','total_buy','net_value','gross_value','f6','source_file','sha256']
  with open(out_p,'w',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
  print(f'SAVED {out_p}: {len(rows)} rows')
 mcols=['freq','period_id','filename','saved_path','source_url','est_publish_date','fetched_at','available_date','sha256','status']
 with open(man_path,'w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=mcols);w.writeheader();w.writerows(man_rows)
 print(f'SAVED {man_path}: {len(man_rows)} records')
if __name__=='__main__':run()
