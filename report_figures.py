"""Figures for the coursework report (model 0xEB03E674, firmware V2.4.1).

Every figure is drawn from data on disk: data/*/frames.csv, data/capture_flags.csv, SPEC/*.TXT and SPEC/Benchtop_20261211_spectra.csv (benchtop),
data/phone_20261210/ (standalone phone exports) and analysis_results/onboard_model_20261210/ (leave-one-out
written by onboard_model.py). Measured points are always drawn; lines between band centres are guides only
(the AS7343 has 12 bands, interpolation adds no spectral resolution).

Usage:  py -3.10 report_figures.py        -> report/figures/fig_*.pdf and .png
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

HERE = Path(__file__).resolve().parent
OUT = HERE/'report'/'figures'
OUT.mkdir(parents=True, exist_ok=True)
MODEL = json.load(open(HERE/'AS7343_Standalone'/'model.json'))
assert MODEL['model_id'] == 0xEB03E674, hex(MODEL['model_id'])
LOO = pd.read_csv(HERE/'analysis_results'/'onboard_model_20261210'/'type_and_conc_loo.csv')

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
# Fig 1: the stored blank (water reference) per band, with the dark level: what the optics deliver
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
    ax.text(860, M.LIMIT*0.93, 'saturation limit (0.95 full scale)', ha='right', va='top', fontsize=7, color=INK2)
    ax.set(xlabel='Band centre wavelength (nm)', ylabel='Water signal $W-D$ (counts)', yscale='log',
           ylim=(5, 1.2e5), xlim=(395, 870))
    for nm, s, n in zip(W, sig, noise):
        if nm in (405, 745, 855): ax.annotate(f'{s:.0f}', (nm, s), textcoords='offset points', xytext=(0, -10), ha='center', fontsize=6.5, color=INK2)
    ax.legend(loc='upper right', bbox_to_anchor=(1, 0.86), ncol=1, fontsize=7)
    t_int = (M.ATIME+1)*(M.ASTEP+1)*2.78e-3
    ax.set_title(f'Stored blank: white LED through water, gain {M.GAIN}x, {t_int:.0f} ms', loc='left')
    save(fig, 'fig_reference_spectrum')
    return dict(sig=sig.round(0).tolist(), dark_noise=noise.round(2).tolist())


# =====================================================================================================
# Fig 2: absorbance shapes of the six classes (training spectra normalised to unit length) + 475/550 ratio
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
                    mfc='white' if st == 'turbid' else STATE_COL[st], label=f'{st} (n={len(ss)})')
        ax.set_title(j, loc='left'); ax.set_xticks([450, 550, 650]); ax.set_xlim(415, 700)
        ax.set_xlabel('Wavelength (nm)')
        if k == 0: ax.set_ylabel('Normalised absorbance $A/\\|A\\|$')
        else: plt.setp(ax.get_yticklabels(), visible=False)
        ax.legend(loc='upper right', fontsize=6.5, handlelength=1.2)
        ax.set_ylim(0, 0.75)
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
        ax.text(si+0.36, thr[si], f'{thr[si]:.2f}', va='center', fontsize=6.5, color=INK2)
    ax.set_xticks([0, 1]); ax.set_xticklabels(['clear', 'turbid']); ax.set_xlim(-0.5, 1.65)
    ax.set_ylabel('$A_{475}/A_{550}$'); ax.set_title('Pineapple vs orange', loc='left')
    ax.legend(loc='upper right', fontsize=6.5, handlelength=1)
    save(fig, 'fig_class_shapes')


# =====================================================================================================
# Fig 3: calibration data A(c) at one band per class, with frame-to-frame SD and the inverse calibration curve
# =====================================================================================================
CAL_SHOW = {'Apple (clear)': 450, 'Pineapple (clear)': 450, 'Orange (clear)': 515, 'Blackcurrant (clear)': 515,
            'Pineapple (turbid)': 550, 'Orange (turbid)': 600}


def fig_calibration(train):
    fig, axs = plt.subplots(2, 3, figsize=(FULL, 3.9), sharex=True)
    for ax, name in zip(axs.flat, CAL_SHOW):
        k = CLASS_NAMES.index(name); nm = CAL_SHOW[name]; ch = M.WL.index(nm)
        st = 'turbid' if 'turbid' in name else 'clear'; col = STATE_COL[st]
        ss = [s for s in train if M.class_name(s['cls']) == name]
        for s in ss:
            sess, cid = s['spec'].split(':')
            A, Af, good = frame_A(sess, cid, s['ref'])
            a = A[ch]; sd = np.nanstd(Af[:, ch], ddof=1)
            if not np.isfinite(a): continue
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
            ax.text(0.03, 0.95, f'{nm} nm, {kind}', transform=ax.transAxes, va='top', fontsize=7, color=INK2)
        ax.axhline(M.A_FIT_MAX, color=INK2, lw=0.6, ls=':')
        ax.set_title(name, loc='left'); ax.set_xlim(0, 105)
        ax.set_ylim(bottom=0)
    for ax in axs[1]: ax.set_xlabel('Concentration (% of stock juice)')
    for ax in axs[:, 0]: ax.set_ylabel('Absorbance $A$')
    fig.tight_layout(h_pad=0.8, w_pad=0.6)
    save(fig, 'fig_calibration_A_vs_c')


# =====================================================================================================
# Fig 4: concentration accuracy: leave-one-out on the training set + independent 12-10 test (device blank)
# =====================================================================================================
def run_capture(sess, cid, ref):
    A = M.capture(sess, cid, ref)['A']
    return M.predict(A, MODEL), A


def test_1210(ref):
    """12-10 stirred / clear test captures (not used in training), with their truth from capture_flags.csv."""
    flags = M.load_flags(); out = []
    for (sess, cid), f in flags.items():
        if not sess.startswith('20261210') or f['flag'] not in ('ok_stirred', 'not_affected_clear'): continue
        x = M.frames(sess, cid); lab = str(x.juice.iloc[0])
        juice = ('Pineapple' if 'Pineapple' in f['note'][:20] else 'Orange') if lab == 'Test' else \
            {'O': 'Orange', 'P': 'Pineapple', 'BC': 'Blackcurrant', 'B': 'Blackcurrant'}.get(lab, M.LABELS.get(lab, lab))
        p, _ = run_capture(sess, cid, ref)
        out.append(dict(spec=f'{sess}:{cid}', juice=juice, conc=float(f['concentration_pct']), type=M.TYPE_STATUS[p['type_status']],
                        pred=CLASS_NAMES[p['cls']] if p['cls'] >= 0 else '-', conc_pred=p['conc'],
                        juice_ok=p['type_status'] == 0 and MODEL['juices'][p['juice']] == juice))
    return pd.DataFrame(out)


def fig_concentration(t10):
    fig, axs = plt.subplots(2, 3, figsize=(FULL, 4.0))
    lim = (0, 110)
    rmse = dict(zip(CLASS_NAMES, MODEL['conc_loo_rmse']))
    for ax, name in zip(axs.flat, CLASS_NAMES):
        st = 'turbid' if 'turbid' in name else 'clear'; col = STATE_COL[st]
        g = LOO[LOO.cls == name]
        r = rmse[name]
        xx = np.array(lim)
        ax.fill_between(xx, xx-r, xx+r, color=GRID, lw=0, zorder=1)
        ax.plot(xx, xx, '-', color=INK2, lw=0.8, zorder=2)
        ok = g.conc_true_class.notna()
        ax.plot(g.conc[ok], g.conc_true_class[ok], STATE_MK[st], color=col, ms=4, zorder=3, label='leave-one-out')
        n_na = int((~ok).sum())
        juice = name.split(' (')[0]
        tt = t10[(t10.juice == juice) & (t10.pred == name)]
        if len(tt):
            for c, gg in tt.groupby('conc'):
                v = gg.conc_pred.values
                ax.errorbar(c, v.mean(), yerr=v.std(ddof=1) if len(v) > 1 else None, fmt='^', ms=5, color=INK,
                            mfc='white', mew=1.1, capsize=2.5, zorder=4,
                            label='12-10 test (stored blank)' if c == tt.conc.min() else None)
                sd = v.std(ddof=1) if len(v) > 1 else np.nan
                ax.annotate(f'{v.mean():.1f}' + (f' ± {sd:.2f} (n={len(v)})' if sd < 0.1 else f' ± {sd:.1f} (n={len(v)})' if len(v) > 1 else ''),
                            (c, v.mean()), textcoords='offset points', xytext=(5, -9), fontsize=6.3, color=INK)
        ax.text(0.04, 0.95, f'LOO RMSE {r:.1f} points' + (f'\n{n_na} capture(s) too dark' if n_na else ''),
                transform=ax.transAxes, va='top', fontsize=7, color=INK)
        ax.set(xlim=lim, ylim=lim); ax.set_aspect('equal')
        ax.set_title(name, loc='left')
    for ax in axs[1]: ax.set_xlabel('True concentration (%)')
    for ax in axs[:, 0]: ax.set_ylabel('Predicted (%)')
    from matplotlib.lines import Line2D
    H = [Line2D([], [], ls='', marker='o', color=C1, ms=4), Line2D([], [], ls='', marker='s', color=C2, ms=4),
         Line2D([], [], ls='', marker='^', color=INK, mfc='white', ms=5)]
    fig.legend(H, ['leave-one-out, clear class', 'leave-one-out, turbid class', 'independent 12-10 test (stored blank)'],
               loc='upper center', ncol=3, bbox_to_anchor=(0.5, 1.03), fontsize=7)
    fig.tight_layout(h_pad=0.6, w_pad=0.4, rect=(0, 0, 1, 0.97))
    save(fig, 'fig_concentration_accuracy')


# =====================================================================================================
# Fig 5: confusion matrix (leave-one-out, with the device's reject threshold)
# =====================================================================================================
def fig_confusion():
    cols = CLASS_NAMES + ['dilute', 'rejected']
    mat = pd.DataFrame(0, index=CLASS_NAMES, columns=cols)
    for _, r in LOO.iterrows():
        if r.type_status in ('AMBIGUOUS', 'TOO_FEW_CHANNELS'): c = 'dilute'
        elif bool(r.rejected_at_threshold): c = 'rejected'
        else: c = r.predicted
        mat.loc[r.cls, c] += 1
    fig, ax = plt.subplots(figsize=(HALF+1.2, 2.6))
    cmap = LinearSegmentedColormap.from_list('b', ['#ffffff', '#cce3fd', '#84b9f3', '#257de0', '#0e3d7e'])
    v = mat.values
    ax.imshow(v, cmap=cmap, vmin=0, vmax=v.max(), aspect='auto')
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            if v[i, j]:
                ax.text(j, i, v[i, j], ha='center', va='center', fontsize=7.5,
                        color='white' if v[i, j] > 0.55*v.max() else INK, fontweight='bold' if CLASS_NAMES[i] == cols[j] else None)
    short = lambda s: s.replace(' (clear)', '\nclear').replace(' (turbid)', '\nturbid').replace('Blackcurrant', 'Blackc.')
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([short(c) for c in cols], fontsize=6.5)
    ax.set_yticks(range(len(CLASS_NAMES))); ax.set_yticklabels([c for c in CLASS_NAMES], fontsize=7)
    ax.set_xlabel('Predicted'); ax.set_ylabel('True class'); ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True); ax.set_yticks(np.arange(-.5, len(CLASS_NAMES)), minor=True)
    ax.grid(which='minor', color='white', lw=2); ax.tick_params(which='minor', length=0)
    n = len(LOO); diag = int(sum(mat.loc[c, c] for c in CLASS_NAMES))
    juice_ok = int(LOO.juice_ok.sum())
    ax.set_title(f'Leave-one-out, n = {n}: class correct {diag}, juice correct {juice_ok}', loc='left')
    save(fig, 'fig_confusion_loo')
    return mat


# =====================================================================================================
# Fig 6: AS7343 vs benchtop spectrophotometer: clear juice agrees, turbid juice does not (scattering)
# =====================================================================================================
def read_spec(f):
    L = (HERE/'SPEC'/f).read_text().splitlines(); i = L.index('nm,Abs')
    a = np.array([[float(x) for x in l.split(',')] for l in L[i+1:] if l.strip()])
    return a[:, 0], a[:, 1]


# AS7343 typical FWHM per channel (ams OSRAM datasheet DS001046 v6-00, Fig. 7), nm
FWHM = {405: 30, 425: 22, 450: 55, 475: 30, 515: 40, 550: 35, 555: 100, 600: 80, 640: 50, 690: 55, 745: 60, 855: 54}


def bench_band(wl, spec, c, fwhm=None):
    """Benchtop spectrum averaged with a Gaussian of the AS7343 channel's datasheet FWHM."""
    fwhm = fwhm or FWHM[int(c)]
    ok = spec < 2.999
    g = np.exp(-0.5*((wl-c)/(fwhm/2.355))**2)
    if (g*(~ok)).sum() > 0.05*g.sum() or c > 790: return np.nan
    return (spec[ok]*g[ok]).sum()/g[ok].sum()


