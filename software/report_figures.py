"""Figures for the coursework report (model 0xEB03E674, firmware V2.4.1).

Every figure is drawn from data on disk: data/measurements/*/*/frames.csv, data/capture_flags.csv, data/benchtop/*.TXT and data/benchtop/Benchtop_20261211_spectra.csv (benchtop),
data/phone/ (standalone phone exports) and results/ (run validation.py and capture_analysis.py first). Measured points are always drawn; lines between band centres are guides only
(the AS7343 has 12 bands, interpolation adds no spectral resolution).

Usage:  py -3.10 software/report_figures.py        -> results/figures/fig_*.pdf and .png
"""
import csv
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import onboard_model as M

HERE = Path(__file__).resolve().parents[1]
OUT = HERE/'results'/'figures'
OUT.mkdir(parents=True, exist_ok=True)
MODEL = json.load(open(HERE/'firmware'/'AS7343_Standalone'/'model.json'))
assert MODEL['model_id'] == 0xEB03E674, hex(MODEL['model_id'])
VAL = HERE/'results'/'validation'          # leave-one-cup-out validation, written by validation.py
CAPDIR = HERE/'results'/'capture_analysis'
CAPS = pd.read_csv(CAPDIR/'captures.csv')

# Reference palette (dataviz skill, light mode): slot 1 blue, 2 orange, 3 aqua. Text stays in ink colours.
C1, C2, C3 = '#257de0', '#f47230', '#00b894'
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'], 'mathtext.fontset': 'stix',
    'font.size': 8.5, 'axes.titlesize': 8.5, 'axes.labelsize': 8.5, 'legend.fontsize': 7.5,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
    'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True, 'lines.linewidth': 1.4,
    'legend.frameon': False, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
FULL, HALF = 6.3, 3.1          # inches: text width of the A4 template, and half of it
W = M.W
SHAPE = np.isin(W, M.SHAPE_NM)
CLASS_NAMES = MODEL['classes']
STATE_COL = {'clear': C1, 'turbid': C2}
STATE_MK = {'clear': 'o', 'turbid': 's'}


def save(fig, name):
    for ext in ('pdf', 'png'):
        fig.savefig(OUT/f'{name}.{ext}')
    plt.close(fig)
    print('wrote', OUT/f'{name}.pdf')


def ref_frames(ref):
    return M.ref_frames(ref)


def frame_A(sess, cid, ref):
    """Per-frame absorbance (frames x 12) and the validity mask of the mean, as onboard_model.absorbance()."""
    x = M.frames(sess, cid)[M.RAW].values.astype(float)
    d, w = ref_frames(ref)
    A, good = M.absorbance(x, d, w)
    with np.errstate(divide='ignore', invalid='ignore'):
        Af = -np.log10((x - d.mean(0))/(w.mean(0) - d.mean(0)))
    return A, np.where(good, Af, np.nan), good


def wl_rgb(nm):
    """Approximate visible colour of a wavelength (Bruton). Used only as a wavelength key, not as the juice colour."""
    if nm < 380 or nm > 780: return (0.55, 0.55, 0.55)
    if nm < 440: r, g, b = -(nm-440)/60, 0, 1
    elif nm < 490: r, g, b = 0, (nm-440)/50, 1
    elif nm < 510: r, g, b = 0, 1, -(nm-510)/20
    elif nm < 580: r, g, b = (nm-510)/70, 1, 0
    elif nm < 645: r, g, b = 1, -(nm-645)/65, 0
    else: r, g, b = 1, 0, 0
    f = 0.3 + 0.7*(nm-380)/40 if nm < 420 else 0.3 + 0.7*(780-nm)/80 if nm > 700 else 1.0
    return tuple(min(1, max(0, (c*f)**0.8)) for c in (r, g, b))


def gradient_fill(ax, x, y, y0=0, alpha=0.55):
    """Fill under a piecewise-linear curve with the wavelength colour of each x."""
    xx = np.linspace(x.min(), x.max(), 600); yy = np.interp(xx, x, y)
    for i in range(len(xx)-1):
        ax.fill_between(xx[i:i+2], y0, yy[i:i+2], color=wl_rgb((xx[i]+xx[i+1])/2), alpha=alpha, lw=0)


# =====================================================================================================
# Fig 2: the stored blank (water reference) per band, with the dark level: what the optics deliver
# =====================================================================================================
def fig_reference():
    d, w = ref_frames(M.REF_FIXED)
    sig = w.mean(0) - d.mean(0); noise = np.maximum(d.std(0, ddof=1), 1)
    fig, ax = plt.subplots(figsize=(HALF+0.4, 2.3))
    vis = (W >= 400) & (W <= 700)
    gradient_fill(ax, W[vis], sig[vis])
    ax.plot(W, sig, '-', color=INK2, lw=0.8, zorder=2)
    ax.plot(W[SHAPE], sig[SHAPE], 'o', color=INK, ms=4.5, zorder=3, label='band used by the model')
    ax.plot(W[~SHAPE], sig[~SHAPE], 'o', mfc='white', mec=INK, ms=4.5, zorder=3, label='band not used')
    ax.axhline(M.LIMIT, color=INK2, lw=0.8, ls='--')
    ax.text(860, M.LIMIT*0.93, 'saturation limit (0.95 full scale)', ha='right', va='top', fontsize=7.5, color=INK2)
    ax.set(xlabel='Band centre wavelength (nm)', ylabel='Water signal $W-D$ (counts)', yscale='log',
           ylim=(5, 1.2e5), xlim=(395, 870))
    for nm, s, n in zip(W, sig, noise):
        if nm in (405, 745, 855): ax.annotate(f'{s:.0f}', (nm, s), textcoords='offset points', xytext=(6 if nm == 405 else 0, -11), ha='center', fontsize=7.5, color=INK2)
    ax.legend(loc='upper right', bbox_to_anchor=(1, 0.86), ncol=1, fontsize=7.5)
    t_int = (M.ATIME+1)*(M.ASTEP+1)*2.78e-3
    ax.set_title(f'Stored blank: white LED through water, gain {M.GAIN}×, {t_int:.0f} ms', loc='left')
    save(fig, 'fig_reference_spectrum')
    return dict(sig=sig.round(0).tolist(), dark_noise=noise.round(2).tolist())


