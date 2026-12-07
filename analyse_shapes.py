"""Compare spectral SHAPE (A normalised to 450 nm) across juices, independent of concentration.

Example:
  python analyse_shapes.py --out analysis_results/shape_comparison_20261204 \
      --dark S:R_DARK --water S:C0004 --group Apple S:C0007 S:C0008 ... --group Pineapple ...
Only captures with 0.1 <= A(450) <= 1.0 and all 425-690 nm channels valid are used for the shape
features (too dilute -> ratios dominated by noise; too dense -> signal near the dark level).
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import analyse_series as S
from analyse_series import W

plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                     'axes.unicode_minus': False, 'font.size': 11})
COLORS = {'Apple': '#2e8b57', 'Pineapple': '#d98a00', 'Orange': '#e0480f', 'B': '#7b3fa0'}
VIS = (W >= 425) & (W <= 690)
I450 = list(W).index(450)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True); p.add_argument('--dark'); p.add_argument('--water')
    p.add_argument('--group', nargs='+', action='append', required=True, help='NAME SESSION:CAPTURE ...')
    p.add_argument('--amin', type=float, default=.1); p.add_argument('--amax', type=float, default=1.0)
    a = p.parse_args()
    if a.dark: S.REF_OVERRIDE['dark'] = S.frames(a.dark, 'dark')
    if a.water: S.REF_OVERRIDE['water'] = S.frames(a.water, 'water')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    rows, used = [], []
    for name, *specs in a.group:
        for spec in specs:
            r = S.load(spec); A = r['A']
            ok = a.amin <= A[I450] <= a.amax and r['good'][VIS].all()
            n = A/A[I450]
            rows.append(dict(group=name, sample_id=r['sample'], conc=r['conc'], spec=spec, A450=A[I450], used=ok,
                             **{f'A{w}/A450': v for w, v in zip(W, n)}))
            if ok: used.append((name, r, n))
    tab = pd.DataFrame(rows); tab.to_csv(out/'shape_features.csv', index=False, float_format='%.5g')

    # Figure 1: normalised spectra, one panel per group plus overlay of group means.
    groups = list(dict.fromkeys(g for g, *_ in a.group))
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))
    for g in groups:
        ns = np.array([n for name, _, n in used if name == g])
        if not len(ns): continue
        for n in ns: axes[0].plot(W[W <= 800], n[W <= 800], '-', color=COLORS.get(g, 'grey'), lw=.8, alpha=.45)
        m, sd = ns.mean(0), ns.std(0, ddof=1) if len(ns) > 1 else np.zeros(len(W))
        axes[0].errorbar(W[W <= 800], m[W <= 800], yerr=sd[W <= 800], fmt='o-', color=COLORS.get(g, 'grey'),
                         lw=2, ms=5, capsize=3, label=f'{g}（n={len(ns)} 个浓度）均值 ± SD')
    axes[0].set(xlim=(400, 800), ylim=(0, None), xlabel='波长（nm）', ylabel='A / A(450 nm)',
                title='光谱形状（各浓度归一化到 450 nm）')
    axes[0].legend(fontsize=9); axes[0].grid(alpha=.25); axes[0].spines[['top', 'right']].set_visible(False)

    # Figure 1b: 2-feature scatter.
    for g in groups:
        sub = tab[(tab.group == g) & tab.used]
        axes[1].scatter(sub['A515/A450'], sub['A600/A450'], s=55, color=COLORS.get(g, 'grey'), label=g,
                        edgecolor='white', lw=.8)
        for _, r in sub.iterrows():
            axes[1].annotate(f"{r.conc:g}", (r['A515/A450'], r['A600/A450']), fontsize=7, xytext=(3, 3),
                             textcoords='offset points', color='#555')
    axes[1].set(xlabel='A(515) / A(450)', ylabel='A(600) / A(450)', title='两个形状特征（点旁数字为标称浓度）')
    axes[1].legend(fontsize=9); axes[1].grid(alpha=.25); axes[1].spines[['top', 'right']].set_visible(False)
    fig.text(.06, .015, f'仅使用 {a.amin:g} ≤ A(450) ≤ {a.amax:g} 且 425–690 nm 全部有效的样品。'
             '每个点是一份配样的 20 帧均值；同一种果汁的不同浓度来自同一原液，并非独立样品，不能代表分类准确率。',
             fontsize=8.5, color='#555')
    fig.subplots_adjust(bottom=.17, left=.06, right=.98, top=.91, wspace=.22)
    fig.savefig(out/'shape_comparison.png', dpi=180); plt.close(fig)
    print(tab[['group', 'sample_id', 'conc', 'A450', 'used', 'A515/A450', 'A600/A450', 'A690/A450']].round(3).to_string(index=False))
    print(out.resolve()/'shape_comparison.png')


if __name__ == '__main__':
    main()