BENCH_1211 = HERE/'SPEC'/'Benchtop_20261211_spectra.csv'    # other samples (read_iwbk.py), see SPEC/spec_notes.txt
C_APPLE = '#a87900'


def fig_benchtop():
    """AS7343 vs benchtop. Same bottles: 12-08 benchtop (SPEC/*.TXT) vs the 12-08 captures. Other samples: the 12-11
    benchtop set vs the AS7343 training captures at the same nominal concentration (apple 12-04; pineapple and orange
    10 % 12-08, stirred). Ratios only where both absorbances exceed 0.05."""
    P = '20261208_143554_552871'; B = '20261208_122809_469154'
    same = [('Blackcurrant', 100, B, 'C0002', 'Blackcurrant_100.TXT', C1, 'clear'),
            ('Blackcurrant', 50, B, 'C0007', 'Blackcurrant_050.TXT', C1, 'clear'),
            ('Pineapple', 40, P, 'C0005', 'Pineapple_040.TXT', C2, 'turbid'),
            ('Pineapple', 10, P, 'C0002', 'Pineapple_010.TXT', C2, 'turbid'),
            ('Orange', 30, P, 'C0012', 'Orange_030.TXT', C3, 'turbid'),
            ('Orange', 10, P, 'C0010', 'Orange_010.TXT', C3, 'turbid')]
    N, O = '20261204_143212_082338', '20261204_135859_053205'
    other = [('Apple', 100, O, 'C0001', M.REF_1204, C_APPLE, 'clear'), ('Apple', 50, N, 'C0011', M.REF_1204, C_APPLE, 'clear'),
             ('Pineapple', 10, P, 'C0002', M.REF_1208, C2, 'turbid'), ('Orange', 10, P, 'C0010', M.REF_1208, C3, 'turbid')]
    b11 = pd.read_csv(BENCH_1211, index_col=0); wl11 = b11.index.values.astype(float)
    fig, axs = plt.subplots(1, 4, figsize=(FULL, 2.5), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.15]))
    rows = []
    def ratio(A, bb):
        m = SHAPE & np.isfinite(A) & np.isfinite(bb) & (bb > 0.05) & (A > 0.05)
        return m, np.where(m, A/bb, np.nan)
    for juice, c, sess, cid, f, col, st in same:
        wl, b = read_spec(f)
        A, Af, good = frame_A(sess, cid, M.REF_1208)
        sd = np.nanstd(Af, 0, ddof=1)
        bb = np.array([bench_band(wl, b, x) for x in W])
        m, r = ratio(A, bb)
        rows.append(dict(set='same bottle 12-08', juice=juice, conc=c, **{f'r{w}': r[i] for i, w in enumerate(W)}))
        if juice != 'Orange':
            ax = axs[0] if juice == 'Blackcurrant' else axs[2]
            cap = b >= 2.999
            ax.plot(wl, np.where(cap, np.nan, b), '-', color=col, lw=1.1, alpha=0.9 if c in (100, 40) else 0.55,
                    label=f'bench {c} %')
            mm = SHAPE & np.isfinite(A)
            ax.errorbar(W[mm], A[mm], yerr=sd[mm], fmt=STATE_MK[st], color=col, ms=3.5, mfc='white' if c in (50, 10) else col,
                        capsize=1.5, elinewidth=0.7, label=f'AS7343 {c} %')
        axs[3].plot(W[m], r[m], '-' + ('o' if juice != 'Orange' else 'D'), color=col, ms=3, lw=0.9,
                    mfc='white' if c in (50, 10) else col)
    for juice, c, sess, cid, ref, col, st in other:
        b = b11[f'{c:g}% {juice} Juice'].values
        A, Af, good = frame_A(sess, cid, ref)
        sd = np.nanstd(Af, 0, ddof=1)
        bb = np.array([bench_band(wl11, b, x) for x in W])
        m, r = ratio(A, bb)
        rows.append(dict(set='other sample 12-11', juice=juice, conc=c, **{f'r{w}': r[i] for i, w in enumerate(W)}))
        if juice == 'Apple':
            axs[1].plot(wl11, b, '-', color=col, lw=1.1, alpha=0.9 if c == 100 else 0.55, label=f'bench {c} %')
            mm = SHAPE & np.isfinite(A)
            axs[1].errorbar(W[mm], A[mm], yerr=sd[mm], fmt='o', color=col, ms=3.5, mfc='white' if c == 50 else col,
                            capsize=1.5, elinewidth=0.7, label=f'AS7343 {c} %')
        axs[3].plot(W[m], r[m], '--^', color=col, ms=3.2, lw=0.9,
                    mfc='white' if c == 50 or juice != 'Apple' else col)
    axs[0].set(title='Blackcurrant, clear', xlabel='Wavelength (nm)', ylabel='Absorbance $A$', xlim=(400, 720), ylim=(0, 1.35))
    axs[1].set(title='Apple, clear', xlabel='Wavelength (nm)', xlim=(400, 720), ylim=(0, 0.7))
    axs[2].set(title='Pineapple, stirred, turbid', xlabel='Wavelength (nm)', xlim=(400, 720), ylim=(0, 3.05))
    axs[2].axhline(3, color=INK2, lw=0.6, ls=':'); axs[2].text(715, 2.93, 'benchtop display ceiling', fontsize=6, color=INK2, va='top', ha='right')
    axs[0].text(0.97, 0.97, '100 / 50 %\nsame bottle', transform=axs[0].transAxes, ha='right', va='top', fontsize=6, color=INK2)
    axs[1].text(0.97, 0.97, '100 / 50 %\nother bottle', transform=axs[1].transAxes, ha='right', va='top', fontsize=6, color=INK2)
    axs[2].text(0.97, 0.83, '40 / 10 %\nsame bottle', transform=axs[2].transAxes, ha='right', va='top', fontsize=6, color=INK2)
    ax = axs[3]
    ax.axhspan(0.95, 1.05, color=GRID, lw=0); ax.axhline(1, color=INK2, lw=0.8)
    ax.set(title='AS7343 / benchtop', xlabel='Wavelength (nm)', yscale='log', ylim=(0.3, 1.8), xlim=(415, 700))
    ax.set_yticks([0.3, 0.4, 0.5, 0.7, 1, 1.5]); ax.set_yticklabels(['0.3', '0.4', '0.5', '0.7', '1', '1.5'])
    ax.minorticks_off()
    for txt, x, y in [('apple', 420, 1.27), ('blackcurrant', 568, 1.52), ('orange', 420, 0.77), ('pineapple', 420, 0.36)]:
        ax.text(x, y, txt, color=INK, fontsize=6.3, va='bottom')
    from matplotlib.lines import Line2D
    H = [Line2D([], [], color=INK2, lw=1.1), Line2D([], [], ls='', marker='o', color=INK2, ms=3.5),
         Line2D([], [], ls='', marker='o', color=INK2, mfc='white', ms=3.5),
         Line2D([], [], color=INK2, lw=0.9, ls='--', marker='^', mfc='white', ms=3)]
    fig.legend(H, ['benchtop', 'AS7343, higher concentration (bars: frame SD)', 'AS7343, lower concentration',
                   'ratio, other sample (12-11 benchtop)'], loc='upper center', ncol=4, fontsize=6.3,
               bbox_to_anchor=(0.5, 1.0), handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(w_pad=0.5, rect=(0, 0, 1, 0.92))
    save(fig, 'fig_benchtop_comparison')
    return pd.DataFrame(rows)


# =====================================================================================================
# Fig 7: settling: A(settled)/A(stirred) per band, and the reading of settled vs stirred samples
# =====================================================================================================
def fig_settling(t10):
    flags = M.load_flags()
    fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.5), gridspec_kw=dict(width_ratios=[1, 1.1]))
    ax = axs[0]
    # same-day pairs, 12-08 (~10-60 min settled): 141216 settled_confirmed vs 143554 stirred
    S, T = '20261208_141216_941793', '20261208_143554_552871'
    pairs_1208 = [('C0007', 'C0006', 50), ('C0008', 'C0005', 40), ('C0009', 'C0004', 30), ('C0010', 'C0003', 20)]
    for i, (a, b, c) in enumerate(pairs_1208):
        A1, _, _ = frame_A(S, a, M.REF_1208); A2, _, _ = frame_A(T, b, M.REF_1208)
        m = SHAPE & np.isfinite(A1) & np.isfinite(A2)
        ax.plot(W[m], A1[m]/A2[m], '-o', color=C2, ms=3, lw=0.8, mfc='white', alpha=0.9,
                label='pineapple, settled < 1 h (12-08, 20-50 %)' if i == 0 else None)
    # 2 days, same-day pairs of the 12-10 blind test (one reference for both)
    X = '20261210_110527_208346'
    for a, b, lab, col, mk in [('C0001', 'C0002', 'pineapple 70 %, settled 2 days', C2, 's'),
                               ('C0003', 'C0004', 'orange 40 %, settled 2 days', C3, 'D')]:
        A1, _, _ = frame_A(X, a, M.REF_1204); A2, _, _ = frame_A(X, b, M.REF_1204)
        m = SHAPE & np.isfinite(A1) & np.isfinite(A2)
        ax.plot(W[m], A1[m]/A2[m], '-' + mk, color=col, ms=3.5, lw=1.2, label=lab)
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set(xlabel='Wavelength (nm)', ylabel='$A_\\mathrm{settled}/A_\\mathrm{stirred}$', ylim=(0.45, 1.02), xlim=(415, 700),
           title='Same tube, before and after stirring')
    ax.legend(fontsize=6.3, loc='lower left', bbox_to_anchor=(0, -0.02))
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
    stirred = LOO[LOO.cls.isin(['Pineapple (turbid)', 'Orange (turbid)'])]
    for juice, col, mk in [('Pineapple', C2, 's'), ('Orange', C3, 'D')]:
        g = stirred[stirred.juice == juice]
        ax.plot(g.conc, g.conc_pred, mk, color=col, ms=4, label=f'{juice.lower()} stirred (LOO)')
        tt = t10[(t10.juice == juice) & t10.spec.str.startswith('20261210_110527')]
        h = st[(st.juice == juice) & (st.type == 'OK') & st.conc_pred.notna()]
        ht = h[h.pred.str.contains('turbid')]; hc = h[h.pred.str.contains('clear')]
        ax.plot(ht.conc, ht.conc_pred, mk, color=col, ms=4, mfc='white', label=f'{juice.lower()} settled 2 days')
        if len(hc):
            ax.plot(hc.conc, hc.conc_pred, '^', color=col, ms=5, mfc='white', mew=1.1,
                    label=f'{juice.lower()} settled, classed "clear"')
    ax.plot([0, 105], [0, 105], '-', color=INK2, lw=0.8)
    ax.set(xlim=(0, 105), ylim=(0, 105), xlabel='True concentration (%)', ylabel='Device reading (%)',
           title='Reading if the user forgets to stir')
    ax.legend(fontsize=6.3, loc='upper left')
    fig.tight_layout(w_pad=1.2)
    save(fig, 'fig_settling')
    return st