# =====================================================================================================
# Fig 3: absorbance shapes of the six classes (training spectra normalised to unit length) + 475/550 ratio
# =====================================================================================================
def fig_shapes(train):
    fig = plt.figure(figsize=(FULL, 2.6))
    gs = fig.add_gridspec(1, 6, width_ratios=[1, 1, 1, 1, 0.25, 1.15], wspace=0.12)
    sh = W[SHAPE]
    juices = ['Apple', 'Blackcurrant', 'Pineapple', 'Orange']
    cen = {n: np.array(c) for n, c in zip(CLASS_NAMES, MODEL['centroids'])}
    for k, j in enumerate(juices):
        ax = fig.add_subplot(gs[0, k], sharey=None if k == 0 else fig.axes[0])
        for st in ('clear', 'turbid'):
            ss = [s for s in train if s['cls'] == (j, st)]
            if not ss: continue
            for s in ss:
                a = s['A'][SHAPE]
                if not np.all(np.isfinite(a)) or a.max() > M.CENTROID_A_MAX: continue
                ax.plot(sh, a/np.linalg.norm(a), '-', color=STATE_COL[st], lw=0.5, alpha=0.35)
            c = cen[f'{j} ({st})']
            ax.plot(sh, c, '-', color=STATE_COL[st], lw=1.6, marker=STATE_MK[st], ms=3.2,
                    mfc='white' if st == 'turbid' else STATE_COL[st], label=f'{st} ({len(ss)})')
        ax.set_title(j, loc='left'); ax.set_xticks([450, 550, 650]); ax.set_xlim(415, 700)
        ax.set_xlabel('Wavelength (nm)')
        if k == 0: ax.set_ylabel('Normalised absorbance $A/\\|A\\|$')
        else: plt.setp(ax.get_yticklabels(), visible=False)
        ax.legend(loc='upper right', fontsize=7.5, handlelength=0.9, handletextpad=0.4, borderaxespad=0.1)
        ax.set_ylim(0, 0.86)
    # ratio panel
    ax = fig.add_subplot(gs[0, 5])
    thr = MODEL['ratio_thr']
    for si, st in enumerate(('clear', 'turbid')):
        for jj, (j, col, xo) in enumerate([('Pineapple', C2, -0.12), ('Orange', C3, 0.12)]):
            r = np.array([M.ratio_of(s['A']) for s in train if s['cls'] == (j, st)]); r = r[np.isfinite(r)]
            jit = np.linspace(-0.06, 0.06, len(r)) if len(r) > 1 else [0]
            ax.plot(si + xo + np.asarray(jit), r, 'o' if j == 'Pineapple' else 'D', color=col, ms=3.5,
                    mfc='white' if st == 'turbid' else col, label=j if si == 0 else None)
        ax.plot([si-0.35, si+0.35], [thr[si]]*2, '-', color=INK, lw=1)
        ax.text(si+0.36, thr[si], f'{thr[si]:.2f}', va='center', fontsize=7.5, color=INK2)
    ax.set_xticks([0, 1]); ax.set_xticklabels(['clear', 'turbid']); ax.set_xlim(-0.5, 1.65)
    ax.set_ylabel('$A_{475}/A_{550}$'); ax.set_title('Pineapple vs orange', loc='left')
    ax.legend(loc='upper right', fontsize=7.5, handlelength=1)
    save(fig, 'fig_class_shapes')


# =====================================================================================================
# Fig 4: calibration data A(c) at one band per class, with frame-to-frame SD and the inverse calibration curve
# =====================================================================================================
CAL_SHOW = {'Apple (clear)': 450, 'Pineapple (clear)': 450, 'Orange (clear)': 515, 'Blackcurrant (clear)': 515,
            'Pineapple (turbid)': 550, 'Orange (turbid)': 600}


def fig_calibration(train):
    fig, axs = plt.subplots(2, 3, figsize=(FULL, 3.3), sharex=True)
    for ax, name in zip(axs.flat, CAL_SHOW):
        k = CLASS_NAMES.index(name); nm = CAL_SHOW[name]; ch = M.WL.index(nm)
        st = 'turbid' if 'turbid' in name else 'clear'; col = STATE_COL[st]
        ss = [s for s in train if M.class_name(s['cls']) == name]
        for s in ss:
            sess, cid = s['spec'].split(':')
            A, Af, good = frame_A(sess, cid, s['ref'])
            a = A[ch]
            if not np.isfinite(a): continue
            sd = pd.Series(Af[:, ch]).std(ddof=1)
            used = a <= M.A_FIT_MAX
            ax.errorbar(s['conc'], a, yerr=sd, fmt=STATE_MK[st], ms=4, color=col, mfc=col if used else 'white',
                        capsize=2, elinewidth=0.8, zorder=3)
        cvs = [c for c in MODEL['cal'][k] if c['nm'] == nm]
        if cvs:
            cv = cvs[0]
            if cv['ka']:
                ax.plot(cv['kc'], cv['ka'], '-', color=INK, lw=1, zorder=2)
                kind = 'isotonic table'
            else:
                aa = np.linspace(cv['a_lo'], cv['a_hi'], 100)
                ax.plot([M.cal_eval(cv, a) for a in aa], aa, '-', color=INK, lw=1, zorder=2)
                kind = 'quadratic $c(A)$'
            ax.text(0.03, 0.95, f'{nm} nm, {kind}', transform=ax.transAxes, va='top', fontsize=7.5, color=INK2)
        ax.axhline(M.A_FIT_MAX, color=INK2, lw=0.6, ls=':')
        ax.set_title(name, loc='left'); ax.set_xlim(0, 105)
        ax.set_ylim(bottom=0)
    for ax in axs[1]: ax.set_xlabel('Concentration (% of stock juice)')
    for ax in axs[:, 0]: ax.set_ylabel('Absorbance $A$')
    fig.tight_layout(h_pad=0.8, w_pad=0.6)
    save(fig, 'fig_calibration_A_vs_c')


# =====================================================================================================
# Fig 5 and 6: leave-one-cup-out validation: confusion matrix, effect of a blank offset, concentration
# =====================================================================================================
def run_capture(sess, cid, ref):
    A = M.capture(sess, cid, ref)['A']
    return M.predict(A, MODEL), A


