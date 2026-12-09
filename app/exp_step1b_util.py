import os,sys,json,numpy as np,pandas as pd
sys.path.insert(0,"app");from audit_phase2_ext import idx_sha
def expit(z): return 1.0/(1.0+np.exp(-np.clip(z,-30,30)))
def avg_prec_np(yt,ys): o=np.argsort(-ys,kind="mergesort");y=yt[o];pos=y.sum();return float(((np.cumsum(y)/np.arange(1,len(y)+1))*y).sum()/pos) if pos>0 else 0.0
def brier_np(yt,yp): return float(np.mean((yt-yp)**2))
def fit_platt(s,y):
 w0,w1=1.0,0.0
 for _ in range(30): pr=expit(w0*s+w1);g0,g1=np.mean((pr-y)*s)+1e-4*w0,np.mean(pr-y);w=pr*(1.0-pr)+1e-6;h00,h01,h11=np.mean(w*s*s)+1e-4,np.mean(w*s),np.mean(w);det=h00*h11-h01*h01+1e-9;w0-=(h11*g0-h01*g1)/det;w1-=(-h01*g0+h00*g1)/det
 return np.array([w0,w1])
def fit_pav(s,y):
 bins=np.unique(np.quantile(s,np.linspace(0,1,101)));idx=np.clip(np.digitize(s,bins)-1,0,max(len(bins)-2,0));nb=idx.max()+1;w=np.bincount(idx,minlength=nb).astype(float);v=np.bincount(idx,weights=y,minlength=nb)/np.maximum(w,1.0);hi=np.array([bins[min(i+1,len(bins)-1)] for i in range(nb)]);m=w>0;w,v,hi=w[m],v[m],hi[m];i=0
 while i<len(v)-1:
  if v[i]>v[i+1]: nw=w[i]+w[i+1];v[i]=(v[i]*w[i]+v[i+1]*w[i+1])/nw;w[i]=nw;hi[i]=hi[i+1];v=np.delete(v,i+1);w=np.delete(w,i+1);hi=np.delete(hi,i+1);i=max(0,i-1)
  else: i+=1
 return hi,v
def pred_pav(hi,v,s): return v[np.clip(np.searchsorted(hi,s,side="left"),0,len(v)-1)]
def cal_oof(os_,oy,od,ts):
 m1,m2=od<"2019-01-01",od>="2019-01-01";wp=fit_platt(os_[m1],oy[m1]);pp=expit(wp[0]*os_[m2]+wp[1]);hi,v=fit_pav(os_[m1],oy[m1]);pi=pred_pav(hi,v,os_[m2])
 if brier_np(oy[m2],pp)<=brier_np(oy[m2],pi): wf=fit_platt(os_,oy);return expit(wf[0]*ts+wf[1])
 hif,vf=fit_pav(os_,oy);return pred_pav(hif,vf,ts)
