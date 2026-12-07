from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path('analysis_results'); OUT.mkdir(exist_ok=True)
W=np.array([405,425,450,475,515,550,555,600,640,690,745,855])
cols=[f'raw_{w}' for w in W]
paths=sorted(Path('data').glob('20261201*/frames.csv'))
src=paths[-1]; df=pd.read_csv(src)
groups={k:g for k,g in df.groupby('capture_id',sort=False)}
dark=groups['C0001'][cols].to_numpy(float)
water=groups['C0002'][cols].to_numpy(float)
d=dark.mean(0); noise=np.maximum(dark.std(0,ddof=1),1)
r=water.mean(0)-d
limit=.95*min(65535,100*600)
stats=[]; summary=[]; results=[]; curves={}
for cid,g in groups.items():
    x=g[cols].to_numpy(float); m=x.mean(0); sd=x.std(0,ddof=1)
    good=((x-d)>5*noise).all(0)&(r>5*noise)&(x<limit).all(0)&(water<limit).all(0)&(dark<limit).all(0)
    label=cid+' '+str(g.iloc[0]['kind'])+(' Orange_001' if g.iloc[0]['kind']=='sample' else '')
    curves[cid]=(label,m,sd,good)
    summary.append(dict(capture_id=cid,kind=g.iloc[0]['kind'],sample_id=g.iloc[0]['sample_id'],concentration_pct=g.iloc[0]['concentration_pct'],frames=len(g),frame_sequence_ok=list(g.frame)==list(range(1,len(g)+1)),duplicate_frames=int(g.frame.duplicated().sum()),led_ok=bool((g.led==int(g.iloc[0]['kind']!='dark')).all()),raw_missing=int(g[cols].isna().sum().sum()),raw_out_of_range=int(((x<0)|(x>65535)).sum()),unique_full_spectra=len(np.unique(x,axis=0)),usable_channels=int(good.sum()) if cid!='C0001' else 0,gain=g.gain.iloc[0],atime=g.atime.iloc[0],astep=g.astep.iloc[0],median_frame_interval_ms=g.arduino_ms.diff().median()))
    for i,w in enumerate(W):
        stats.append(dict(capture_id=cid,wavelength_nm=w,mean_raw=m[i],sd_raw=sd[i],cv_pct=100*sd[i]/m[i] if m[i]>0 else np.nan,min_raw=x[:,i].min(),max_raw=x[:,i].max(),signal_background_ratio=m[i]/d[i] if d[i]>0 else np.nan,corrected_to_noise=(m[i]-d[i])/noise[i],near_ceiling=bool((x[:,i]>=limit).any())))
    if cid=='C0003':
        t=(x-d)/r
        for i,w in enumerate(W):
            a=-np.log10(t[:,i]) if good[i] else np.full(len(x),np.nan)
            reason='valid' if good[i] else 'reference or sample <= 5*max(dark SD,1 count), or near ceiling'
            results.append(dict(capture_id=cid,wavelength_nm=w,corrected_sample_mean=m[i]-d[i],corrected_water_mean=r[i],T_measured_mean=t[:,i].mean() if r[i]>0 else np.nan,T_sd=t[:,i].std(ddof=1) if r[i]>0 else np.nan,T_above_1_frames=int((t[:,i]>1).sum()),valid=good[i],A_mean=a.mean(),A_sd=a.std(ddof=1),reason=reason))
pd.DataFrame(stats).to_csv(OUT/'channel_statistics.csv',index=False)
pd.DataFrame(summary).to_csv(OUT/'summary.csv',index=False)
res=pd.DataFrame(results); res.to_csv(OUT/'absorbance_results.csv',index=False)
plt.rcParams.update({'font.size':10,'figure.dpi':150,'savefig.dpi':300,'axes.spines.top':False,'axes.spines.right':False})
def finish(fig,name):
    for ax in fig.axes: ax.set_xlabel('Wavelength (nm)'); ax.grid(alpha=.2); ax.set_xticks(W); ax.tick_params(axis='x',rotation=45)
    fig.tight_layout(); fig.savefig(OUT/name); plt.close(fig)
fig,ax=plt.subplots(figsize=(10,5))
for label,m,sd,good in curves.values(): ax.errorbar(W,m,yerr=sd,fmt='o-',capsize=3,label=label)
ax.set(ylabel='Raw intensity (counts)',title='Latest session: mean +/- frame SD'); ax.legend(); finish(fig,'raw_spectra.png')
for field,sdfield,ylabel,name in [('T_measured_mean','T_sd','Transmittance (dimensionless)','transmission.png'),('A_mean','A_sd','Apparent absorbance (AU)','absorbance.png')]:
    fig,ax=plt.subplots(figsize=(10,5)); valid=res.valid.to_numpy(); vals=res[field].to_numpy().copy(); vals[~valid]=np.nan
    ax.errorbar(W,vals,yerr=np.where(valid,res[sdfield],np.nan),fmt='o-',capsize=3,label='Orange_001: mean +/- frame SD')
    ax.plot(W[~valid],np.full((~valid).sum(),.04),'rx',transform=ax.get_xaxis_transform(),label='Invalid: marker has no spectral value')
    ax.set(ylabel=ylabel,title='Orange_001 / measured water reference'); ax.legend(); finish(fig,name)
