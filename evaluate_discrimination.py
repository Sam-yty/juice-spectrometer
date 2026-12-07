"""Can each juice's concentrations be told apart, and can the juice type be recognised at every concentration?

Configuration of the final 12-04 data set is written out below (edit it, not the raw CSVs).
All captures use dark R_DARK + newest water C0004 (session 20261204_143212_082338).

1. Concentration: leave-one-out (LOO) linear calibration per juice and wavelength. Each sample's
   concentration is predicted from a line or quadratic fitted to the other 9; the wavelength/degree with
   the lowest LOO RMSE (all 10 points valid, A <= 1.5) is chosen. A sample counts as resolved when |error| < half a step.
2. Type: shape vector A(425..690)/A(450) (concentration-independent if Beer-Lambert holds).
   Nearest centroid; each sample's own juice centroid is computed WITHOUT that sample (LOO).
Caveat printed in outputs: the 10 concentrations of a juice come from one stock, so these are not
independent samples and this is not a validated classification accuracy.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.argv = sys.argv[:1]
import analyse_series as S
from analyse_series import W

N, M = '20261204_143212_082338', '20261204_160549_603792'
O, P1 = '20261204_135859_053205', '20261204_135259_028118'
Q = '20261204_161834_067703'
SETS = {
    'Apple': [f'{O}:C0001'] + [f'{N}:C{i:04d}' for i in range(7, 16)],
    # 100/20/10 % re-measured at 16:19-16:23 (session Q); older attempts superseded.
    'Pineapple': [f'{Q}:C0003', f'{P1}:C0001'] + [f'{O}:C{i:04d}' for i in range(3, 8)]
                 + [f'{N}:C0003', f'{Q}:C0002', f'{Q}:C0001'],
    'Orange': [f'{N}:C{i:04d}' for i in range(16, 26)],
    'B': [f'{N}:C{i:04d}' for i in range(26, 31)] + [f'{M}:C0001', f'{M}:C0002', f'{N}:C0033', f'{N}:C0034', f'{N}:C0035'],
}
COLORS = {'Apple': '#2e8b57', 'Pineapple': '#d98a00', 'Orange': '#e0480f', 'B': '#7b3fa0'}
OUT = Path(__file__).resolve().parent/'analysis_results'/'discrimination_20261204'
SHAPE = (W >= 425) & (W <= 690); I450 = list(W).index(450)
CAND = [425, 450, 475, 515, 550, 600, 640, 690]
plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'], 'axes.unicode_minus': False})


def invert(p, a, near):
    """Concentration giving absorbance a on polynomial p (closest real root to `near`)."""
    roots = np.roots(np.r_[p[:-1], p[-1]-a])
    roots = [r.real for r in np.atleast_1d(roots) if abs(r.imag) < 1e-9]
    return min(roots, key=lambda r: abs(r-near)) if roots else np.nan


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    S.REF_OVERRIDE['dark'] = S.frames(f'{N}:R_DARK', 'dark')
    S.REF_OVERRIDE['water'] = S.frames(f'{N}:C0004', 'water')
    data = {j: [S.load(s) for s in specs] for j, specs in SETS.items()}

    # ---- 1. concentration ----
    conc_rows, best = [], {}
    for j, rs in data.items():
        c = np.array([r['conc'] for r in rs])
        step = np.median(np.diff(np.sort(c)))
        scores = []
        for w in CAND:
            k = list(W).index(w); y = np.array([r['A'][k] for r in rs])
            if not np.isfinite(y).all() or y.max() > 1.5: continue
            for deg in (1, 2):
                pred = np.array([invert(np.polyfit(np.delete(c, i), np.delete(y, i), deg), y[i], c[i])
                                 for i in range(len(c))])
                scores.append((np.sqrt(np.mean((pred-c)**2)), w, pred, y, deg))
        rmse, w, pred, y, deg = min(scores, key=lambda t: t[0])
        best[j] = (w, step, deg)
        for r, ci, pi, yi in zip(rs, c, pred, y):
            conc_rows.append(dict(juice=j, sample=r['sample'], capture=f"{r['session']}:{r['capture']}", conc=ci,
                                  wavelength_nm=w, fit_degree=deg, A=yi, loo_pred=pi, error=pi-ci, step=step,
                                  resolved=abs(pi-ci) < step/2))
        print(f'{j:9s} best wavelength {w} nm, degree {deg}, LOO RMSE {rmse:.2f} (step {step:g}); per-sample LOO errors:',
              ' '.join(f'{ci:g}:{pi-ci:+.1f}' for ci, pi in zip(c, pred)))
    conc = pd.DataFrame(conc_rows); conc.to_csv(OUT/'concentration_loo.csv', index=False, float_format='%.4g')

    # ---- 2. type (nearest centroid on normalised shape, LOO) ----
    vecs = {j: np.array([r['A'][SHAPE]/r['A'][I450] for r in rs]) for j, rs in data.items()}
    type_rows = []
    for j, rs in data.items():
        for i, r in enumerate(rs):
            v = vecs[j][i]; d = {}
            for k2, V in vecs.items():
                ref = np.delete(V, i, 0) if k2 == j else V
                d[k2] = np.linalg.norm(v - np.nanmean(ref, 0))
            pred = min(d, key=d.get); others = sorted(x for k2, x in d.items() if k2 != j)
            type_rows.append(dict(juice=j, sample=r['sample'], conc=r['conc'], A450=r['A'][I450], predicted=pred,
                                  correct=pred == j, dist_own=d[j], dist_nearest_other=others[0],
                                  margin=others[0]/d[j] if d[j] > 0 else np.inf,
                                  **{f'A{w}/A450': x for w, x in zip(W[SHAPE], v)}))
    typ = pd.DataFrame(type_rows); typ.to_csv(OUT/'type_loo.csv', index=False, float_format='%.4g')
    print(typ[['juice', 'sample', 'conc', 'A450', 'predicted', 'correct', 'margin']].round(3).to_string(index=False))

    # ---- figures ----
    fig, axes = plt.subplots(1, 4, figsize=(17, 4.6))
    for ax, (j, rs) in zip(axes, data.items()):
        sub = conc[conc.juice == j]; w, step, deg = best[j]
        ax.plot([0, sub.conc.max()*1.05], [0, sub.conc.max()*1.05], '-', color='#bbb', lw=1)
        for _, r in sub.iterrows():
            ax.plot(r.conc, r.loo_pred, 'o' if r.resolved else 'X', color=COLORS[j] if r.resolved else '#d62728', ms=7)
        ax.set(title=f'{j}：{w} nm，{"直线" if deg == 1 else "二次曲线"}，留一法', xlabel='标称浓度', ylabel='预测浓度')
        ax.grid(alpha=.25); ax.spines[['top', 'right']].set_visible(False)
        ax.text(.03, .95, f'误差 < 半档（±{step/2:g}）：{int(sub.resolved.sum())}/{len(sub)}', transform=ax.transAxes,
                va='top', fontsize=9)
    fig.text(.01, .01, '× = 预测误差超过半档（与相邻浓度分不开）。每个浓度一份配样、一次装样；同一原液。',
             fontsize=8.5, color='#555')
    fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(OUT/'concentration_loo.png', dpi=170); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.5, 6))
    for j in data:
        sub = typ[typ.juice == j]
        ax.scatter(sub['A515/A450'], sub['A600/A450'], s=40+120*np.clip(sub.A450, 0, 1.5), color=COLORS[j],
                   edgecolor=np.where(sub.correct, 'white', 'red'), lw=np.where(sub.correct, .8, 2.2), label=j, alpha=.9)
        for _, r in sub.iterrows():
            ax.annotate(f'{r.conc:g}', (r['A515/A450'], r['A600/A450']), fontsize=7, xytext=(4, 3),
                        textcoords='offset points', color='#444')
    ax.set(xlabel='A(515)/A(450)', ylabel='A(600)/A(450)',
           title='全部 40 个样品的光谱形状（点大小 ∝ A(450)；红圈 = 留一法判错）')
    ax.grid(alpha=.25); ax.spines[['top', 'right']].set_visible(False); ax.legend()
    fig.text(.01, .01, '判别用 425–690 nm 全部 9 个通道的形状向量，图中只显示其中两个比值。同一果汁的各浓度来自同一原液，不是独立样品。',
             fontsize=8, color='#555')
    fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(OUT/'type_shape_all40.png', dpi=170); plt.close(fig)
    print(OUT)


if __name__ == '__main__':
    main()
