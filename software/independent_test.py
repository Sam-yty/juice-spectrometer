"""Independent test of the deployed model on samples prepared after the model was fixed.

Data: session 20261214_124634_010957 (30 preparations, 41 juice captures, 5 frames each). None was used for training or for choosing a setting.
Every sample is predicted from its mean spectrum by the deployed model (0xEB03E674) with the stored blank, offline.
Cloudy juices (orange, pineapple) were measured stirred and unstirred; the state comes from data/capture_flags.csv.
All samples are reported. Routine RMSE uses correctly classified estimates, including one that the display would
show as a bound.

Usage:  python software/independent_test.py   -> results/independent_test/{captures.csv, summary.json}
                                                 results/figures/fig_independent_test.pdf and .png
"""
import re
import json
import numpy as np
import pandas as pd
import onboard_model as M

SESSION = '20261214_124634_010957'
JUICE = {'B': 'Blackcurrant', 'P': 'Pineapple', 'O': 'Orange', 'A': 'Apple'}
OUT = M.HERE/'results'/'independent_test'


def rmse(e): return float(np.sqrt(np.mean(np.square(e))))


def wilson(k, n, z=1.959964):
    p = k/n; d = 1 + z*z/n; h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [float((p + z*z/(2*n) - h)/d), float((p + z*z/(2*n) + h)/d)]


def predict_all():
    model = json.load(open(M.HERE/'firmware'/'AS7343_Standalone'/'model.json')); assert model['model_id'] == 0xEB03E674
    rows = []
    for (s, cid), f in M.load_flags().items():
        if s != SESSION or f['flag'] == 'clear': continue
        x = M.frames(s, cid); juice = JUICE[x.juice.iloc[0]]; conc = float(x.concentration_pct.iloc[0])
        recorded = conc
        conc = float(f['concentration_pct'])
        if conc != recorded:
            assert (cid, recorded, conc) in [('C0021', 70, 90), ('C0023', 90, 70)]
        pair = re.search(r'Pair: (C[0-9]+)', f['note'])
        mixing = {'not_affected_clear': 'clear', 'ok_stirred': 'stirred', 'settled_confirmed': 'unstirred'}[f['flag']]
        p = M.predict(M.capture(s, cid, M.REF_FIXED)['A'], model); ok = p['type_status'] == 0
        rows.append(dict(capture_id=cid, sample_id=f['sample_id'], juice=juice, mixing=mixing, conc=conc,
                         recorded_conc=recorded, pair_id=pair.group(1) if pair else None,
                         predicted=model['classes'][p['cls']] if ok else '', status=M.TYPE_STATUS[p['type_status']],
                         juice_ok=ok and model['juices'][p['juice']] == juice,
                         state_turbid=ok and 'turbid' in model['classes'][p['cls']],
                         conc_pred=p['conc'], conc_status=M.CONC_STATUS[p['conc_status']]))
    df = pd.DataFrame(rows)
    df['class_ok'] = df.juice_ok & (df.state_turbid == (df.mixing == 'stirred'))
    return df


def pairs(df):
    by_id = df.set_index('capture_id')
    for cid, u in by_id[by_id.mixing == 'unstirred'].iterrows():
        v = by_id.loc[u.pair_id]
        assert v.pair_id == cid and v.mixing == 'stirred'
        assert (u.juice, u.conc) == (v.juice, v.conc)
        yield u, v


def mixing_errors(df):
    # Includes incorrect state predictions: this tests the effect of stirring.
    rows = [(u.juice, abs(u.conc_pred-u.conc), abs(v.conc_pred-v.conc)) for u, v in pairs(df)]
    complete = pd.DataFrame(rows, columns=['juice', 'before', 'after']).dropna()
    def stats(g):
        return dict(n=len(g), improved=int((g.before > g.after).sum()),
                    mae_before=float(g.before.mean()), mae_after=float(g.after.mean()))
    return {'overall': stats(complete), **{j: stats(g) for j,g in complete.groupby('juice')}}


def orange_comparison():
    model = json.loads((M.HERE/'firmware/AS7343_Standalone/model.json').read_text())
    rows = []
    for session, cid in [('20261210_110527_208346', 'C0008'), (SESSION, 'C0037')]:
        A = M.capture(session, cid, M.REF_FIXED)['A']
        p = M.predict(A, model)
        row = dict(session=session, capture=cid, predicted=model['classes'][p['cls']], estimate=p['conc'])
        for state in ('clear', 'turbid'):
            idx = model['classes'].index(f'Orange ({state})')
            row[state] = M.quantify(A, idx, model)['conc']
        rows.append(row)
    return rows


