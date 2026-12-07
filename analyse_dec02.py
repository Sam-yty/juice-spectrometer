from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

src=Path('data/20261202_111703_892421/frames.csv')
out=Path('analysis_results/20261202_111703_892421');out.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256(src.read_bytes()).hexdigest()
df=pd.read_csv(src); W=np.array([405,425,450,475,515,550,555,600,640,690,745,855]); cols=[f'raw_{w}' for w in W]
groups=dict(tuple(df.groupby('capture_id',sort=False)))
stats=[];audit=[];results=[];mismatch=[]
for cid,g in groups.items():
 x=g[cols].to_numpy(float);m=x.mean(0);sd=x.std(0,ddof=1)
 audit.append(dict(capture_id=cid,kind=g.kind.iloc[0],juice=g.juice.iloc[0],sample_id=g.sample_id.iloc[0],concentration_pct=g.concentration_pct.iloc[0],reference_id=g.reference_id.iloc[0],frames=len(g),frame_sequence_ok=list(g.frame)==list(range(1,len(g)+1)),duplicate_frame_ids=int(g.frame.duplicated().sum()),raw_missing=int(np.isnan(x).sum()),raw_out_of_range=int(((x<0)|(x>65535)).sum()),noninteger_raw=int((x!=np.floor(x)).sum()),led_ok=bool((g.led==int(g.kind.iloc[0]!='dark')).all()),settings_consistent=len(g[['gain','atime','astep']].drop_duplicates())==1,unique_spectra=len(np.unique(x,axis=0)),monotonic_arduino_ms=bool((g.arduino_ms.diff().dropna()>0).all()),median_interval_ms=g.arduino_ms.diff().median()))
 for i,w in enumerate(W):stats.append(dict(capture_id=cid,wavelength_nm=w,raw_mean=m[i],raw_sd=sd[i],raw_cv_pct=100*sd[i]/m[i] if m[i]>0 else np.nan,raw_min=x[:,i].min(),raw_max=x[:,i].max()))
 if g.kind.iloc[0]!='sample':continue
 did,wid=g.reference_id.iloc[0].split('+'); dg=groups[did];wg=groups[wid]
 assert dg.kind.iloc[0]=='dark' and wg.kind.iloc[0]=='water'
 assert len(pd.concat([g,dg,wg])[['gain','atime','astep']].drop_duplicates())==1
 dark=dg[cols].to_numpy(float);water=wg[cols].to_numpy(float)
 dm=dark.mean(0); noise=np.maximum(dark.std(0,ddof=1),1);r=water.mean(0)-dm;s=x-dm
 limit=.95*min(65535,(g.atime.iloc[0]+1)*(g.astep.iloc[0]+1))
 ok=(s>5*noise)&(r>5*noise)&(x<limit)&(water.max(0)<limit)&(dark.max(0)<limit)
 t=np.divide(s,r,out=np.full_like(s,np.nan),where=r>0)
 a=np.full_like(s,np.nan);np.log10(t,out=a,where=ok);a=-a
 stored_ok=g[[f'valid_{w}' for w in W]].to_numpy(bool)
 mismatch.append(dict(capture_id=cid,valid_flag_mismatches=int((stored_ok!=ok).sum()),T_max_difference=float(np.nanmax(np.abs(g[[f'T_{w}' for w in W]].to_numpy(float)-np.where(ok,t,np.nan)))),A_max_difference=float(np.nanmax(np.abs(g[[f'A_{w}' for w in W]].to_numpy(float)-a)))))
 for i,w in enumerate(W):
  good=bool(ok[:,i].all())
  results.append(dict(capture_id=cid,juice=g.juice.iloc[0],sample_id=g.sample_id.iloc[0],wavelength_nm=w,dark_mean=dm[i],reference_corrected=r[i],sample_corrected_mean=s[:,i].mean(),raw_cv_pct=100*sd[i]/m[i],T_mean=t[:,i].mean(),T_sd=t[:,i].std(ddof=1),T_above_1_frames=int((t[:,i]>1).sum()),valid_frames=int(ok[:,i].sum()),valid_all_frames=good,A_mean=a[:,i].mean() if good else np.nan,A_sd=a[:,i].std(ddof=1) if good else np.nan,near_ceiling=bool((x[:,i]>=limit).any()),reason='passes provisional 5-count/noise screen' if good else 'invalid: weak reference/sample or near ceiling'))
res=pd.DataFrame(results)
for name,table in [('summary',pd.DataFrame(audit)),('channel_statistics',pd.DataFrame(stats)),('absorbance_results',res),('stored_calculation_audit',pd.DataFrame(mismatch))]:table.to_csv(out/(name+'.csv'),index=False)
plt.rcParams.update({'font.size':11,'savefig.dpi':220,'axes.spines.top':False,'axes.spines.right':False})
for metric,err,title,ylabel in [('T_mean','T_sd','Water-referenced transmittance','Transmittance (%)'),('A_mean','A_sd','Dark / water calibrated apparent absorbance','Apparent absorbance (AU)')]:
 fig,ax=plt.subplots(figsize=(11,5))
 for juice,g in res.groupby('juice',sort=False):
  scale=100 if metric=='T_mean' else 1
  y=g[metric].where(g.valid_all_frames).to_numpy()*scale
  ax.errorbar(W,y,yerr=g[err].where(g.valid_all_frames)*scale,fmt='o-',capsize=3,label=juice)
 ax.set(xlabel='Channel nominal wavelength (nm)',ylabel=ylabel,title=title+' | 2 Dec 2026')
 ax.set_xticks(W);ax.tick_params(axis='x',rotation=55);ax.grid(alpha=.2);ax.legend()
 fig.text(.1,.015,'Points: 20-frame means; error bars: frame SD with fixed references. Lines are guides, not resolved spectral features.',fontsize=8)
 fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(out/(metric+'.png'));plt.close(fig)
