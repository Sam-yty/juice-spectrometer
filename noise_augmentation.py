"""Noise-augmentation robustness test of the on-board model (model 0xEB03E674 training set).

Each frame of each training capture is used as a sample, and Gaussian white noise is added to the absorbance of
every band independently (SIGMA in absorbance units; the measured frame-to-frame SD is median 0.0002, 90th
percentile 0.003). Training frames get COPIES noisy copies each. Validation is leave-one-CAPTURE-out: all frames
of the held-out capture are excluded from training, then each of its frames is predicted with fresh noise.
The noise is synthetic: these results describe robustness to added noise, not new measurements.

The run order and seed reproduce the earlier scratch run (sigma 0.005 first, then 0.01), so the sigma = 0.01
numbers are the same: 615 of 705 noisy frames, 51 of 57 captures (majority of frames) identified correctly.

The concentration figure also shows the separate validation set (12-10 captures, not used in training) as
predicted by the device model, without added noise (the same triangles as report_figures.fig_concentration).

Usage:  py -3.10 noise_augmentation.py   -> report/figures/fig_noise_confusion.*, fig_noise_concentration.*
                                            analysis_results/noise_augmentation_20261211/frames.csv
"""
import numpy as np
import pandas as pd
import onboard_model as M
import report_figures as R          # style, palette and save()
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

SIGMAS_RUN = [0.005, 0.01]          # run in this order (reproduces the scratch run's random stream)
SIGMA = 0.01                        # the level that is plotted
COPIES = 3
REJECT = float(R.MODEL['ANGLE_REJECT_DEG'])
rng = np.random.default_rng(20261211)
OUTD = M.HERE/'analysis_results'/'noise_augmentation_20261211'
OUTD.mkdir(parents=True, exist_ok=True)

caps = M.load_training()
for s in caps:
    sess, cid = s['spec'].split(':')
    x = M.frames(sess, cid)[M.RAW].values.astype(float); d, w = M.ref_frames(s['ref'])
    s['FA'] = [M.absorbance(x[i:i+1], d, w)[0] for i in range(len(x))]


def noisy(A, sig):
    return np.where(np.isfinite(A), A + rng.normal(0, sig, A.shape), np.nan)


rows = []
for sig in SIGMAS_RUN:
    for i, s in enumerate(caps):
        train = [dict(cls=c['cls'], conc=c['conc'], A=noisy(A, sig))
                 for j, c in enumerate(caps) if j != i for A in c['FA'] for _ in range(COPIES)]
        m = M.fit(train)
        own = M.CLASSES.index(s['cls'])
        for k, A in enumerate(s['FA']):
            At = noisy(A, sig)
            p = M.predict(At, m); q = M.quantify(At, own, m)
            if p['type_status'] in (3, 4): pred = 'dilute'
            elif p['type_status'] == 0 and p['angle'] > REJECT: pred = 'rejected'
            elif p['type_status'] == 0: pred = m['classes'][p['cls']]
            else: pred = M.TYPE_STATUS[p['type_status']]
            rows.append(dict(sigma=sig, spec=s['spec'], frame=k, cls=M.class_name(s['cls']), juice=s['cls'][0],
                             conc=s['conc'], pred=pred, angle=p['angle'],
                             juice_ok_no_reject=p['type_status'] == 0 and m['juices'][p['juice']] == s['cls'][0],
                             juice_ok=pred not in ('dilute', 'rejected') and pred.split(' (')[0] == s['cls'][0],
                             conc_true_class=q['conc'] if q['conc_status'] in (0, 1, 2) else np.nan))
f = pd.DataFrame(rows)
f = f[f.sigma == SIGMA].reset_index(drop=True)
f.to_csv(OUTD/'frames.csv', index=False, float_format='%.5g')
cap_ok = f.groupby('spec').juice_ok.mean() > 0.5
print(f'sigma {SIGMA}: juice correct {f.juice_ok.sum()}/{len(f)} frames, {cap_ok.sum()}/{len(cap_ok)} captures (majority)')
print(f'  without the reject threshold (as the scratch run): {f.juice_ok_no_reject.sum()}/{len(f)} frames')

NAMES = R.CLASS_NAMES
NOTE = f'Synthetic noise: σ = {SIGMA} A per band added to every frame ({COPIES} training copies per frame)'


