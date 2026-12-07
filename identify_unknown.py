"""Identify an unknown capture: juice type (shape, nearest centroid) and concentration (per-juice calibration).

Usage: python identify_unknown.py SESSION:CAPTURE
Uses the same references and training set as evaluate_discrimination.py (SETS, dark R_DARK, water N:C0004).
Pineapple calibration uses only 90-20 % (the flagged 100 % and 10 % captures are excluded).
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
spec = sys.argv[1]; sys.argv = sys.argv[:1]
import evaluate_discrimination as E
import analyse_series as S
from analyse_series import W

plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'], 'axes.unicode_minus': False})
WL = list(W)
CAL_WL = {'Apple': [425, 450, 475, 515], 'Pineapple': [425, 450, 475, 515], 'Orange': [515, 550, 600, 640, 690],
          'B': [450, 475, 515, 550]}
EXCLUDE = {f'{E.Q}:C0003', f'{E.Q}:C0001'}   # pineapple 100 % / 10 % anomalies


def main():
    S.REF_OVERRIDE['dark'] = S.frames(f'{E.N}:R_DARK', 'dark')
    S.REF_OVERRIDE['water'] = S.frames(f'{E.N}:C0004', 'water')
    u = S.load(spec)
    data = {j: [dict(S.load(s), spec=s) for s in specs] for j, specs in E.SETS.items()}
    print(f"Unknown {spec}  sample {u['sample']}  time {u['time']}  frames {u['n']}")
    print('A:', ' '.join(f'{w}:{a:.3f}' for w, a in zip(WL, u['A'])))

    # --- type ---
    v = u['A'][E.SHAPE]/u['A'][E.I450]
    dist = {}
    for j, rs in data.items():
        V = np.array([r['A'][E.SHAPE]/r['A'][E.I450] for r in rs if r['spec'] not in EXCLUDE])
        dist[j] = np.linalg.norm(v - np.nanmean(V, 0))
    ranked = sorted(dist, key=dist.get)
    print('Shape distance to centroids:', ', '.join(f'{j} {dist[j]:.3f}' for j in ranked),
          f'-> {ranked[0]} (margin {dist[ranked[1]]/dist[ranked[0]]:.1f}x)')
    nearest = sorted(((np.linalg.norm(v - r['A'][E.SHAPE]/r['A'][E.I450]), j, r['conc']) for j, rs in data.items()
                      for r in rs), key=lambda t: t[0])[:5]
    print('Nearest individual training spectra:', '; '.join(f'{j} {c:g} ({d:.3f})' for d, j, c in nearest))

    # --- concentration under every juice hypothesis ---
    res = {}
    for j, rs in data.items():
        rs = [r for r in rs if r['spec'] not in EXCLUDE]
        c = np.array([r['conc'] for r in rs]); est = []
        for w in CAL_WL[j]:
            k = WL.index(w); y = np.array([r['A'][k] for r in rs])
            ok = np.isfinite(y) & (y <= 1.5)
            if ok.sum() < 5 or not np.isfinite(u['A'][k]): continue
            p = np.polyfit(c[ok], y[ok], 2)
            est.append((w, E.invert(p, u['A'][k], np.median(c)), u['A'][k] > y[ok].max() * 1.02))
        res[j] = est
        print(f'{j:9s} concentration if it were {j}:', '  '.join(f"{w}nm {x:.1f}{'(extrap)' if ex else ''}" for w, x, ex in est),
              f'| mean {np.mean([x for _, x, _ in est]):.1f}, spread {np.ptp([x for _, x, _ in est]):.1f}')

    # --- figure ---
    out = Path(__file__).resolve().parent/'analysis_results'/'unknown'/spec.replace(':', '_')
    out.mkdir(parents=True, exist_ok=True)
    X = W <= 800
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    for j, rs in data.items():
        for r in rs:
            if r['spec'] in EXCLUDE: continue
            axes[0].plot(W[X], r['A'][X], '-', color=E.COLORS[j], alpha=.25, lw=1)
            axes[1].plot(W[X], r['A'][X]/r['A'][E.I450], '-', color=E.COLORS[j], alpha=.25, lw=1)
        axes[0].plot([], [], color=E.COLORS[j], label=j)
    for ax, y in ((axes[0], u['A']), (axes[1], u['A']/u['A'][E.I450])):
        ax.plot(W[X], y[X], 'k-o', lw=2.2, ms=5, label='未知样品' if ax is axes[0] else None)
        ax.set(xlim=(400, 800), xlabel='波长（nm）'); ax.grid(alpha=.25); ax.spines[['top', 'right']].set_visible(False)
    axes[0].set(ylabel='表观吸光度（AU）', title='吸光度：未知样品（黑）与 40 个标定样品'); axes[0].legend()
    best = ranked[0]; conc = np.mean([x for _, x, _ in res[best]])
    axes[1].set(ylabel='A(λ)/A(450)', title=f'形状比较 → 最接近 {best}，估计浓度约 {conc:.0f}')
    fig.text(.01, .01, '标定：同一 dark/water（12-04 14:42）；菠萝 100%/10% 异常点不参与。点为实测通道，连线不代表更高分辨率。',
             fontsize=8.5, color='#555')
    fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(out/'identify.png', dpi=160); plt.close(fig)
    print(out/'identify.png')


if __name__ == '__main__':
    main()