# =====================================================================================================
# Fig 8: blank (water) level against the stored blank: across days and between insertions of one cuvette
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
        a = -np.log10((x[M.RAW].values.astype(float).mean(0) - D)/r0)
        rows.append(dict(src='bench', day=day, t=str(x.timestamp.iloc[0])[11:16], off=float(np.nanmean(a[SHAPE])),
                         spread=float(np.nanmax(a[SHAPE]) - np.nanmin(a[SHAPE])), excluded=sess.startswith('20261210_115109')))
    ph = pd.read_csv(HERE/'data'/'phone_20261210'/'juicespec_results_2026-12-10-13-05-26.csv')
    ph = ph[ph.phone_time.str.startswith('2026-12-10')]
    fr = pd.read_csv(HERE/'data'/'phone_20261210'/'juicespec_frames_2026-12-10-13-05-45.csv')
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
    fig, ax = plt.subplots(figsize=(HALF+0.6, 2.4))
    days = list(dict.fromkeys(df.day))
    xpos = {d: i for i, d in enumerate(days)}
    b = df[df.src == 'bench']
    for ex, mfc, lab in [(False, C1, 'benchtop rig (USB), water'), (True, 'white', 'excluded (suspected bubble)')]:
        g = b[b.excluded == ex]
        ax.plot([xpos[d] - 0.12 for d in g.day], g.off, 'o', color=C1, mfc=mfc, ms=4.5, label=lab)
    dv = df[df.src == 'device']
    for kind, mk, col, lab in [('water', 's', C2, 'standalone device, water re-inserted'),
                               ('empty cuvette', 'x', INK, 'empty cuvette'), ('empty holder', '+', INK, 'empty holder')]:
        g = dv[dv.get('kind') == kind]
        ax.plot([xpos[d] + 0.15 + 0.035*i for i, d in enumerate(g.day)], g.off, mk, color=col, ms=4.5 if mk == 's' else 5.5, mew=1.2, label=lab)
    ax.axhspan(-0.014, 0.014, color=GRID, lw=0, zorder=0)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(range(len(days))); ax.set_xticklabels(days)
    ax.set(ylabel='Mean $A$ of water vs stored blank', xlabel='Date (2026)', ylim=(-0.07, 0.085))
    ax.legend(fontsize=6.2, loc='upper left', ncol=2, columnspacing=0.8, handlelength=1)
    ax.set_title('Blank level (bands 425-690 nm)', loc='left')
    save(fig, 'fig_blank_offsets')
    return df