def fig_confusion():
    """Both panels classify mean spectra, one decision per capture. Noise trials are averaged, not extra samples."""
    cols = CLASS_NAMES + ['dilute', 'rejected', 'too weak']
    counts = pd.crosstab(CAPS.cls, CAPS.outcome).reindex(index=CLASS_NAMES, columns=cols, fill_value=0)
    totals = counts.sum(axis=1)
    clean = counts.div(totals, axis=0)
    noisy = pd.read_csv(CAPDIR/'confusion_noise_fractions.csv', index_col=0).reindex(index=CLASS_NAMES, columns=cols, fill_value=0)
    assert totals.sum() == len(CAPS) == 60
    labels = ['Apple', 'Pineapple, clear', 'Orange, clear', 'Blackcurrant',
              'Pineapple, turbid', 'Orange, turbid']
    assert CLASS_NAMES == ['Apple (clear)', 'Pineapple (clear)', 'Orange (clear)',
                           'Blackcurrant (clear)', 'Pineapple (turbid)', 'Orange (turbid)']
    fig, axes = plt.subplots(1, 2, figsize=(7.7, 2.75), gridspec_kw={'wspace':.06})
    cmap = LinearSegmentedColormap.from_list('fraction', ['#ffffff','#a4d5f7','#4894d7','#165da6','#073568'])
    for k, (ax, matrix, title, expected) in enumerate(zip(axes, (clean, noisy),
        ('(a)  Measured spectra', r'(b)  Added noise, $\sigma_A=0.01$'),
        (CAPS.class_ok.mean(), pd.read_csv(CAPDIR/'noise_trials.csv').accuracy.mean()))):
        assert np.allclose(matrix.sum(axis=1), 1, atol=1e-5)
        assert abs(np.average(np.diag(matrix), weights=totals)-expected)<1e-5
        m = matrix.copy()
        m['rejected'] += m.pop('too weak')
        a = m.to_numpy()
        ax.imshow(a, vmin=0, vmax=1, cmap=cmap, aspect='auto')
        ax.grid(False)
        ax.set_title(title, fontsize=10.5, pad=7, fontweight='bold')
        for i,j in np.argwhere(a>0):
            x = a[i,j]*100
            label = '<0.1' if x<.1 else f'{x:.1f}'.removesuffix('.0')
            ax.text(j,i,label,ha='center',va='center',fontsize=9,
                    color='white' if x>55 else '#102c45',fontweight='bold' if i==j else 'normal')
        ax.set_xticks(range(8), labels+['Dilute','No ID'], rotation=44, ha='right', rotation_mode='anchor', fontsize=9)
        ax.set_yticks(range(6), [f'{name} ({n})' for name,n in zip(labels,totals)] if not k else ['']*6,fontsize=9.2)
        if not k: ax.set_ylabel('True class (captures)',fontsize=9.5)
        ax.set_xticks(np.arange(-.5,8),minor=True)
        ax.set_yticks(np.arange(-.5,6),minor=True)
        ax.grid(which='minor',color='#cdd8e2',lw=.6)
        ax.tick_params(which='both',length=0)
        for spine in ax.spines.values(): spine.set_visible(False)
    save(fig,'fig_validation_confusion')


def fig_robustness():
    """Captures identified correctly against a uniform blank offset, with the range of offsets measured with water."""
    d = pd.read_csv(CAPDIR/'offsets.csv'); n = CAPS.groupby('cls').size()
    rest = [c for c in CLASS_NAMES if c not in ('Apple (clear)', 'Pineapple (clear)')]
    others = sum(d[f'ok {c}']*n[c] for c in rest)/n[rest].sum()
    fig, ax = plt.subplots(figsize=(3.0, 2.75))
    ax.axvspan(-0.038, 0.014, color=GRID, lw=0)
    ax.text(-0.012, 4, 'observed range\nfor water', ha='center', va='bottom', fontsize=7.5, color=INK2)
    for y, col, mk, lab, lw in [(others, C3, 'D', 'other four classes', 1.2), (d['ok Pineapple (clear)'], C2, 's', 'clear pineapple', 1.2),
                                (d['ok Apple (clear)'], C1, 'o', 'apple', 1.2), (d.correct/len(CAPS), INK, None, 'all captures', 2.0)]:
        ax.plot(d.offset, 100*y, '-', color=col, marker=mk, ms=3.8, lw=lw, label=lab)
    ax.set(xlabel='Simulated water blank error in $A$', ylabel='Captures identified correctly (%)', ylim=(0, 104), xlim=(-0.042, 0.042))
    ax.set_xticks([-0.04, -0.02, 0, 0.02, 0.04]); ax.set_xticklabels(['\u22120.04', '\u22120.02', '0', '0.02', '0.04'])
    ax.legend(loc='upper center', bbox_to_anchor=(0.45, 1.24), ncol=2, fontsize=7.5, handlelength=1.6, columnspacing=1.0)
    save(fig, 'fig_validation_robustness')


def fig_concentration(rep):
    """Correctly classified capture means and the repeat captures."""
    fig, axs = plt.subplots(2, 3, figsize=(FULL, 4.1), sharex=True, sharey=True)
    lim, ytop = (0, 112), 132
    for ax, name in zip(axs.flat, CLASS_NAMES):
        st = 'turbid' if 'turbid' in name else 'clear'; col = STATE_COL[st]
        g = CAPS[(CAPS.cls == name) & CAPS.class_ok & CAPS.conc_pred.notna()]
        xx = np.array(lim); r = np.sqrt(np.mean((g.conc_pred - g.conc)**2))
        ax.fill_between(xx, xx-r, xx+r, color=GRID, lw=0, zorder=1); ax.plot(xx, xx, '-', color=INK2, lw=0.8, zorder=2)
        for bounded, h in g.groupby(g.status != 'OK'):
            ax.plot(h.conc, h.conc_pred, STATE_MK[st], ms=4.1, color=col,
                    mew=0.9, mfc='white' if bounded else col, zorder=3)
        juice = name.split(' (')[0]
        tt = rep[(rep.juice == juice) & (('turbid' in name) == (juice != 'Blackcurrant'))]
        for c, gg in tt.groupby('conc'):
            q = gg.conc_pred.values
            ax.errorbar(c, q.mean(), yerr=q.std(ddof=1) if len(q) > 1 else None, fmt='^', ms=5.5, color=INK, mfc='white', mew=1.1, capsize=2.5, zorder=4)
        ax.text(0.04, 0.96, f"RMSE {r:.1f} points\n{len(g)} correct captures",
                transform=ax.transAxes, va='top', fontsize=7.5, color=INK)
        ax.set(xlim=lim, ylim=(0, ytop)); ax.set_title(name, loc='left'); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_yticks([0, 25, 50, 75, 100])
    for ax in axs[1]: ax.set_xlabel('True concentration (%)')
    for ax in axs[:, 0]: ax.set_ylabel('Estimated (%)')
    from matplotlib.lines import Line2D
    H = [Line2D([], [], ls='', marker='o', color=C1, ms=4), Line2D([], [], ls='', marker='s', color=C2, ms=4),
         Line2D([], [], ls='', marker='^', color=INK, mfc='white', ms=5.5)]
    fig.legend(H, ['clear class', 'turbid class', 'later measurements'], loc='upper center', ncol=3, bbox_to_anchor=(0.5, 1.03), fontsize=7.5)
    fig.tight_layout(h_pad=0.6, w_pad=0.5, rect=(0, 0, 1, 0.97))
    save(fig, 'fig_validation_concentration')


