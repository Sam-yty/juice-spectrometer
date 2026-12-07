"""All four series (10 concentrations each) on one plot, in the Grape_002 reference style.
Uses the capture list in evaluate_discrimination.SETS and the newest water reference.
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
sys.argv = sys.argv[:1]
import evaluate_discrimination as E
import analyse_series as S
from analyse_series import W

plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                     'axes.unicode_minus': False, 'font.size': 11})
OUT = Path(__file__).resolve().parent/'analysis_results'/'all_spectra_20261204'
X = W <= 800
LABEL = {'Apple': '苹果 Apple', 'Pineapple': '菠萝 Pineapple', 'Orange': '橙汁 Orange', 'B': 'B（疑为黑加仑）'}
FLAG = {f'{E.Q}:C0003': '100% 与稀释系列不一致', f'{E.Q}:C0001': '10% 读数异常（整体平移）'}
NOTE = ('全部使用同一 dark/water 参考（2026-12-02 12:38 dark / 2026-12-04 14:42 water）；每条线为 20 帧均值，点为实测通道，'
        '连线不代表更高分辨率。\n550/555 nm 为不同带宽通道；745 nm 信号较弱；855 nm 在横轴范围外；'
        '橙汁高浓度时 405 nm 无效（未画出）。含果肉果汁的吸光度包含散射。')


def shade(colour, t):
    """t=0 light, t=1 full colour (darker)."""
    c = np.array(to_rgb(colour)); return tuple(1-(1-c)*(.25+.75*t))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    S.REF_OVERRIDE['dark'] = S.frames(f'{E.N}:R_DARK', 'dark')
    S.REF_OVERRIDE['water'] = S.frames(f'{E.N}:C0004', 'water')
    data = {j: sorted([dict(S.load(s), spec=s) for s in specs], key=lambda r: -r['conc']) for j, specs in E.SETS.items()}
    top = np.ceil(max(np.nanmax(r['A'][X]) for rs in data.values() for r in rs)*10)/10 + .1

    def draw(ax, j, rs, legend_all):
        cs = [r['conc'] for r in rs]; lo, hi = min(cs), max(cs)
        for n, r in enumerate(rs):
            t = (r['conc']-lo)/(hi-lo); col = shade(E.COLORS[j], t)
            flagged = r['spec'] in FLAG
            ax.plot(W[X], r['A'][X], '--' if flagged else '-', marker='o', ms=3.2, lw=1.3, color=col)
        if legend_all:  # legend proxy: solid line in full colour, independent of which curve is flagged
            ax.plot([], [], '-', marker='o', ms=3.2, lw=1.3, color=E.COLORS[j], label=LABEL[j])
        return lo, hi

    # 1. Everything on one axis.
    fig, ax = plt.subplots(figsize=(12, 7))
    for j, rs in data.items():
        lo, hi = draw(ax, j, rs, True)
    ax.set(xlim=(400, 800), ylim=(0, top), xlabel='波长（nm）', ylabel='表观吸光度 ABS（AU）')
    ax.set_title(f'四种样品 × 10 个浓度：表观吸光度（0–{top:g} AU）', fontsize=14)
    ax.grid(alpha=.25, lw=.6); ax.spines[['top', 'right']].set_visible(False)
    leg = ax.legend(loc='upper right', title='颜色越深 = 浓度越高；虚线 = 有疑问的样品', fontsize=10, title_fontsize=9)
    ax.text(.995, .62, '浓度范围：苹果/菠萝/橙汁 10–100% v/v\nB：6.6–12（单位待确认）', transform=ax.transAxes,
            ha='right', va='top', fontsize=9, color='#444')
    fig.text(.06, .015, NOTE, fontsize=8.3, color='#555')
    fig.subplots_adjust(bottom=.15, left=.07, right=.98, top=.93)
    fig.savefig(OUT/'all_spectra_one_plot.png', dpi=180); plt.close(fig)

    # 2./3. 2x2 panels: same y scale, then each panel with its own y scale.
    for free in (False, True):
        panels(data, top, free)
    normalised(data)
    print(OUT/'all_spectra_one_plot.png'); print(OUT/'all_spectra_panels.png'); print(OUT/'all_spectra_panels_own_y.png')


def panels(data, top, free):
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5), sharex=True, sharey=not free)
    for ax, (j, rs) in zip(axes.flat, data.items()):
        lo_c = min(r['conc'] for r in rs); hi_c = max(r['conc'] for r in rs)
        for n, r in enumerate(rs):
            col = shade(E.COLORS[j], (r['conc']-lo_c)/(hi_c-lo_c))
            ax.plot(W[X], r['A'][X], '--' if r['spec'] in FLAG else '-', marker='o', ms=3.2, lw=1.3, color=col)
        ytop = (np.ceil(max(np.nanmax(r['A'][X]) for r in rs)*11)/10) if free else top
        # concentration labels at 425 nm (curves are best separated there), skipping overlaps
        k = list(W).index(425); last = None
        for r in sorted(rs, key=lambda r: -r['A'][k]):
            yv = r['A'][k]
            if last is None or last - yv > .035*ytop:
                ax.annotate(f"{r['conc']:g}", (425, yv), xytext=(-14, 0), textcoords='offset points', fontsize=7,
                            color='#444', va='center', ha='right'); last = yv
        flagged = [f"{r['conc']:g}%：{FLAG[r['spec']]}" for r in rs if r['spec'] in FLAG]
        ax.set_title(LABEL[j] + ('（浓度 6.6–12，单位待确认）' if j == 'B' else '（10–100% v/v）'), fontsize=12)
        if flagged: ax.text(.98, .97, '虚线：' + '；'.join(flagged), transform=ax.transAxes, ha='right', va='top',
                            fontsize=8.5, color='#b22')
        ax.set(xlim=(380, 800), ylim=(0, ytop)); ax.grid(alpha=.25, lw=.6); ax.spines[['top', 'right']].set_visible(False)
    for ax in axes[1]: ax.set_xlabel('波长（nm）')
    for ax in axes[:, 0]: ax.set_ylabel('表观吸光度 ABS（AU）')
    if free:
        for ax in axes.flat: ax.set_ylabel('表观吸光度 ABS（AU）')
    scale = '各图纵轴不同，注意刻度' if free else '同一纵轴'
    fig.suptitle(f'四种样品的稀释系列（{scale}；颜色越深 = 浓度越高；左侧数字为浓度）', fontsize=14)
    fig.text(.06, .012, NOTE, fontsize=8.3, color='#555')
    fig.subplots_adjust(bottom=.1, left=.06, right=.98, top=.93, hspace=.16, wspace=.12 if free else .06)
    fig.savefig(OUT/('all_spectra_panels_own_y.png' if free else 'all_spectra_panels.png'), dpi=170); plt.close(fig)


def normalised(data):
    """All 40 curves on one axis, each divided by its own A(450) (shape only; concentration removed)."""
    k = list(W).index(450)
    fig, ax = plt.subplots(figsize=(12, 7))
    for j, rs in data.items():
        cs = [r['conc'] for r in rs]; lo, hi = min(cs), max(cs)
        for r in rs:
            ax.plot(W[X], r['A'][X]/r['A'][k], '--' if r['spec'] in FLAG else '-', marker='o', ms=3.2, lw=1.2,
                    color=shade(E.COLORS[j], (r['conc']-lo)/(hi-lo)))
        ax.plot([], [], '-', marker='o', ms=3.2, lw=1.3, color=E.COLORS[j], label=LABEL[j])
    ax.axhline(1, color='#999', lw=.7, ls=':')
    ax.axhline(0, color='#999', lw=.7)
    ax.set(xlim=(400, 800), xlabel='波长（nm）', ylabel='归一化吸光度 A(λ) / A(450 nm)')
    ax.set_title('四种样品 × 10 个浓度：按各自 A(450) 归一化后的光谱形状（统一纵轴）', fontsize=14)
    ax.grid(alpha=.25, lw=.6); ax.spines[['top', 'right']].set_visible(False)
    ax.legend(loc='upper right', title='颜色越深 = 浓度越高；虚线 = 有疑问的样品', fontsize=10, title_fontsize=9)
    fig.text(.06, .015, '每条线除以自身 450 nm 的吸光度：若符合 Beer–Lambert，同一果汁不同浓度应重合，只剩形状差异。'
             '极稀样品（A450 小）噪声被放大。\n' + NOTE.split('\n')[0], fontsize=8.3, color='#555')
    fig.subplots_adjust(bottom=.15, left=.07, right=.98, top=.93)
    fig.savefig(OUT/'all_spectra_normalised_A450.png', dpi=180); plt.close(fig)


if __name__ == '__main__':
    main()