# =====================================================================================================
# Fig 9: error budget at 50 % / 40 %: concentration error from each source, for a clear and a turbid juice
# =====================================================================================================
def conc_of(A, name):
    return M.quantify(A, CLASS_NAMES.index(name), MODEL)['conc']


def fig_error_budget():
    R = '20261210_115109_543171'
    cases = [('Blackcurrant 50 % (clear)', 'Blackcurrant (clear)', [f'C{i:04d}' for i in range(7, 12)]),
             ('Pineapple 40 % (stirred)', 'Pineapple (turbid)', [f'C{i:04d}' for i in range(2, 7)])]
    rmse = dict(zip(CLASS_NAMES, MODEL['conc_loo_rmse']))
    res = {}
    for lab, name, cids in cases:
        means, frame_sd = [], []
        for cid in cids:
            A, Af, good = frame_A(R, cid, M.REF_FIXED)
            means.append(A)
            cf = [conc_of(np.where(good, a, np.nan), name) for a in Af]
            frame_sd.append(np.std(cf, ddof=1))
        cm = [conc_of(a, name) for a in means]
        Am = np.nanmean(means, 0)
        hi, lo = conc_of(Am + 0.04, name), conc_of(Am - 0.04, name)
        res[lab] = {'frame noise (within a capture)': float(np.mean(frame_sd)),
                    're-pour (5 refills, SD)': float(np.std(cm, ddof=1)),
                    'calibration (LOO RMSE)': rmse[name],
                    'blank orientation (±0.04 A)': float(abs(hi - lo)/2)}
    fig, ax = plt.subplots(figsize=(HALF+0.9, 2.1))
    srcs = list(next(iter(res.values())).keys())
    y = np.arange(len(srcs))
    for k, (lab, col) in enumerate(zip(res, (C1, C2))):
        v = [res[lab][s] for s in srcs]
        ax.barh(y + (k-0.5)*0.36, v, height=0.34, color=col, label=lab)
        for yy, vv in zip(y + (k-0.5)*0.36, v):
            ax.text(vv + 0.15, yy, f'{vv:.2f}' if vv < 0.1 else f'{vv:.1f}', va='center', fontsize=6.8, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(srcs); ax.invert_yaxis()
    ax.set_xlabel('Concentration error (percentage points)'); ax.grid(axis='y', visible=False)
    ax.set_xlim(0, max(max(r.values()) for r in res.values())*1.18)
    ax.legend(fontsize=6.5, loc='upper right')
    ax.set_title('Error sources (stored blank, 12-10)', loc='left')
    save(fig, 'fig_error_budget')
    return res


# =====================================================================================================
# Fig 10: freshness extension: change of each sample against the fresh, stirred reference of the same product
# =====================================================================================================
W10 = ('20261210_120828_416061', 'R_DARK', 'C0001')     # clean 12-10 water (each day on its own water)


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
    for i, c in zip(range(16, 26), range(100, 0, -10)):                       # 12-04 orange bottle
        if c in ref['Orange']: add('Orange', 'earlier bottle (12-04)', c, capA(N, f'C{i:04d}', M.REF_1204), capA(T, ref['Orange'][c], M.REF_1208))
    for s in M.load_training():                                              # 12-04 pineapple bottle
        if s['cls'] == ('Pineapple', 'clear') and int(s['conc']) in ref['Pineapple']:
            add('Pineapple', 'earlier bottle (12-04)', s['conc'], s['A'], capA(T, ref['Pineapple'][int(s['conc'])], M.REF_1208))
    B = '20261208_122809_469154'; ref_bc = {100: 'C0002', 90: 'C0006', 80: 'C0003', 70: 'C0004', 60: 'C0005', 50: 'C0007'}
    for ss, cc in [(N, f'C{i:04d}') for i in range(26, 31)] + [('20261204_160549_603792', 'C0001'), ('20261204_160549_603792', 'C0002'), (N, 'C0033')]:
        a = capA(ss, cc, M.REF_1204); c = float(M.frames(ss, cc).concentration_pct.iloc[0])/12*100
        near = min(ref_bc, key=lambda v: abs(v - c))
        add('Blackcurrant', 'earlier bottle (12-04)', round(c), a, capA(B, ref_bc[near], M.REF_1208)*c/near)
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
    fig, ax = plt.subplots(figsize=(HALF + 1.3, 2.9))
    ax.axhspan(0, base['Pineapple'], color=GRID, lw=0, zorder=0)
    ax.text(0.31, base['Pineapple']/2, f"re-pour spread (turbid pineapple, max {base['Pineapple']:.1f}°; clear blackcurrant {base['Blackcurrant']:.2f}°)",
            fontsize=6.3, color=INK2, va='center')
    jc = {'Blackcurrant': C1, 'Pineapple': C2, 'Orange': C3}
    mk = {'+2 days, stirred / clear': ('o', True), '+2 days, not stirred': ('o', False),
          'same day, settled < 1 h': ('^', False), 'earlier bottle (12-04)': ('s', True)}
    for (j, cond), g in df.groupby(['juice', 'cond']):
        m, filled = mk[cond]; gg = g[(g.k > 0.3) & (g.angle < 8)]
        ax.plot(gg.k, gg.angle, m, color=jc[j], mfc=jc[j] if filled else 'white', ms=4.5 if m != '^' else 5, mew=1.1, zorder=3)
    off = df[(df.k <= 0.3) | (df.angle >= 8)]
    if len(off):
        ax.annotate(f'12-04 pineapple bottle: k {off.k.min():.2f}–{off.k.max():.2f}, {off.angle.min():.0f}–{off.angle.max():.0f}° (off scale)',
                    xy=(0.3, 7.6), xytext=(0.34, 7.0), fontsize=6.3, color=INK, arrowprops=dict(arrowstyle='->', color=INK2, lw=0.6))
    from matplotlib.lines import Line2D
    H = [Line2D([], [], ls='', marker='o', color=c, ms=4.5) for c in jc.values()] + \
        [Line2D([], [], ls='', marker=mk[c][0], color=INK, mfc=INK if mk[c][1] else 'white', ms=4.5) for c in mk]
    ax.legend(H, list(jc) + list(mk), fontsize=6.2, loc='upper right', bbox_to_anchor=(1.0, 0.93), ncol=1, handlelength=1, labelspacing=0.35)
    ax.axvline(1, color=INK2, lw=0.8)
    ax.set(xlim=(0.3, 1.1), ylim=(0, 8), xlabel='Scale $k$ relative to the fresh stirred sample', ylabel='Shape change (spectral angle, °)')
    ax.set_title('Change from the fresh reference of the same product', loc='left')
    save(fig, 'fig_freshness')
    return df, base


def main():
    train = M.load_training()
    info = {}
    info['reference'] = fig_reference()
    fig_shapes(train)
    fig_calibration(train)
    t10 = test_1210(M.REF_FIXED)
    fig_concentration(t10)
    info['test_1210'] = t10.round(2).to_dict('records')
    info['confusion'] = fig_confusion().to_dict()
    info['bench_ratio'] = fig_benchtop().round(3).to_dict('records')
    info['settled'] = fig_settling(t10).round(2).to_dict('records')
    info['blank'] = fig_blank_offsets().round(4).to_dict('records')
    info['error_budget'] = fig_error_budget()
    fr, base = fig_freshness()
    info['freshness'] = fr.round(3).to_dict('records'); info['freshness_repour_max_angle'] = base
    (OUT/'figure_numbers.json').write_text(json.dumps(info, indent=1, default=float))
    print('wrote', OUT/'figure_numbers.json')


if __name__ == '__main__':
    main()