# =====================================================================================================
# Fig 7: prototype and benchtop spectra after accounting for finite bandwidth
# =====================================================================================================
def read_spec(f):
    L = (HERE/'data'/'benchtop'/f).read_text().splitlines(); i = L.index('nm,Abs')
    a = np.array([[float(x) for x in l.split(',')] for l in L[i+1:] if l.strip()])
    return a[:, 0], a[:, 1]


# AS7343 typical FWHM per channel (ams OSRAM datasheet DS001046 v6-00, Fig. 7), nm
FWHM = {405: 30, 425: 22, 450: 55, 475: 30, 515: 40, 550: 35, 555: 100, 600: 80, 640: 50, 690: 55, 745: 60, 855: 54}


def bench_band(wl, spec, c, effective=True):
    """What an AS7343 channel should read for a benchtop spectrum A(l). The channel averages TRANSMITTANCE over its
    band: A_eff = -log10[ sum(R 10^-A) / sum(R) ] (effective=True), R = Gaussian with the datasheet FWHM. The LED
    spectrum inside a band was not measured and is taken as flat. effective=False gives the plain band average of A."""
    ok = spec < 2.999
    g = np.exp(-0.5*((wl-c)/(FWHM[int(c)]/2.355))**2)
    if (g*(~ok)).sum() > 0.05*g.sum() or c > 790: return np.nan
    g, a = g[ok], spec[ok]
    return float(-np.log10((g*10**-a).sum()/g.sum()) if effective else (g*a).sum()/g.sum())


BENCH_1211 = HERE/'data'/'benchtop'/'Benchtop_20261211_spectra.csv'    # other samples, see data/benchtop/spec_notes.txt
C_APPLE = '#a87900'


def fig_benchtop():
    """AS7343 vs benchtop: spectrum, value predicted for each channel from its bandwidth, measured value.
    Same samples: benchtop data/benchtop/*.TXT and the AS7343 captures of the same day. Other samples: the later benchtop set
    against AS7343 captures at the same nominal concentration. Ratios only where both absorbances exceed 0.1."""
    P = '20261208_143554_552871'; B = '20261208_122809_469154'; N, O = '20261204_143212_082338', '20261204_135859_053205'
    r8, r4 = M.REF_1208, M.REF_1204
    b11 = pd.read_csv(BENCH_1211, index_col=0); wl11 = b11.index.values.astype(float)
    cases = [('Blackcurrant', 100, 'same', B, 'C0002', r8, 'Blackcurrant_100.TXT'), ('Blackcurrant', 50, 'same', B, 'C0007', r8, 'Blackcurrant_050.TXT'),
             ('Pineapple', 40, 'same', P, 'C0005', r8, 'Pineapple_040.TXT'), ('Pineapple', 10, 'same', P, 'C0002', r8, 'Pineapple_010.TXT'),
             ('Orange', 30, 'same', P, 'C0012', r8, 'Orange_030.TXT'), ('Orange', 10, 'same', P, 'C0010', r8, 'Orange_010.TXT'),
             ('Apple', 100, 'other', O, 'C0001', r4, None), ('Apple', 50, 'other', N, 'C0011', r4, None),
             ('Pineapple', 10, 'other', P, 'C0002', r8, None), ('Orange', 10, 'other', P, 'C0010', r8, None)]
    col = {'Blackcurrant': C1, 'Pineapple': C2, 'Orange': C3, 'Apple': C_APPLE}
    fig, axs = plt.subplots(2, 2, figsize=(FULL, 4.5)); rows = []
    panel = {('Blackcurrant', 'same'): axs[0, 0], ('Apple', 'other'): axs[0, 1], ('Pineapple', 'same'): axs[1, 0]}
    first = {'Blackcurrant': 100, 'Apple': 100, 'Pineapple': 40, 'Orange': 30}
    for juice, c, kind, sess, cid, ref, f in cases:
        wl, b = read_spec(f) if f else (wl11, b11[f'{c:g}% {juice} Juice'].values)
        A, Af, _ = frame_A(sess, cid, ref); sd = pd.DataFrame(Af).std(ddof=1).to_numpy()
        eff = np.array([bench_band(wl, b, x) for x in W]); avg = np.array([bench_band(wl, b, x, False) for x in W])
        m = SHAPE & np.isfinite(A) & np.isfinite(eff) & (eff > 0.1) & (A > 0.1)
        rows += [dict(sample=kind, juice=juice, conc=c, nm=int(W[i]), bench_band_mean=avg[i], predicted=eff[i], measured=A[i],
                      ratio=A[i]/eff[i] if m[i] else np.nan) for i in np.flatnonzero(SHAPE)]
        hi = c == first[juice]; ax = panel.get((juice, kind)); k = col[juice]
        if ax is not None:
            ax.plot(wl, np.where(b >= 2.999, np.nan, b), '-', color=k, lw=1.2, alpha=0.9 if hi else 0.55)
            ax.plot(W[SHAPE], eff[SHAPE], '_', color=INK, ms=9, mew=1.6, zorder=3)
            ax.errorbar(W[SHAPE], A[SHAPE], yerr=sd[SHAPE], fmt='o', color=k, ms=4.2, mfc=k if hi else 'white', capsize=1.5, elinewidth=0.7, zorder=4)
        axs[1, 1].plot(W[m], A[m]/eff[m], '-' if kind == 'same' else '--', marker='o' if kind == 'same' else '^', color=k, ms=3.8, lw=1.0,
                       mfc=k if hi and kind == 'same' else 'white')
    for ax, t, top, note in [(axs[0, 0], '(a) Blackcurrant, 100 and 50 %, matched', 1.4, None),
                             (axs[0, 1], '(b) Apple, 100 and 50 %, separate samples', 0.8, None),
                             (axs[1, 0], '(c) Stirred pineapple, 40 and 10 %, matched', 3.1, 1)]:
        ax.set(xlim=(400, 720), ylim=(0, top), ylabel='Absorbance $A$'); ax.set_title(t, loc='left')
        if note: ax.axhline(3, color=INK2, lw=0.6, ls=':'); ax.text(715, 2.96, 'benchtop display limit', fontsize=7.5, color=INK2, va='top', ha='right')
    ax = axs[1, 1]; ax.axhspan(0.95, 1.05, color=GRID, lw=0); ax.axhline(1, color=INK2, lw=0.8)
    ax.set(yscale='log', ylim=(0.38, 1.7), xlim=(415, 700), ylabel='Measured / predicted'); ax.set_title('(d) Measured / predicted absorbance', loc='left')
    ax.set_yticks([0.4, 0.5, 0.7, 1, 1.5]); ax.set_yticklabels(['0.4', '0.5', '0.7', '1', '1.5']); ax.minorticks_off()
    for t, x, y in [('apple', 428, 1.26), ('blackcurrant', 612, 1.30), ('orange', 620, 0.585), ('pineapple', 560, 0.405)]:
        ax.text(x, y, t, fontsize=7.5, color=INK)
    for ax in axs[1]: ax.set_xlabel('Wavelength (nm)')
    from matplotlib.lines import Line2D
    H = [Line2D([], [], color=INK2, lw=1.2), Line2D([], [], ls='', marker='_', color=INK, ms=9, mew=1.6),
         Line2D([], [], ls='', marker='o', color=INK2, ms=4.2), Line2D([], [], ls='', marker='o', color=INK2, mfc='white', ms=4.2),
         Line2D([], [], color=INK2, lw=1.0, ls='--', marker='^', mfc='white', ms=3.8)]
    fig.legend(H, ['benchtop', 'predicted from band width', 'AS7343, higher conc.', 'AS7343, lower conc.', 'other sample (ratio)'],
               loc='upper center', ncol=5, fontsize=7.5, bbox_to_anchor=(0.5, 1.01), handlelength=1.5, columnspacing=1.1)
    fig.tight_layout(w_pad=0.8, h_pad=0.8, rect=(0, 0, 1, 0.95))
    save(fig, 'fig_benchtop_comparison')
    d = pd.DataFrame(rows); d.to_csv(VAL/'benchtop_bandwidth.csv', index=False, float_format='%.4g')
    return d


