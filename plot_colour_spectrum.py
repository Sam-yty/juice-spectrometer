"""Display measured juice channels with shape-preserving interpolation."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

out=Path(__file__).resolve().parent/'analysis_results'
d=pd.read_csv(out/'absorbance_results.csv')
x=d.wavelength_nm.to_numpy(float)
valid=d.valid.to_numpy(bool)

def interpolate(x,y):
    # Cubic Hermite interpolation with monotonicity-preserving slopes.
    h=np.diff(x); delta=np.diff(y)/h
    slope=np.zeros(len(x))
    slope[0]=delta[0]; slope[-1]=delta[-1]
    for i in range(1,len(x)-1):
        if delta[i-1]*delta[i]>0:
            a=2*h[i]+h[i-1]; b=h[i]+2*h[i-1]
            slope[i]=(a+b)/(a/delta[i-1]+b/delta[i])
    xx=np.linspace(x[0],x[-1],1200)
    k=np.clip(np.searchsorted(x,xx)-1,0,len(x)-2)
    t=(xx-x[k])/h[k]
    yy=(2*t**3-3*t**2+1)*y[k]+(t**3-2*t**2+t)*h[k]*slope[k]+(-2*t**3+3*t**2)*y[k+1]+(t**3-t**2)*h[k]*slope[k+1]
    return xx,yy

colors=[(0,'#6d26b5'),(.06,'#4930ed'),(.14,'#1267ff'),(.23,'#00c7cf'),(.32,'#4cd22f'),(.39,'#e7ed26'),(.48,'#ffa522'),(.59,'#f53d28'),(.69,'#8c2638'),(.80,'#6a6873'),(1,'#9ba4b5')]
cmap=LinearSegmentedColormap.from_list('visible_and_NIR',colors)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':'#e8edf5','axes.labelcolor':'#e8edf5','xtick.color':'#b7c3d3','ytick.color':'#b7c3d3','axes.edgecolor':'#556074','savefig.facecolor':'#101722'})
fig,axes=plt.subplots(2,1,figsize=(12,8),sharex=True,facecolor='#101722')
for ax,field,err,label,top in zip(axes,['A_mean','T_measured_mean'],['A_sd','T_sd'],['Apparent absorbance (AU)','Transmittance (%)'],[1.08,42]):
    ax.set_facecolor('#151f2e')
    y=d[field].to_numpy(float)*(100 if field.startswith('T') else 1)
    sd=d[err].to_numpy(float)*(100 if field.startswith('T') else 1)
    # Treat each contiguous valid run independently; never bridge invalid bands.
    ids=np.flatnonzero(valid)
    runs=np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)
    for run in runs:
        if len(run)<2: continue
        xx,yy=interpolate(x[run],y[run])
        for j in range(len(xx)-1):
            ax.fill_between(xx[j:j+2],0,yy[j:j+2],color=cmap((xx[j]-405)/450),linewidth=0,alpha=.85)
        ax.plot(xx,yy,color='#f4f7fc',lw=1.6,label='Interpolated guide (not additional measurements)')
    ax.errorbar(x[valid],y[valid],yerr=sd[valid],fmt='o',ms=6,mfc='#101722',mec='white',ecolor='white',capsize=3,zorder=5,label='12 measured channels +/- frame SD')
    ax.axvspan(720,855,color='#bec8da',alpha=.07)
    ax.set(ylabel=label,ylim=(0,top),xlim=(400,860))
    ax.grid(alpha=.12,color='white'); ax.spines[['top','right']].set_visible(False)
    ax.text(.98,.86,'Weak-signal long-wavelength region',ha='right',transform=ax.transAxes,color='#bbc5d5',fontsize=9)
axes[0].legend(loc='lower left',facecolor='#151f2e',edgecolor='#435066',labelcolor='#e8edf5',fontsize=9)
axes[1].set_xlabel('Wavelength (nm)')
axes[1].set_xticks([405,425,450,475,515,550,555,600,640,690,745,855])
axes[1].tick_params(axis='x',labelrotation=55)
fig.suptitle('ORANGE JUICE  /  AS7343',x=.09,ha='left',fontsize=21,fontweight='bold',y=.98)
fig.text(.09,.925,'Orange_001 | 100% v/v | dark-subtracted, water-referenced | 20 frames',fontsize=11,color='#b7c3d3')
fig.text(.09,.025,'Colour indicates wavelength; grey denotes long wavelengths. Smooth curves are display interpolation only.\nNo extrapolation, artificial edge taper, peak detection or extra spectral resolution.',fontsize=9,color='#aab8ca')
fig.subplots_adjust(top=.88,bottom=.17,left=.09,right=.97,hspace=.22)
fig.savefig(out/'orange_colour_spectrum.png',dpi=220)
plt.close(fig)
print(out/'orange_colour_spectrum.png')