def fig_noise_confusion():
    cols = NAMES + ['dilute', 'rejected']
    mat = pd.DataFrame(0, index=NAMES, columns=cols)
    for _, r in f.iterrows(): mat.loc[r.cls, r.pred] += 1
    fig, ax = plt.subplots(figsize=(R.HALF+1.2, 2.8))
    cmap = LinearSegmentedColormap.from_list('b', ['#ffffff', '#cce3fd', '#84b9f3', '#257de0', '#0e3d7e'])
    v = mat.values
    ax.imshow(v, cmap=cmap, vmin=0, vmax=v.max(), aspect='auto')
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            if v[i, j]:
                ax.text(j, i, v[i, j], ha='center', va='center', fontsize=7.5,
                        color='white' if v[i, j] > 0.55*v.max() else R.INK, fontweight='bold' if NAMES[i] == cols[j] else None)
    short = lambda s: s.replace(' (clear)', '\nclear').replace(' (turbid)', '\nturbid').replace('Blackcurrant', 'Blackc.')
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([short(c) for c in cols], fontsize=6.5)
    ax.set_yticks(range(len(NAMES))); ax.set_yticklabels(NAMES, fontsize=7)
    ax.set_xlabel('Predicted'); ax.set_ylabel('True class'); ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True); ax.set_yticks(np.arange(-.5, len(NAMES)), minor=True)
    ax.grid(which='minor', color='white', lw=2); ax.tick_params(which='minor', length=0)
    ax.set_title(f'Leave-one-capture-out, noisy frames: juice correct {int(f.juice_ok.sum())} of {len(f)} frames\n'
                 f'({int(cap_ok.sum())} of {len(cap_ok)} captures by majority)', loc='left')
    fig.text(0.0, -0.30, NOTE, fontsize=6.5, color=R.INK2, ha='left', va='top', transform=ax.transAxes)
    R.save(fig, 'fig_noise_confusion')
    return mat


def fig_noise_concentration(t10):
    fig, axs = plt.subplots(2, 3, figsize=(R.FULL, 4.0))
    lim = (0, 110)
    jit = np.random.default_rng(1)          # horizontal jitter only, for visibility of overlapping frames
    for ax, name in zip(axs.flat, NAMES):
        st = 'turbid' if 'turbid' in name else 'clear'; col = R.STATE_COL[st]
        g = f[f.cls == name]; ok = g.conc_true_class.notna()
        e = (g.conc_true_class - g.conc)[ok]; rm = float(np.sqrt(np.mean(e**2)))
        xx = np.array(lim)
        ax.fill_between(xx, xx-rm, xx+rm, color=R.GRID, lw=0, zorder=1)
        ax.plot(xx, xx, '-', color=R.INK2, lw=0.8, zorder=2)
        x = g.conc[ok] + jit.uniform(-1.2, 1.2, ok.sum())
        ax.plot(x, g.conc_true_class[ok], R.STATE_MK[st], color=col, ms=2.6, alpha=0.55, mew=0, zorder=3)
        juice = name.split(' (')[0]
        tt = t10[(t10.juice == juice) & (t10.pred == name)]
        for c, gg in tt.groupby('conc'):
            v = gg.conc_pred.values; sd = v.std(ddof=1) if len(v) > 1 else np.nan
            ax.errorbar(c, v.mean(), yerr=sd if len(v) > 1 else None, fmt='^', ms=5, color=R.INK,
                        mfc='white', mew=1.1, capsize=2.5, zorder=4)
            ax.annotate(f'{v.mean():.1f}' + (f' ± {sd:.2f} (n={len(v)})' if sd < 0.1 else f' ± {sd:.1f} (n={len(v)})' if len(v) > 1 else ''),
                        (c, v.mean()), textcoords='offset points', xytext=(5, -9), fontsize=6.3, color=R.INK)
        n_na = int((~ok).sum()); ncap = g.spec.nunique()
        ax.text(0.04, 0.95, f'RMSE {rm:.1f} points\n{ok.sum()} frames, {ncap} captures' +
                (f'\n{n_na} frames too dark' if n_na else ''), transform=ax.transAxes, va='top', fontsize=7, color=R.INK)
        ax.set(xlim=lim, ylim=lim); ax.set_aspect('equal')
        ax.set_title(name, loc='left')
    for ax in axs[1]: ax.set_xlabel('True concentration (%)')
    for ax in axs[:, 0]: ax.set_ylabel('Predicted (%)')
    H = [Line2D([], [], ls='', marker='o', color=R.C1, ms=4), Line2D([], [], ls='', marker='s', color=R.C2, ms=4),
         Line2D([], [], ls='', marker='^', color=R.INK, mfc='white', ms=5)]
    fig.legend(H, ['noisy frame, clear class', 'noisy frame, turbid class', 'validation set (no added noise)'],
               loc='upper center', ncol=3,
               bbox_to_anchor=(0.5, 1.0), fontsize=7)
    fig.text(0.5, 1.045, NOTE + '; leave-one-capture-out', ha='center', va='bottom', fontsize=6.5, color=R.INK2)
    fig.tight_layout(h_pad=0.6, w_pad=0.4, rect=(0, 0, 1, 0.94))
    R.save(fig, 'fig_noise_concentration')


if __name__ == '__main__':
    fig_noise_confusion()
    fig_noise_concentration(R.test_1210(M.REF_FIXED))