# =====================================================================================================
# Fig 9: settling: A(settled)/A(stirred) per band, and the reading of settled vs stirred samples
# =====================================================================================================
def fig_settling():
    import independent_test as test
    from matplotlib.lines import Line2D
    flags = M.load_flags()
    fig, axs = plt.subplots(1, 2, figsize=(6.35, 3.2))
    ax = axs[0]
    # same-day pairs, 12-08 (~10-60 min settled): 141216 settled_confirmed vs 143554 stirred
    S, T = '20261208_141216_941793', '20261208_143554_552871'
    pairs_1208 = [('C0007', 'C0006', 50), ('C0008', 'C0005', 40), ('C0009', 'C0004', 30), ('C0010', 'C0003', 20)]
    for i, (a, b, c) in enumerate(pairs_1208):
        A1, _, _ = frame_A(S, a, M.REF_1208); A2, _, _ = frame_A(T, b, M.REF_1208)
        m = SHAPE & np.isfinite(A1) & np.isfinite(A2)
        ax.plot(W[m], A1[m]/A2[m], '--o', color=C2, ms=2.5, lw=0.9, mfc='white', alpha=0.9)
    # 2 days, same-day pairs of the 12-10 blind test (one reference for both)
    X = '20261210_110527_208346'
    for a, b, col in [('C0001', 'C0002', C2), ('C0003', 'C0004', C3)]:
        A1, _, _ = frame_A(X, a, M.REF_1204); A2, _, _ = frame_A(X, b, M.REF_1204)
        m = SHAPE & np.isfinite(A1) & np.isfinite(A2)
        ax.plot(W[m], A1[m]/A2[m], '-', color=col, lw=0.9)
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set(xlabel='Wavelength (nm)', ylabel='$A_\\mathrm{settled}/A_\\mathrm{stirred}$', ylim=(0.35, 1.03), xlim=(415, 700))
    # right: device reading (stored blank) vs truth
    ax = axs[1]
    rows = []
    for (sess, cid), f in flags.items():
        if f['flag'] != 'settled_2days' and not (sess == X and f['flag'] == 'settled_confirmed'): continue
        x = M.frames(sess, cid); lab = str(x.juice.iloc[0])
        juice = ('Pineapple' if 'Pineapple' in f['note'][:20] else 'Orange') if lab == 'Test' else {'O': 'Orange', 'P': 'Pineapple'}.get(lab, lab)
        p, _ = run_capture(sess, cid, M.REF_FIXED)
        rows.append(dict(juice=juice, conc=float(f['concentration_pct']), type=M.TYPE_STATUS[p['type_status']],
                         pred=CLASS_NAMES[p['cls']] if p['cls'] >= 0 else '-', conc_pred=p['conc'], state='settled'))
    st = pd.DataFrame(rows)
    stirred = CAPS[CAPS.cls.isin(['Pineapple (turbid)', 'Orange (turbid)'])]
    for juice, col in [('Pineapple', C2), ('Orange', C3)]:
        g = stirred[stirred.juice == juice]
        ax.plot(g.conc, g.conc_pred, 'o', color=col, ms=3.8, alpha=.84)
        h = st[(st.juice == juice) & st.conc_pred.notna()]
        for state, marker in [('turbid', 'o'), ('clear', '^')]:
            group = h[h.pred.str.contains(state)]
            ax.plot(group.conc, group.conc_pred, marker, color=col, ms=4.6 if marker=='^' else 3.8,
                    mfc='white', alpha=.84)
    ax.plot([0, 105], [0, 105], '-', color=INK2, lw=.8)
    ax.set(xlim=(0, 105), ylim=(0,108), xlabel='Prepared concentration (%)',
           ylabel='Estimated concentration (%)', yticks=range(0,101,20))
    for u,v in test.pairs(test.predict_all()):
        before, after = [M.capture(test.SESSION, x.name, M.REF_FIXED)['A'][SHAPE] for x in (u,v)]
        col = C2 if u.juice=='Pineapple' else C3
        axs[0].plot(W[SHAPE], before/after, color=col, lw=.85, alpha=.9)
        # Display offsets only, including the repeated 30% pineapple.
        dx = {'C0014':-3.6, 'C0016':-.5}.get(u.name, -2 if u.juice=='Pineapple' else 2)
        z = u.conc + dx
        if np.isfinite(v.conc_pred):
            ax.plot(z, v.conc_pred, 'o', color=col, ms=4, mec='white', mew=.35, zorder=4)
        else:
            ax.annotate('No stirred result',(z,u.conc_pred),xytext=(71,18),fontsize=7,
                        arrowprops=dict(arrowstyle='-',lw=.6,color=INK2))
        ax.plot(z,u.conc_pred,'o' if u.state_turbid else '^',color=col,ms=4,mfc='white',mew=.9,zorder=4)
    fig.subplots_adjust(left=.084,right=.98,top=.84,bottom=.31,wspace=.34)
    def key(mk='',c=INK2,ls='',fill=False):
        return Line2D([],[],color=c,marker=mk,ms=4,ls=ls,lw=1,mfc=c if fill else 'white')
    fig.legend([key(ls='-',c=C2),key(ls='-',c=C3)],['Pineapple','Orange'],ncol=2,loc='upper center',fontsize=8.5)
    axs[0].legend([key('o',ls='--'),key(ls='-')],['<1 hour','2 days'],loc='lower left',fontsize=8,ncol=2)
    ax.legend([key('o',fill=True),key('o'),key('^'),key(ls='-')],
              ['Stirred','Settled, predicted turbid','Settled, predicted clear','Ideal response'],
              loc='upper left',fontsize=7.2,labelspacing=.17,borderaxespad=.12,handlelength=1.25,handletextpad=.45)
    for panel,title in zip(axs,['(a)  Absorbance ratios','(b)  Concentration estimates']):
        panel.text(.5,-.32,title,ha='center',va='top',transform=panel.transAxes,fontsize=9)
    save(fig, 'fig_settling')
    return st


