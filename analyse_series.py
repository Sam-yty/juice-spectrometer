"""Compare several sample captures (e.g. a dilution series) in the Grape_002 reference-plot style.

Example:
  python analyse_series.py --out analysis_results/pineapple_dilution_20261204 \
      --series 20261204_135859_053205:C0002 20261204_135259_028118:C0001 ... \
      --extra 20261204_135859_053205:C0001

--series : captures of one juice at different concentration_pct (used for the concentration fit)
--extra  : other captures drawn on the overlay only (e.g. another juice)
Reads raw CSVs only (never modifies them). Uses each capture's own dark/water references.
Outputs: per-capture absorbance plots, overlay, A-vs-concentration plot, CSV tables.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyse_capture import load_capture, calibrate, W

plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                     'axes.unicode_minus': False, 'font.size': 11})
PLOT_W = W <= 800          # reference style: 400-800 nm axis, 855 nm listed in the footnote
FIT_NM = [425, 450, 475, 515, 550, 600, 640, 690]


REF_OVERRIDE = {}  # 'dark'/'water' -> (frames DataFrame, label); set from --dark/--water


def frames(spec, kind):
    sess, cid = spec.split(':')
    df = pd.read_csv(Path(__file__).resolve().parent/'data'/sess/'frames.csv')
    g = df[df.capture_id == cid]
    if g.empty or not (g.kind == kind).all(): raise SystemExit(f'{spec} is not a {kind} capture')
    return g


def load(spec):
    sess, cid = spec.split(':')
    s, d, w, ref = load_capture(sess, cid)
    if 'dark' in REF_OVERRIDE: d = REF_OVERRIDE['dark']
    if 'water' in REF_OVERRIDE: w = REF_OVERRIDE['water']
    _, T, A, ok = calibrate(s, d, w)
    good = ok.all(0)
    m = s.iloc[0]
    return dict(session=sess, capture=cid, sample=m.sample_id, juice=m.juice, conc=float(m.concentration_pct),
                time=str(m.timestamp), ref=f'{d.timestamp.iloc[0][:16]} / {w.timestamp.iloc[0][:16]}',
                A=np.where(good, np.nanmean(A, 0), np.nan), sd=np.where(good, np.nanstd(A, 0, ddof=1), np.nan),
                good=good, n=len(s))


def style(ax, title, top):
    ax.set_title(title, fontsize=13)
    ax.set(xlim=(400, 800), ylim=(0, top), xlabel='波长（nm）', ylabel='表观吸光度 ABS（AU）')
    ax.grid(alpha=.25, lw=.6); ax.spines[['top', 'right']].set_visible(False)


def footnote(fig, text):
    fig.text(.08, .02, text, fontsize=8.5, color='#555')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--series', nargs='+', required=True)
    p.add_argument('--extra', nargs='*', default=[])
    p.add_argument('--fit-exclude', nargs='*', default=[],
                   help='SESSION:CAPTURE kept in plots (hollow marker) but left out of the concentration fit')
    p.add_argument('--dark', help='SESSION:CAPTURE dark reference used for every capture (overrides reference_id)')
    p.add_argument('--water', help='SESSION:CAPTURE water reference used for every capture (overrides reference_id)')
    p.add_argument('--fit-max-A', type=float, default=np.inf, help='leave points with A above this out of that wavelength fit')
    p.add_argument('--xlabel', default='标称浓度（% v/v）')
    p.add_argument('--title', help='plot title prefix (default: juice of first series capture)')
    a = p.parse_args()
    if a.dark: REF_OVERRIDE['dark'] = frames(a.dark, 'dark')
    if a.water: REF_OVERRIDE['water'] = frames(a.water, 'water')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    series = sorted((load(s) for s in a.series), key=lambda r: -r['conc'])
    extra = [load(s) for s in a.extra]
    refs = {r['ref'] for r in series + extra}
    ref_note = ('全部使用同一 dark/water 参考（' + next(iter(refs)) + '）' if len(refs) == 1
                else '各组使用各自的 dark/water 参考')
    top = np.ceil(max(np.nanmax(r['A'][PLOT_W] + np.nan_to_num(r['sd'][PLOT_W])) for r in series + extra) * 11) / 10

    # Table
    rows = []
    for r in series + extra:
        for w, A, sd, g in zip(W, r['A'], r['sd'], r['good']):
            rows.append(dict(session=r['session'], capture=r['capture'], sample_id=r['sample'], juice=r['juice'],
                             concentration_pct=r['conc'], timestamp=r['time'], wavelength_nm=w,
                             A_mean=A, A_sd=sd, valid_all_frames=bool(g), frames=r['n']))
    pd.DataFrame(rows).to_csv(out/'absorbance_by_capture.csv', index=False, float_format='%.5g')

    # 1. One figure per capture, reference style.
    for r in series + extra:
        fig, ax = plt.subplots(figsize=(9, 5.2))
        ax.errorbar(W[PLOT_W], r['A'][PLOT_W], yerr=r['sd'][PLOT_W], fmt='o-', color='#7b3fa0', ms=5, lw=1.6,
                    capsize=3, label=f"{r['sample']}（{r['conc']:g}%，{r['n']} 帧均值 ± SD）")
        bad = PLOT_W & ~r['good']
        if bad.any(): ax.plot(W[bad], np.full(bad.sum(), .03*top), 'rx', label='无效通道')
        style(ax, f"{r['juice']} {r['sample']} 表观吸光度（{r['conc']:g}% v/v）", top)
        ax.legend(loc='upper right')
        footnote(fig, f"{ref_note}。855 nm 在横轴范围外（A={r['A'][-1]:.3f}）。550/555 nm 为两个不同带宽的滤光通道，"
                      "其差别不代表 5 nm 内的真实光谱突变。\n连线仅连接实测通道，不代表更高分辨率；745 nm 信号较弱。"
                      "含果肉果汁的吸光度包含散射。")
        fig.subplots_adjust(bottom=.24, left=.09, right=.97, top=.9)
        fig.savefig(out/f"{r['session'][:8]}_{r['capture']}_{r['sample']}_absorbance.png", dpi=180); plt.close(fig)

    # 2. Overlay.
    cmap = plt.get_cmap('YlOrBr')
    cs = [r['conc'] for r in series]; lo, hi = min(cs), max(cs)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    for r in series:
        col = cmap(.35 + .6*(r['conc']-lo)/(hi-lo if hi > lo else 1))
        ax.errorbar(W[PLOT_W], r['A'][PLOT_W], yerr=r['sd'][PLOT_W], fmt='o-', color=col, ms=4.5, lw=1.6, capsize=2,
                    label=f"{r['sample']}  {r['conc']:g}%")
    for r, col in zip(extra, ['#2e8b57', '#1f5fbf', '#7b3fa0']):
        ax.errorbar(W[PLOT_W], r['A'][PLOT_W], yerr=r['sd'][PLOT_W], fmt='s--', color=col, ms=4.5, lw=1.4, capsize=2,
                    label=f"{r['juice']} {r['sample']}  {r['conc']:g}%")
    style(ax, f"{a.title or series[0]['juice']} 稀释系列表观吸光度对比（0–{top:g} AU）", top)
    ax.legend(loc='upper right', fontsize=9, ncol=2)
    footnote(fig, f"{ref_note}。每条线为 20 帧均值 ± 帧间 SD（不含重装样和参考漂移误差）。"
                  "855 nm 在横轴范围外。\n连线仅连接实测通道；550/555 nm 是不同带宽通道；745 nm 信号较弱。")
    fig.subplots_adjust(bottom=.2, left=.08, right=.97, top=.92)
    fig.savefig(out/'overlay_absorbance.png', dpi=180); plt.close(fig)

    # 3. A vs concentration at selected wavelengths, with least-squares lines.
    c = np.array(cs)
    excluded = np.array([f"{r['session']}:{r['capture']}" in a.fit_exclude for r in series])
    fits = []
    fig, ax = plt.subplots(figsize=(9, 5.6))
    colors = plt.get_cmap('turbo')(np.linspace(.08, .92, len(FIT_NM)))
    for w, col in zip(FIT_NM, colors):
        i = list(W).index(w)
        y = np.array([r['A'][i] for r in series]); sd = np.array([r['sd'][i] for r in series])
        ex_w = excluded | (np.nan_to_num(y, nan=np.inf) > a.fit_max_A)  # per wavelength
        for label, use in [('all', np.isfinite(y)), ('fit', np.isfinite(y) & ~ex_w)]:
            if label == 'all' and not ex_w.any(): continue
            k, b = np.polyfit(c[use], y[use], 1)
            pred = k*c[use]+b; resid = y[use]-pred
            r2 = 1-np.sum(resid**2)/np.sum((y[use]-y[use].mean())**2)
            fits.append(dict(points='all captures' if label == 'all' else 'excluding --fit-exclude',
                             wavelength_nm=w, slope_AU_per_pct=k, intercept_AU=b, R2=r2, n=int(use.sum()),
                             max_abs_residual_AU=np.abs(resid).max(), rms_residual_AU=np.sqrt(np.mean(resid**2)),
                             excluded_points=int(ex_w.sum())))
        ax.errorbar(c[~ex_w], y[~ex_w], yerr=sd[~ex_w], fmt='o', color=col, ms=5, capsize=2,
                    label=f'{w} nm  R²={r2:.3f}')
        if ex_w.any():
            ax.plot(c[ex_w], y[ex_w], 'o', mfc='white', mec=col, ms=6, mew=1.5)
        xx = np.array([0, c.max()]); ax.plot(xx, k*xx+b, '-', color=col, lw=1, alpha=.7)
    ax.set(xlim=(0, c.max()*1.05), ylim=(0, None), xlabel=a.xlabel, ylabel='表观吸光度 ABS（AU）')
    ax.set_title(f"{a.title or series[0]['juice']}：吸光度与浓度（线性最小二乘，含截距）", fontsize=13)
    ax.grid(alpha=.25, lw=.6); ax.spines[['top', 'right']].set_visible(False)
    ax.legend(fontsize=8.5, ncol=2, loc='upper left')
    ex_note = ('空心点未参与拟合：' + '、'.join(f"{r['sample']}（{r['conc']:g}）" for r, e in zip(series, excluded) if e)
               + '。') if excluded.any() else ''
    if np.isfinite(a.fit_max_A): ex_note += f'A > {a.fit_max_A:g} 的点（信号过弱区）也以空心点表示、不参与该波长拟合。'
    footnote(fig, ex_note + '每个浓度只有一份配样、一次装样。\n误差棒为帧间 SD，远小于实际重复误差，不能用于判断拟合优劣；'
                  '拟合仅用于观察趋势，尚非经过验证的校准曲线。')
    fig.subplots_adjust(bottom=.2, left=.09, right=.97, top=.91)
    fig.savefig(out/'absorbance_vs_concentration.png', dpi=180); plt.close(fig)
    fits = pd.DataFrame(fits); fits.to_csv(out/'concentration_fit.csv', index=False, float_format='%.5g')

    # Console summary
    print('captures (concentration, time, A at 425/450/515/600/690/745):')
    for r in series + extra:
        print(f"  {r['session'][:8]} {r['capture']} {r['sample']:15s} {r['juice']:9s} {r['conc']:5.0f}%  {r['time'][11:]}  "
              + ' '.join(f"{r['A'][list(W).index(w)]:.3f}" for w in (425, 450, 515, 600, 690, 745)))
    print(fits.round(4).to_string(index=False))
    print('outputs in', out.resolve())


if __name__ == '__main__':
    main()