fig,ax=plt.subplots(figsize=(10,5))
for label,m,sd,good in curves.values(): ax.plot(W,np.divide(100*sd,m,out=np.full_like(m,np.nan),where=m>0),'o-',label=label)
ax.set(ylabel='Raw intensity CV (%)',title='Within-capture variability (20 frames)'); ax.legend(); finish(fig,'channel_cv.png')
audit=[]
for p in paths:
    z=pd.read_csv(p)
    for cid,g in z.groupby('capture_id'):
        audit.append(f'- {p.parent.name}/{cid}: {g.iloc[0]["kind"]}, {len(g)} frames; mean raw range {g[cols].mean().min():.2f}–{g[cols].mean().max():.2f} counts.')
report='''# Latest juice measurement analysis

Only the latest session is calibrated; no V1.0/V1.1 comparison is performed. Source: `'''+str(src)+'''`.

## Acquisition audit
'''+ '\n'.join(audit)+'''

Latest CSV metadata: gain 256, ATIME 99, ASTEP 599. LED metadata is 0 for dark and 1 for water/sample. The checked-in firmware instead sets gain 16, ATIME 29 and does not emit the CFG acknowledgement required by collect.py. Thus the checked-in code is not a reproducible record of this capture; CSV settings are recorded metadata, not independently verified register values. Archive the actual uploaded sketch and library version next time. Latest data contains only one orange sample, not apple/red juice, and no independent water validation. Earlier-session water data cannot validate this session without additional evidence of unchanged setup. Earlier-session high dark counts are suspicious; LED polarity, illumination and metadata need checking, but the cause is not established.

## Methods and limitations
All 12 original wavelength labels are preserved. Statistics use sample SD (ddof=1). CV=100 SD/mean; undefined for zero mean. Signal/background=raw mean/dark mean, undefined at zero background. A zero SD can arise from integer quantisation and does not imply zero sensor noise. A provisional noise floor max(dark SD,1 count) avoids treating constant quantised dark data as noiseless. Reliable channels require reference and every sample frame corrected signal >5 times this floor. This is an operational screen, not a validated detection limit. Near-ceiling threshold is 95% of min(65535,(ATIME+1)(ASTEP+1)) using recorded settings; absence of digital clipping does not rule out analog saturation without status registers.

T=(sample-dark mean)/(water mean-dark mean). A=-log10(T), evaluated per valid frame and then averaged. A(mean T) may differ slightly from mean A. Invalid measured T values remain explicitly flagged in the table; reliable absorbance is blank. T>1 is flagged without clipping. Plot lines break at invalid channels. Error bars describe frame variability with fixed calibration means, not total uncertainty or independent preparation repeatability. Calibration uncertainty, cuvette placement and drift are not included. The 12 bands have finite bandwidths and different responses; raw counts are not spectral power. Turbid juice attenuation includes scattering and geometry effects, so reported absorbance is apparent absorbance.

## Numerical results
```
'''+res.to_string(index=False)+'''
```

## Interpretation and next measurements
Usable bands are those marked valid in absorbance_results.csv, under the provisional screen above. Weak reference bands cannot establish strong juice absorption because incident signal is already limited. Weak NIR reference signal is compatible with limited white LED NIR emission, but LED spectral output, detector response and geometry cannot be separated with these measurements. Measure source/reference response with a suitable additional light source and controlled geometry before assigning a cause.

Use five independent cuvette removals/refills for water and each juice, with 20 frames each; repeat on three days and bracket samples with water checks and a final dark. Record physical LED state, cuvette orientation, path length, dilution and actual firmware. For a dilution experiment prepare independent 0,10,25,50,75,100% v/v samples in triplicate, randomise acquisition and compare against a laboratory spectrophotometer using matched dilutions/path length and band-averaged spectra where possible. Check linearity and scattering before concentration regression. For classification collect independently labelled juice batches/preparations across days, then split by preparation/batch/day rather than frame. Twenty correlated frames from one sample do not justify ML training. Do not increase gain solely to improve weak bands without a controlled exposure series and saturation flags; verify stability and optical coupling first. Averaging may reduce random variation but cannot fix absent reference light, quantisation, drift or scattering.
'''
(OUT/'analysis_report.md').write_text(report,encoding='utf-8')
print(pd.DataFrame(summary).to_string(index=False)); print(res.to_string(index=False))
print('OUTPUTS:', ', '.join(p.name for p in OUT.iterdir()))