# =====================================================================================================
# Fig 8a: blank (water) level against the stored blank: across days and between insertions of one cuvette
# =====================================================================================================
def fig_blank_offsets():
    d0, w0 = ref_frames(M.REF_FIXED)
    D = d0.mean(0); r0 = w0.mean(0) - D
    waters = [('11-27', '20261127_130110_697602', 'C0002'), ('12-01', '20261201_134502_409323', 'C0002'),
              ('12-01', '20261201_134502_409323', 'C0003'), ('12-01', '20261201_135312_766244', 'C0002'),
              ('12-02', '20261202_111703_892421', 'C0002'), ('12-02', '20261202_113420_164413', 'C0003'),
              ('12-02', '20261202_123043_716219', 'C0003'), ('12-04', '20261204_143212_082338', 'C0004'),
              ('12-08', '20261208_121907_488964', 'C0001'), ('12-08', '20261208_122809_469154', 'C0001'),
              ('12-10', '20261210_115109_543171', 'C0001'), ('12-10', '20261210_115109_543171', 'C0012'),
              ('12-10', '20261210_120828_416061', 'C0001')]
    rows = []
    for day, sess, cid in waters:
        x = M.frames(sess, cid)
        if int(x.gain.iloc[0]) != M.GAIN or int(x.atime.iloc[0]) != M.ATIME: continue
        # The 13:45 session on 1 December had inverted LED levels (README).
        if sess == '20261201_134502_409323':
            continue
        transmission = (x[M.RAW].values.astype(float).mean(0) - D)/r0
        if not np.all(transmission[SHAPE] > 0):
            raise ValueError(f'Invalid water reference {sess} {cid}')
        a = -np.log10(np.where(transmission > 0, transmission, np.nan))
        rows.append(dict(src='bench', day=day, t=str(x.timestamp.iloc[0])[11:16], off=float(np.nanmean(a[SHAPE])),
                         spread=float(np.nanmax(a[SHAPE]) - np.nanmin(a[SHAPE])), excluded=sess.startswith('20261210_115109')))
    ph = pd.read_csv(HERE/'data'/'phone'/'juicespec_results_2026-12-10-13-05-26.csv')
    ph = ph[ph.phone_time.str.startswith('2026-12-10')]
    fr = pd.read_csv(HERE/'data'/'phone'/'juicespec_frames_2026-12-10-13-05-45.csv')
    fr = fr[fr.phone_time.str.startswith('2026-12-10')]
    notes = {'12:31:58': 'empty cuvette', '12:31:13': 'empty holder'}
    for (t, seq), g in fr.groupby(['phone_time', 'seq']):
        res = g.device_result.iloc[0]; hhmm = t[11:19]
        kind = notes.get(hhmm, 'water' if g.kind.iloc[0] == 'water_check' else None)
        if kind is None: continue
        a = -np.log10((g[M.RAW].values.astype(float).mean(0) - D)/r0)
        rows.append(dict(src='device', day='12-10', t=hhmm[:5], off=float(np.nanmean(a[SHAPE])),
                         spread=float(np.nanmax(a[SHAPE]) - np.nanmin(a[SHAPE])), kind=kind, excluded=False))
    df = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(3.05, 2.8))
    days = list(dict.fromkeys(df.day))          # five measurement days, shown as 1 to 5
    xpos = {d: i for i, d in enumerate(days)}
    b = df[df.src == 'bench']
    for ex, mfc, lab in [(False, C1, 'water, one per session'), (True, 'white', 'water, suspected bubble')]:
        g = b[b.excluded == ex]
        ax.plot([xpos[d] - 0.12 for d in g.day], g.off, 'o', color=C1, mfc=mfc, ms=4.5, label=lab)
    dv = df[df.src == 'device']
    for kind, mk, col, lab in [('water', 's', C2, 'one water cuvette, re-inserted'),
                               ('empty cuvette', 'x', INK, 'empty cuvette'), ('empty holder', '+', INK, 'empty holder')]:
        g = dv[dv.get('kind') == kind]
        ax.plot([xpos[d] + 0.15 + 0.035*i for i, d in enumerate(g.day)], g.off, mk, color=col, ms=4.5 if mk == 's' else 5.5, mew=1.2, label=lab)
    ax.axhspan(-0.014, 0.014, color=GRID, lw=0, zorder=0)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(range(len(days))); ax.set_xticklabels(range(1, len(days)+1))
    ax.set(ylabel='Mean $A$ against the stored blank', xlabel='Measurement day', ylim=(-0.065, 0.1))
    ax.legend(fontsize=7.5, loc='upper left', handlelength=1, labelspacing=0.25, borderaxespad=0.1)
    save(fig, 'fig_blank_offsets')
    return df