fig,ax=plt.subplots(figsize=(11,5))
for cid,g in groups.items():
 ax.errorbar(W,g[cols].mean().to_numpy(),yerr=g[cols].std(ddof=1).to_numpy(),fmt='o-',capsize=2,label=cid+' '+str(g.juice.iloc[0] if g.kind.iloc[0]=='sample' else g.kind.iloc[0]))
ax.set(xlabel='Channel nominal wavelength (nm)',ylabel='Raw intensity (counts)',title='Raw signals | 2 Dec 2026');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'raw_spectra.png');plt.close(fig)
drift=[]
fig,ax=plt.subplots(figsize=(9,4))
for cid,g in groups.items():
 if g.kind.iloc[0]=='dark':continue
 first=g[cols].head(5).mean().to_numpy();last=g[cols].tail(5).mean().to_numpy()
 for i,w in enumerate(W):drift.append(dict(capture_id=cid,wavelength_nm=w,first5_mean=first[i],last5_mean=last[i],change_pct=100*(last[i]/first[i]-1)))
 ax.plot(g.frame,g.raw_450/g.raw_450.head(5).mean(), 'o-', label=cid+' '+str(g.kind.iloc[0]))
ax.set(xlabel='Frame',ylabel='450 nm raw / first-five-frame mean',title='Within-capture temporal stability');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'temporal_stability.png');plt.close(fig)
pd.DataFrame(drift).to_csv(out/'temporal_drift.csv',index=False)
report='''# 2026-12-02 measurement analysis

Source: data/20261202_111703_892421/frames.csv. The other Dec 2 CSV contains headers only, no measurements. Four captures: dark, water, Grape_001 and Pineapple_001; 20 frames each. Concentration metadata: 100% v/v. New samples are calibrated ONLY against their own recorded reference IDs, not yesterday's calibration.

## Methods
Dark and water are averaged per channel. T=(sample-dark mean)/(water mean-dark mean); A=-log10(T), per frame. Reported A is mean frame A, not A(mean T). Sample SD uses ddof=1. Validity requires corrected reference and each sample frame >5*max(dark SD,1 count), and all relevant readings below 95% of min(65535,(ATIME+1)(ASTEP+1)). This provisional screen is not a validated detection limit or analog saturation test. Invalid channels remain flagged; T>1 is not clipped. Frame SD excludes reference uncertainty, drift and reinsertion effects. Zero SD does not establish zero noise. Original inputs are unmodified.

## Audit
'''+pd.DataFrame(audit).to_string(index=False)+'''

CSV configuration is gain=256, ATIME=99, ASTEP=599. Current saved firmware still sets gain=16 and ATIME=29, and lacks the collector's required CFG acknowledgement: actual uploaded firmware/register settings cannot be independently verified from this checkout. Preserve the actual firmware and library version. No final water-validation capture or independent preparation replicates are present.

## Results
'''+res.to_string(index=False)+'''

## Interpretation
Grape has much higher red-channel than blue/green-channel transmittance, consistent with a red/purple appearance. Pineapple also attenuates blue more strongly than red. Appearance is not a unique chemical identification. Raw counts reflect illumination, sensor response and sample attenuation; raw red counts need not be highest. A is apparent attenuation including scattering.

Grape 550 and 555 nm differ strongly: these are distinct filter bands, not two monochromatic measurements 5 nm apart. Check channel mapping against the actual library, and spectral bandwidth/out-of-band response, using narrowband LEDs and a reference spectrophotometer. Do not interpret the connecting segment as a resolved 5 nm absorption edge. Long-wavelength reference and sample signals are weak, and their rise in A is not confirmed as a physical absorption feature. No interpolation or invented peaks are used.

Pineapple has coherent upward temporal drift: the final five-frame mean exceeds the first five-frame mean by 7.10% at 450 nm and 7.17% at 640 nm. Their frame correlation is 0.9973. Grape and the earlier water capture are much more stable. This supports a common temporal effect during the pineapple capture, not independent channel noise; settling, source change and geometry are hypotheses, not demonstrated causes. The pooled mean mixes changing states. Repeat pineapple acquisition after standardised mixing and a controlled waiting period, then remeasure water immediately. Do not assume the stable earlier water excludes later source drift.

Next: reinsert/refill each sample five times; bracket acquisition with water and dark; test independent dilution preparations; compare the same samples and path length against a reference instrument. Avoid ML training from these two single-preparation captures.

## Stored calculation verification
'''+pd.DataFrame(mismatch).to_string(index=False)+'\n'
(out/'analysis_report.md').write_text(report,encoding='utf-8')
assert digest==hashlib.sha256(src.read_bytes()).hexdigest()
assert all((out/n).stat().st_size>0 for n in ['summary.csv','absorbance_results.csv','T_mean.png','A_mean.png','raw_spectra.png','analysis_report.md'])
print(pd.DataFrame(audit).to_string(index=False));print(res[['juice','wavelength_nm','T_mean','A_mean','raw_cv_pct','valid_frames']].round(4).to_string(index=False));print(pd.DataFrame(mismatch).to_string(index=False))
