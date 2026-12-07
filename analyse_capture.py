"""Analyse one sample capture from any session (no fixed paths).

Example:
  python analyse_capture.py --session 20261204_135259_028118 --capture C0001 \
      --compare 20261202_111703_892421:C0004

Uses the dark/water references named in the capture's reference_id, recomputes T/A from raw
counts (and checks them against the stored values), and writes to analysis_results/<session>/:
  <capture>_summary.csv          per-channel mean/SD, CV, drift, validity
  <capture>_colour_spectrum.png  colour-filled T and A (measured points + display interpolation)
  <capture>_compare.png          optional: A spectra vs other captures, absolute and normalised
Raw CSV files are only read, never modified.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
W = np.array([405,425,450,475,515,550,555,600,640,690,745,855])
RAW = [f'raw_{w}' for w in W]
CMAP = LinearSegmentedColormap.from_list('visible_and_NIR', [
    (0,'#6d26b5'),(.06,'#4930ed'),(.14,'#1267ff'),(.23,'#00c7cf'),(.32,'#4cd22f'),(.39,'#e7ed26'),
    (.48,'#ffa522'),(.59,'#f53d28'),(.69,'#8c2638'),(.80,'#6a6873'),(1,'#9ba4b5')])
DARK = dict(bg='#101722', ax='#151f2e', fg='#e8edf5', sub='#b7c3d3', note='#aab8ca')


def load_capture(session, cid):
    df = pd.read_csv(HERE/'data'/session/'frames.csv')
    s = df[df.capture_id == cid]
    if s.empty: raise SystemExit(f'{cid} not found in {session}')
    ref = str(s.reference_id.iloc[0])
    if '+' not in ref: raise SystemExit(f'{cid} has no complete dark+water reference ({ref!r})')
    dark_id, water_id = ref.split('+')
    return s, df[df.capture_id == dark_id], df[df.capture_id == water_id], ref


def calibrate(s, d, w):
    """Same formulas and provisional validity rule as collect.analyse()."""
    full = min(65535, (int(s.atime.iloc[0])+1)*(int(s.astep.iloc[0])+1)); limit = .95*full
    dm = d[RAW].mean().values; noise = np.maximum(d[RAW].std(ddof=1).values, 1)
    r = w[RAW].mean().values - dm; x = s[RAW].values.astype(float); sig = x - dm
    ok = (r > 5*noise) & (sig > 5*noise) & (x < limit) & (w[RAW].max().values < limit) & (d[RAW].max().values < limit)
    T = np.where(ok, sig/r, np.nan)
    return x, T, -np.log10(T), ok


def interpolate(x, y):
    """Monotonicity-preserving cubic Hermite (display only)."""
    h = np.diff(x); delta = np.diff(y)/h; slope = np.zeros(len(x))
    slope[0], slope[-1] = delta[0], delta[-1]
    for i in range(1, len(x)-1):
        if delta[i-1]*delta[i] > 0:
            a, b = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            slope[i] = (a+b)/(a/delta[i-1]+b/delta[i])
    xx = np.linspace(x[0], x[-1], 1200)
    k = np.clip(np.searchsorted(x, xx)-1, 0, len(x)-2); t = (xx-x[k])/h[k]
    yy = ((2*t**3-3*t**2+1)*y[k]+(t**3-2*t**2+t)*h[k]*slope[k]
          +(-2*t**3+3*t**2)*y[k+1]+(t**3-t**2)*h[k]*slope[k+1])
    return xx, yy


def colour_panel(ax, y, sd, good, label, top):
    ax.set_facecolor(DARK['ax'])
    ids = np.flatnonzero(good)
    for run in np.split(ids, np.flatnonzero(np.diff(ids) > 1)+1):
        if len(run) < 2: continue
        xx, yy = interpolate(W[run].astype(float), y[run])
        for j in range(len(xx)-1):
            ax.fill_between(xx[j:j+2], 0, yy[j:j+2], color=CMAP((xx[j]-405)/450), linewidth=0, alpha=.85)
        ax.plot(xx, yy, color='#f4f7fc', lw=1.6, label='Interpolated guide (not additional measurements)')
    ax.errorbar(W[good], y[good], yerr=sd[good], fmt='o', ms=6, mfc=DARK['bg'], mec='white', ecolor='white',
                capsize=3, zorder=5, label='Measured channels ± frame SD')
    if (~good).any():
        ax.plot(W[~good], np.full((~good).sum(), .04), 'x', color='#ff6b6b', ms=9, mew=2,
                transform=ax.get_xaxis_transform(), label='Invalid channel (no value)')
    ax.axvspan(720, 860, color='#bec8da', alpha=.07)
    ax.text(.985, .9, 'Weak-signal region:\nfew counts, interpret with care', ha='right', va='top',
            transform=ax.transAxes, color='#bbc5d5', fontsize=8.5)
    ax.set(ylabel=label, ylim=(0, top), xlim=(400, 860))
    ax.grid(alpha=.12, color='white'); ax.spines[['top', 'right']].set_visible(False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--session', required=True); p.add_argument('--capture', required=True)
    p.add_argument('--compare', nargs='*', default=[], help='other captures as SESSION:CAPTURE')
    a = p.parse_args()
    s, d, w, ref = load_capture(a.session, a.capture)
    x, T, A, ok = calibrate(s, d, w)
    stored = s[[f'T_{v}' for v in W]].values
    mismatch = np.nanmax(np.abs(T-stored)) if np.isfinite(stored).any() else float('nan')
    good = ok.all(0)
    meta = s.iloc[0]
    out = HERE/'analysis_results'/a.session; out.mkdir(parents=True, exist_ok=True)

    fr = np.arange(len(x))
    tab = pd.DataFrame({
        'wavelength_nm': W, 'raw_mean': x.mean(0), 'raw_sd': x.std(0, ddof=1),
        'raw_cv_pct': 100*x.std(0, ddof=1)/x.mean(0),
        'dark_mean': d[RAW].mean().values, 'water_mean': w[RAW].mean().values,
        'T_pct_mean': 100*np.nanmean(T, 0), 'T_pct_sd': 100*np.nanstd(T, 0, ddof=1),
        'A_mean': np.nanmean(A, 0), 'A_sd': np.nanstd(A, 0, ddof=1),
        'valid_frames': ok.sum(0), 'n_frames': len(x),
        'last5_vs_first5_pct': 100*(x[-5:].mean(0)/x[:5].mean(0)-1),
        'drift_pct_per_frame': [100*np.polyfit(fr, x[:, i], 1)[0]/x[:, i].mean() for i in range(len(W))],
    })
    tab.to_csv(out/f'{a.capture}_summary.csv', index=False, float_format='%.6g')
    print(f'{a.session} {a.capture} {meta.juice} {meta.sample_id} {meta.concentration_pct}% | refs {ref} | '
          f'max|T recomputed-stored| = {mismatch:.2g}')
    print(tab.round(4).to_string(index=False))

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': DARK['fg'],
                         'axes.labelcolor': DARK['fg'], 'xtick.color': DARK['sub'], 'ytick.color': DARK['sub'],
                         'axes.edgecolor': '#556074', 'savefig.facecolor': DARK['bg']})
    fig, axes = plt.subplots(2, 1, figsize=(12, 8.4), sharex=True, facecolor=DARK['bg'])
    Tm, Ts = 100*np.nanmean(T, 0), 100*np.nanstd(T, 0, ddof=1)
    Am, As = np.nanmean(A, 0), np.nanstd(A, 0, ddof=1)
    colour_panel(axes[0], Tm, Ts, good, 'Transmittance vs water (%)', 100)
    colour_panel(axes[1], Am, As, good, 'Apparent absorbance (AU)', max(.6, float(np.nanmax(Am[good]))*1.2))
    axes[0].legend(loc='upper left', facecolor=DARK['ax'], edgecolor='#435066', labelcolor=DARK['fg'], fontsize=9)
    axes[1].set_xlabel('Wavelength (nm)'); axes[1].set_xticks(W); axes[1].tick_params(axis='x', labelrotation=55)
    ref_time = f'{d.timestamp.iloc[0]} / {w.timestamp.iloc[0]}'
    fig.suptitle(f'{str(meta.juice).upper()} JUICE  /  AS7343', x=.08, ha='left', fontsize=20, fontweight='bold', y=.985)
    fig.text(.08, .93, f'{meta.sample_id} | {meta.concentration_pct:g}% v/v | {meta.timestamp} | {len(x)} frames | '
             f'dark/water reference measured {ref_time}', fontsize=10, color=DARK['sub'])
    fig.text(.08, .02, 'Colour indicates wavelength, not the appearance of the juice; grey = long wavelengths. '
             'Smooth curves are display interpolation only:\nno extra spectral resolution. '
             'Error bars = frame-to-frame SD with fixed references (excludes reference drift and re-loading error). '
             'Pulpy juice: absorbance includes scattering.', fontsize=8.5, color=DARK['note'])
    fig.subplots_adjust(top=.9, bottom=.17, left=.08, right=.97, hspace=.12)
    f1 = out/f'{a.capture}_colour_spectrum.png'; fig.savefig(f1, dpi=200); plt.close(fig); print(f1)

    if a.compare:
        plt.rcParams.update(plt.rcParamsDefault)
        fig, axes = plt.subplots(1, 2, figsize=(13, 5))
        series = [(a.session, a.capture)] + [tuple(c.split(':')) for c in a.compare]
        days, refs = set(), set()
        for (sess, cid), col in zip(series, ['#d97706', '#2563eb', '#059669', '#7c3aed']):
            s2, d2, w2, _ = load_capture(sess, cid)
            days.add(str(s2.timestamp.iloc[0])[:10]); refs.add((d2.timestamp.iloc[0], w2.timestamp.iloc[0]))
            _, _, A2, ok2 = calibrate(s2, d2, w2)
            g2 = ok2.all(0); m = np.where(g2, np.nanmean(A2, 0), np.nan); sd = np.where(g2, np.nanstd(A2, 0, ddof=1), np.nan)
            lab = f'{sess[:8]} {s2.sample_id.iloc[0]} ({s2.concentration_pct.iloc[0]:g}%)'
            axes[0].errorbar(W, m, yerr=sd, fmt='o-', color=col, capsize=3, label=lab)
            i450 = list(W).index(450)
            axes[1].plot(W, m/m[i450], 'o-', color=col, label=lab)
        axes[0].set(title='Apparent absorbance (each with its own references)', ylabel='A (AU)')
        axes[1].set(title='Shape: A normalised to 450 nm', ylabel='A / A(450 nm)')
        for ax in axes:
            ax.set_xlabel('Wavelength (nm)'); ax.set_xticks(W); ax.tick_params(axis='x', labelrotation=55)
            ax.grid(alpha=.3); ax.spines[['top', 'right']].set_visible(False); ax.legend(fontsize=8)
            ax.axvspan(720, 860, color='grey', alpha=.08)
        day_note = 'same day' if len(days) == 1 else 'different days'
        ref_note = ('same dark/water reference (measured ' + next(iter(refs))[1][:16] + ')'
                    if len(refs) == 1 else 'different dark/water references')
        fig.text(.01, .01, f'Lines connect measured channels only. Separate preparations, {day_note}, {ref_note}. '
                 'Error bars = frame SD only (no re-loading error).', fontsize=8, color='#555')
        fig.tight_layout(rect=(0, .03, 1, 1))
        f2 = out/f'{a.capture}_compare.png'; fig.savefig(f2, dpi=180); plt.close(fig); print(f2)


if __name__ == '__main__':
    main()