# =====================================================================================================
# Fig 8b: repeatability and sensitivity to the blank for two sets of five refills
# =====================================================================================================
def conc_of(A, name):
    return M.quantify(A, CLASS_NAMES.index(name), MODEL)['conc']


def fig_error_budget():
    R = '20261210_115109_543171'
    cases = [('Blackcurrant 50 %, clear', 'Blackcurrant (clear)', [f'C{i:04d}' for i in range(7, 12)]),
             ('Pineapple 40 %, stirred', 'Pineapple (turbid)', [f'C{i:04d}' for i in range(2, 7)])]
    res = {}
    for lab, name, cids in cases:
        means, frame_sd = [], []
        for cid in cids:
            A, Af, good = frame_A(R, cid, M.REF_FIXED)
            means.append(A)
            frame_sd.append(np.std([conc_of(np.where(good, a, np.nan), name) for a in Af], ddof=1))
        Am = np.nanmean(means, 0)
        stored = np.array([conc_of(a, name) for a in means])
        # Reprocess the same five captures with the measured 8 December reference.
        alternative = np.array([conc_of(frame_A(R, cid, M.REF_1208)[0], name) for cid in cids])
        # Local slope of the fitted concentration curve for a common shift in all bands.
        h = 1e-4
        slope = (conc_of(Am + h, name) - conc_of(Am - h, name)) / (2 * h)
        res[lab] = {
            'Within-capture SD': float(np.mean(frame_sd)),
            'Between-refill SD': float(stored.std(ddof=1)),
            'Simulated offset': float(abs(conc_of(Am + .04, name) - conc_of(Am - .04, name))/2),
            'Alternative blank': float(np.mean(alternative - stored)),
            'Local slope (points per A)': float(slope),
            'Linear prediction for +0.043 A': float(slope * .043),
        }
    fig, axes = plt.subplots(2, 1, figsize=(3.65, 2.95), sharex=True,
                             gridspec_kw={'hspace': .55})
    labels = list(next(iter(res.values())))[:4]
    for i, (ax, title) in enumerate(zip(axes, ['Repeatability', 'Sensitivity to the water reference'])):
        group = labels[2*i:2*i+2]
        ax.set_title(title, loc='left', fontsize=8.7, fontweight='bold', pad=4)
        ax.set_xlim(0, 5.65)
        ax.set_xticks(range(6))
        ax.set_ylim(1.5, -.5)
        ax.set_yticks([0,1], group, fontsize=8.1)
        ax.grid(axis='y', visible=False)
        ax.tick_params(axis='y', length=0)
        for k, (lab, colour) in enumerate(zip(res, (C1, C2))):
            values = [res[lab][key] for key in group]
            y = np.arange(2) + (k-.5)*.37
            ax.barh(y, values, height=.31, color=colour, label=lab)
            for pos, val in zip(y, values):
                ax.text(val+.09, pos, f'{val:.2f}' if val<.1 else f'{val:.1f}',
                        va='center', fontsize=8, color=INK)
    axes[0].tick_params(axis='x', length=0)
    axes[0].legend(fontsize=8.1, loc='lower center', bbox_to_anchor=(.31,1.25),
                   ncol=2, columnspacing=1.15, handlelength=1.1)
    axes[1].set_xlabel('Concentration (percentage points)')
    save(fig, 'fig_error_budget')
    return res


# =====================================================================================================
# Fig 10: freshness extension: change of each sample against the fresh, stirred reference of the same product
# =====================================================================================================
W10 = ('20261210_120828_416061', 'R_DARK', 'C0001')     # clean water of the same day (each day on its own water)


def shape_cmp(a, r):
    """Scale k (least squares a = k r) and spectral angle (deg) on the shape bands with 0.03 < A < 2."""
    m = SHAPE & np.isfinite(a) & np.isfinite(r) & (a < 2) & (r < 2) & (r > 0.03)
    if m.sum() < 5: return np.nan, np.nan
    k = float(np.dot(a[m], r[m])/np.dot(r[m], r[m]))
    cos = np.dot(a[m], r[m])/np.linalg.norm(a[m])/np.linalg.norm(r[m])
    return k, float(np.degrees(np.arccos(min(1.0, cos))))


