from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

root=Path(__file__).resolve().parent
out=root/'analysis_results/fruit_visualisation';out.mkdir(exist_ok=True)
fonts={f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({'font.family':next((s for s in ['Microsoft YaHei','SimHei','Noto Sans CJK SC'] if s in fonts),'DejaVu Sans'),'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'savefig.dpi':200})
early=pd.read_csv(root/'data/20261202_111703_892421/frames.csv')
later=pd.read_csv(root/'data/20261202_113420_164413/frames.csv')
w=np.array([405,425,450,475,515,550,555,600,640,690,745,855]);cols=[f'raw_{a}' for a in w]
dm=early[early.kind=='dark'][cols].mean().to_numpy();water=early[early.kind=='water'][cols].mean().to_numpy()
fig,axes=plt.subplots(2,1,figsize=(11,8),sharex=True)
for juice,color in [('Grape','#8648a7'),('Pineapple','#dd9914')]:
 x=early[early.juice==juice][cols].to_numpy(float);t=(x-dm)/(water-dm);a=-np.log10(t)
 label='葡萄汁' if juice=='Grape' else '菠萝汁（最初一组）'
 for ax,y,scale in [(axes[0],t,100),(axes[1],a,1)]:
  ax.errorbar(w,y.mean(0)*scale,yerr=y.std(0,ddof=1)*scale,fmt='o-',color=color,lw=2,capsize=3,label=label)
axes[0].set(title='葡萄汁与菠萝汁：同一轮 dark + 水参考校准',ylabel='透射率（%）')
axes[1].set(ylabel='表观吸光度（AU）',xlabel='通道标称波长（nm）')
for ax in axes:
 ax.legend();ax.grid(alpha=.18);ax.axvspan(720,865,color='grey',alpha=.08);ax.set_xlim(395,865)
axes[1].set_xticks(w);axes[1].tick_params(axis='x',rotation=55)
fig.text(.10,.025,'点为 20 帧均值，误差棒为帧间标准差；连线仅供观察，不代表连续光谱。\n菠萝汁最初一组包含明显时间漂移；灰色区信号较弱。550/555 nm 为不同带宽通道，勿解读为 5 nm 内的尖锐特征。',fontsize=9,color='#555555')
fig.tight_layout(rect=[0,.085,1,1]);fig.savefig(out/'fruit_calibrated_spectra.png');plt.close(fig)

captures=[early[early.capture_id=='C0004']]+[later[later.capture_id==c] for c in ['C0001','C0002','C0004']]
fig,axes=plt.subplots(1,2,figsize=(12,4.8))
trend=[]
for band,color in [(450,'#2475bd'),(640,'#bc493b')]:
 means=np.array([g[f'raw_{band}'].mean() for g in captures]);sd=np.array([g[f'raw_{band}'].std(ddof=1) for g in captures])
 axes[0].errorbar(range(1,5),means,yerr=sd,fmt='o-',color=color,capsize=4,lw=2,label=f'{band} nm')
 for i,(g,m,s) in enumerate(zip(captures,means,sd)):
  trend.append(dict(capture_order=i+1,sample_id=g.sample_id.iloc[0],wavelength_nm=band,mean_raw=m,sd_raw=s))
  axes[1].plot(np.arange(1,21),g[f'raw_{band}']/g[f'raw_{band}'].iloc[:5].mean(),color=plt.cm.viridis(i/3),ls='-' if band==450 else '--',label=f'第{i+1}组' if band==450 else None)
axes[0].set(title='菠萝汁：各次采集收到的透射光逐渐增多',xlabel='采集顺序（并非等时间间隔）',ylabel='原始读数（counts）',xticks=[1,2,3,4])
axes[1].set(title='每组内部的变化：后期趋于稳定',xlabel='帧号',ylabel='读数 / 本组前 5 帧均值')
for ax in axes:ax.legend();ax.grid(alpha=.18)
fig.text(.08,.025,'各组均为 20 帧；右图实线 450 nm、虚线 640 nm。原始读数未作跨批次校准。\n观察到沉淀，支持颗粒沉降与透光增加有关；测量序列中补测过水，不能仅凭这些数据排除全部光路影响。',fontsize=9,color='#555555')
fig.tight_layout(rect=[0,.105,1,1]);fig.savefig(out/'pineapple_settling.png');plt.close(fig)
pd.DataFrame(trend).to_csv(out/'pineapple_trend.csv',index=False)
print(out)