def summarise(df):
    def block(g):
        e = (g.conc_pred - g.conc)[g.class_ok].dropna()
        return dict(n=len(g), juice_ok=int(g.juice_ok.sum()), class_ok=int(g.class_ok.sum()), n_conc=len(e), rmse=rmse(e) if len(e) else None, bias=float(e.mean()) if len(e) else None)
    main, un = df[df.mixing != 'unstirred'], df[df.mixing == 'unstirred']
    ratio = un.conc_pred/un.conc
    raw = main[main.class_ok]
    return dict(all_captures=dict(n=len(df), juice_ok=int(df.juice_ok.sum()), class_ok=int(df.class_ok.sum())),
                mixing=mixing_errors(df), orange_50=orange_comparison(),
                rmse_as_recorded=rmse(raw.conc_pred-raw.recorded_conc),
                main={**block(main), 'wilson95': wilson(int(main.class_ok.sum()), len(main))},
                by_juice={j: block(g) for j, g in main.groupby('juice')},
                unstirred={**block(un), 'classed_turbid': int(un.state_turbid.sum()), 'read_over_prepared': sorted(ratio.round(3))},
                unstirred_by_juice={j: block(g) for j, g in un.groupby('juice')})


def figure(df):
    import report_figures as R
    from matplotlib.lines import Line2D
    plt = R.plt; fig, axs = plt.subplots(1, 4, figsize=(R.FULL, 2.25), sharex=True, sharey=True)
    for ax, j in zip(axs, ['Apple', 'Blackcurrant', 'Orange', 'Pineapple']):
        g = df[(df.juice == j) & df.conc_pred.notna()]; cloudy = j in ('Orange', 'Pineapple')
        col, mk = (R.C2, 's') if cloudy else (R.C1, 'o')
        ax.plot([0, 100], [0, 100], color=R.INK2, lw=0.8, zorder=1)
        for mix in ('unstirred', 'stirred', 'clear'):
            h = g[g.mixing == mix]; dx = h.groupby('conc').cumcount()*2.4 - (h.groupby('conc').conc.transform('size')-1)*1.2
            kw = dict(mfc='white', mew=1.1) if mix == 'unstirred' else dict(mew=0.6, mec='white')
            ax.plot(h.conc + dx, h.conc_pred, mk, color=col if mix != 'unstirred' else None, ms=5.2, ls='', zorder=3,
                    **(dict(kw, mec=col) if mix == 'unstirred' else kw))
        m = df[(df.juice == j) & (df.mixing != 'unstirred')]; e = (m.conc_pred - m.conc)[m.class_ok].dropna()
        for c in m[m.conc_pred.isna()].conc: ax.plot(c + (3.2 if c in g.conc.values and j == 'Apple' else 0), 3, 'x', color=R.INK, ms=4.5, mew=1.2, clip_on=False, zorder=4)
        ax.set_title(j, loc='left'); ax.text(0.04, 0.97, f'RMSE {rmse(e):.1f} points', transform=ax.transAxes, va='top', fontsize=7.5)
        ax.set(xlim=(0, 104), ylim=(0, 112)); ax.set_xticks([10, 30, 50, 70, 90]); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_xlabel('Prepared (%)')
    axs[0].set_ylabel('Estimated (%)')
    H = [Line2D([], [], ls='', marker='o', color=R.C1, ms=5), Line2D([], [], ls='', marker='s', color=R.C2, ms=5),
         Line2D([], [], ls='', marker='s', mec=R.C2, mfc='white', mew=1.1, ms=5), Line2D([], [], ls='', marker='x', color=R.INK, ms=5, mew=1.2)]
    fig.legend(H, ['Apple / blackcurrant', 'Turbid (stirred)', 'Clear (settled)', 'No result'], loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(w_pad=0.5, rect=(0, 0, 1, 0.95)); R.save(fig, 'fig_independent_test')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    df = predict_all(); s = summarise(df)
    df.to_csv(OUT/'captures.csv', index=False); json.dump(s, open(OUT/'summary.json', 'w'), indent=1)
    print(json.dumps(s, indent=1)); figure(df)