def fig_freshness():
    import itertools
    capA = lambda s, c, r: M.capture(s, c, r)['A']
    T, N, S = '20261208_143554_552871', '20261204_143212_082338', '20261208_141216_941793'
    ref = {'Orange': {10: 'C0010', 20: 'C0014', 30: 'C0012', 40: 'C0013', 60: 'C0015', 70: 'C0016', 80: 'C0017', 90: 'C0018'},
           'Pineapple': {10: 'C0002', 20: 'C0003', 30: 'C0004', 40: 'C0005', 50: 'C0006', 60: 'C0001', 70: 'C0008', 80: 'C0009'}}
    rows = []
    def add(juice, cond, c, a, r):
        k, g = shape_cmp(a, r)
        if np.isfinite(k): rows.append(dict(juice=juice, cond=cond, conc=c, k=k, angle=g))
    for i, c in zip(range(16, 26), range(100, 0, -10)):                       # 12-04 orange
        if c in ref['Orange']: add('Orange', 'measured 4 days earlier', c, capA(N, f'C{i:04d}', M.REF_1204), capA(T, ref['Orange'][c], M.REF_1208))
    for s in M.load_training():                                              # 12-04 pineapple
        if s['cls'] == ('Pineapple', 'clear') and int(s['conc']) in ref['Pineapple']:
            add('Pineapple', 'measured 4 days earlier', s['conc'], s['A'], capA(T, ref['Pineapple'][int(s['conc'])], M.REF_1208))
    B = '20261208_122809_469154'; ref_bc = {100: 'C0002', 90: 'C0006', 80: 'C0003', 70: 'C0004', 60: 'C0005', 50: 'C0007'}
    for (sess, cid), f in M.load_flags().items():                             # same tubes two days later
        if not sess.startswith('20261210') or f['flag'] not in ('ok_stirred', 'settled_2days', 'settled_confirmed', 'not_affected_clear'): continue
        x = M.frames(sess, cid); lab = str(x.juice.iloc[0]); c = int(float(f['concentration_pct']))
        juice = ('Pineapple' if 'Pineapple' in f['note'][:20] else 'Orange') if lab == 'Test' else {'O': 'Orange', 'P': 'Pineapple', 'BC': 'Blackcurrant'}.get(lab, lab)
        if juice == 'Blackcurrant':
            add(juice, '+2 days, stirred / clear', c, capA(sess, cid, W10), capA(B, ref_bc[c], M.REF_1208)); continue
        if c not in ref[juice]: continue
        cond = '+2 days, stirred / clear' if f['flag'] == 'ok_stirred' else '+2 days, not stirred'
        add(juice, cond, c, capA(sess, cid, W10), capA(T, ref[juice][c], M.REF_1208))
    for a, b, c in [('C0007', 'C0006', 50), ('C0008', 'C0005', 40), ('C0009', 'C0004', 30), ('C0010', 'C0003', 20)]:
        add('Pineapple', 'same day, settled < 1 h', c, capA(S, a, M.REF_1208), capA(T, b, M.REF_1208))
    for a, c in [('C0009', 20), ('C0010', 10), ('C0004', 70), ('C0005', 60)]:
        add('Orange', 'same day, settled < 1 h', c, capA('20261208_132400_060899', a, M.REF_1208), capA(T, ref['Orange'][c], M.REF_1208))
    R = '20261210_115109_543171'
    rep = {'Pineapple': [capA(R, f'C{i:04d}', W10) for i in range(2, 7)], 'Blackcurrant': [capA(R, f'C{i:04d}', W10) for i in range(7, 12)]}
    base = {j: max(shape_cmp(a, b)[1] for a, b in itertools.combinations(v, 2)) for j, v in rep.items()}
    df = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    ax.axhspan(0, base['Pineapple'], color=GRID, lw=0, zorder=0)
    ax.text(0.31, base['Pineapple']/2, f"largest difference between refills (pineapple {base['Pineapple']:.1f}°)",
            fontsize=8, color=INK2, va='center')
    jc = {'Blackcurrant': C1, 'Pineapple': C2, 'Orange': C3}
    mk = {'+2 days, stirred / clear': ('o', True), '+2 days, not stirred': ('o', False),
          'same day, settled < 1 h': ('^', False), 'measured 4 days earlier': ('s', True)}
    for (j, cond), g in df.groupby(['juice', 'cond']):
        m, filled = mk[cond]; gg = g[(g.k > 0.3) & (g.angle < 8)]
        ax.plot(gg.k, gg.angle, m, color=jc[j], mfc=jc[j] if filled else 'white', ms=4.5 if m != '^' else 5, mew=1.1, zorder=3)
    off = df[(df.k <= 0.3) | (df.angle >= 8)]
    if len(off):
        ax.annotate(f'off scale: pineapple, 4 days earlier, $k$ {off.k.min():.2f}–{off.k.max():.2f}, {off.angle.min():.0f}–{off.angle.max():.0f}°',
                    xy=(0.3, 7.6), xytext=(0.325, 7.3), fontsize=8, color=INK, arrowprops=dict(arrowstyle='->', color=INK2, lw=0.6))
    from matplotlib.lines import Line2D
    H = [Line2D([], [], ls='', marker='o', color=c, ms=4.5) for c in jc.values()] + \
        [Line2D([], [], ls='', marker=mk[c][0], color=INK, mfc=INK if mk[c][1] else 'white', ms=4.5) for c in mk]
    ax.legend(H, list(jc) + list(mk), fontsize=8.5, loc='center left', bbox_to_anchor=(1.0, 0.5), ncol=1, handlelength=1, labelspacing=0.5)
    ax.axvline(1, color=INK2, lw=0.8)
    ax.set(xlim=(0.3, 1.1), ylim=(0, 8.2), xlabel='Scale $k$ relative to the fresh stirred sample', ylabel='Change of shape (spectral angle, °)')
    save(fig, 'fig_freshness')
    # rotation that a uniform blank offset of +/-0.04 alone would cause, for comparison with the changes after two days
    offset = {}
    for name, s, c in [('Pineapple 40%', T, ref['Pineapple'][40]), ('Pineapple 70%', T, ref['Pineapple'][70]),
                       ('Orange 40%', T, ref['Orange'][40]), ('Blackcurrant 50%', B, ref_bc[50])]:
        a = capA(s, c, M.REF_1208); offset[name] = [shape_cmp(a + d, a)[1] for d in (-0.04, 0.04)]
    return df, base, offset


def main():
    train = M.load_training()
    info = {}
    info['reference'] = fig_reference()
    fig_shapes(train)
    fig_calibration(train)
    fig_confusion(); fig_robustness()
    fig_concentration(pd.read_csv(VAL/'repeat_captures.csv'))
    info['bench'] = fig_benchtop().round(3).to_dict('records')
    info['settled'] = fig_settling().round(2).to_dict('records')
    info['blank'] = fig_blank_offsets().round(4).to_dict('records')
    info['error_budget'] = fig_error_budget()
    fr, base, offset = fig_freshness()
    info['freshness_angle_of_blank_offset_0.04'] = offset
    info['freshness'] = fr.round(3).to_dict('records'); info['freshness_repour_max_angle'] = base
    # Store absent observations as JSON null, including unpaired benchtop ratios.
    info = json.loads(json.dumps(info, default=float), parse_constant=lambda _: None)
    (OUT/'figure_numbers.json').write_text(json.dumps(info, indent=1, allow_nan=False))
    print('wrote', OUT/'figure_numbers.json')


if __name__ == '__main__':
    main()
