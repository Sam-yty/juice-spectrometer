"""Supporting frame-weighted checks and measurements for the report figures.
For the main grouped capture analysis, run software/capture_analysis.py after this script.

Data: every capture of the four juices that was measured in a known state (60 captures, 720 frames): the 57 training
captures of onboard_model.py plus three later captures of stirred juice (EXTRA). Raw data are only read.

A "cup" is one juice, state and concentration. Two cups were captured twice; their captures stay together. Each cup in
turn is withheld with ALL its frames, the algorithm of onboard_model.py is refitted on the frames of the other cups
(centroids, pineapple/orange threshold, calibration and reject threshold), and every withheld frame is predicted. So
every frame is validated once, by a model that has seen no frame of its cup. Frames of one capture are repeated
readings, not independent samples, therefore the number of captures is always given with the number of frames.

Definitions (written to summary.json):
  juice_accuracy     frames reported as the right juice / all frames (no output counts as wrong)
  class_accuracy     frames reported as the right juice AND state / all frames
  coverage           finite model estimates (including bounds) / all frames
  rejection_rate     "not recognised" / all frames;   dilution_rate   "dilute" or "too dark" / all frames
  rmse_correct_class RMSE in the report: only predictions with correct juice AND state
  rmse_end_to_end    Diagnostic RMSE of finite estimates, calibration chosen by the PREDICTED class (as on the device)
  rmse_conditional   RMSE of the same frames when the TRUE class is given to the calibration
  wrong_class_share  readings calibrated with the wrong class / readings with a concentration
  wrong_class_error  their share of the squared error of these readings
Concentrations are percentages of the stock juice, so RMSE is in percentage points.

Robustness (the training data are never changed):
  noise    white Gaussian noise, SD 0.01 in A, added to each band of the withheld frames; 100 repeats with a fixed seed.
           The spread over repeats is Monte Carlo variability, not the uncertainty for new samples.
  offset   the same offset added to all bands of the withheld frames, as a wrong blank would do.
Repeat captures: 12 captures of four of the same cups' tubes, measured in a later session against the stored blank and
predicted by the deployed model (0xEB03E674). They test repeatability; they are not an independent validation set.

Usage:  py -3.10 software/validation.py      -> results/validation/{frames.csv, captures.csv, noise_runs.csv, noise_wrong_class.csv,
                                       offsets.csv, repeat_captures.csv, summary.json}      (about 1 min)
"""
import json
import warnings
import numpy as np
import pandas as pd
import onboard_model as M

warnings.filterwarnings('ignore', message='Polyfit may be poorly conditioned')   # bands that fit_frames() then removes
OUT = M.HERE/'results'/'validation'
EXTRA = [('20261208_152958_762418', 'C0001', ('Orange', 'turbid')), ('20261208_152958_762418', 'C0002', ('Pineapple', 'turbid')),
         ('20261208_152958_762418', 'C0003', ('Pineapple', 'turbid'))]      # stirred (confirmed by the operator)
SIGMA, REPEATS, SEED = 0.01, 100, 20261212
OFFSETS = [-0.04, -0.03, -0.02, -0.014, -0.01, 0.0, 0.01, 0.014, 0.02, 0.03, 0.04]
NAMES = [M.class_name(c) for c in M.CLASSES]


def rmse(e):
    e = np.asarray(e, float); e = e[np.isfinite(e)]
    return float(np.sqrt(np.mean(e**2))) if len(e) else float('nan')


def load_captures():
    caps = M.load_training() + [M.capture(s, c, M.REF_1208, k) for s, c, k in EXTRA]
    for s in caps:
        x = M.frames(*s['spec'].split(':'))[M.RAW].values.astype(float); d, w = M.ref_frames(s['ref'])
        s['F'] = [M.absorbance(x[i:i+1], d, w)[0] for i in range(len(x))]
        s['cup'] = (s['cls'], s['conc'])
    return caps


def reject_threshold(train):
    """The rule of onboard_model.main(), applied to the training captures of one fold only."""
    a = []
    for j, s in enumerate(train):
        p = M.predict(s['A'], M.fit(train[:j] + train[j+1:]))
        if p['type_status'] in (0, 4): a.append(p['angles'][M.CLASSES.index(s['cls'])])
    return float(M.REJECT_FACTOR*max(a))


def fit_frames(train):
    """onboard_model.fit() on the frames of the training captures. Its rule "a calibration band needs CAL_MIN_POINTS
    usable points" counts captures on the device, so a band is kept here only if that many CAPTURES are usable."""
    m = M.fit([dict(cls=s['cls'], conc=s['conc'], A=a) for s in train for a in s['F']], reject_threshold(train))
    for k, c in enumerate(M.CLASSES):
        n = {cv['nm']: sum(bool(np.isfinite(s['A'][cv['ch']]) and s['A'][cv['ch']] <= M.A_FIT_MAX) for s in train if s['cls'] == c)
             for cv in m['cal'][k]}
        m['cal'][k] = [cv for cv in m['cal'][k] if n[cv['nm']] >= M.CAL_MIN_POINTS]
        assert m['cal'][k], c
    return m


def folds(caps):
    """[(model, withheld captures)], one per cup."""
    out = []
    for cup in dict.fromkeys(s['cup'] for s in caps):
        train = [s for s in caps if s['cup'] != cup]
        out.append((fit_frames(train), [s for s in caps if s['cup'] == cup]))
    return out


def evaluate(A, s, m):
    p = M.predict(A, m); own = M.CLASSES.index(s['cls']); q = M.quantify(A, own, m)
    reported = p['type_status'] == 0
    has = reported and np.isfinite(p['conc'])
    outcome = (m['classes'][p['cls']] if reported else 'rejected' if p['type_status'] == 1 else
               'too weak' if p['type_status'] == 2 else 'dilute')
    return dict(spec=s['spec'], cls=NAMES[own], juice=s['cls'][0], conc=s['conc'], outcome=outcome, angle=p['angle'],
                juice_ok=bool(reported and m['juices'][p['juice']] == s['cls'][0]), class_ok=bool(reported and p['cls'] == own),
                status=M.CONC_STATUS[p["conc_status"]] if reported else "NO_ID",
                conc_pred=p['conc'] if has else np.nan, conc_true_class=q['conc'])


def metrics(f):
    g = f.groupby('spec'); e = f.conc_pred - f.conc
    return dict(frames=len(f), captures=int(g.ngroups), juice_frames_correct=int(f.juice_ok.sum()),
                juice_accuracy=float(f.juice_ok.mean()), class_accuracy=float(f.class_ok.mean()),
                captures_correct_majority=int((g.juice_ok.mean() > 0.5).sum()), coverage=float(f.conc_pred.notna().mean()),
                rejection_rate=float((f.outcome == 'rejected').mean()), dilution_rate=float((f.outcome == 'dilute').mean()),
                rmse_correct_class=rmse(e[f.class_ok]), rmse_end_to_end=rmse(e), rmse_right_juice_only=rmse(e[f.juice_ok]),
                rmse_conditional=rmse((f.conc_true_class - f.conc)[f.conc_pred.notna()]),
                wrong_class_share=float((~f.class_ok[f.conc_pred.notna()]).mean()),
                wrong_class_error=float((e[~f.class_ok]**2).sum()/(e**2).sum()), bias_end_to_end=float(e.mean()))


def wilson(k, n, z=1.96):
    p = k/n; c = p + z*z/2/n; h = z*np.sqrt(p*(1 - p)/n + z*z/4/n/n)
    return [float((c - h)/(1 + z*z/n)), float((c + h)/(1 + z*z/n))]


def run(fs, change=lambda a: a, average=False):
    rows = []
    for m, held in fs:
        for s in held:
            X = [change(a) for a in s['F']]
            if average: X = [np.mean(X, 0)]
            rows += [evaluate(a, s, m) | dict(frame=k) for k, a in enumerate(X)]
    return pd.DataFrame(rows)


def repeat_captures():
    """12 captures of four tubes in a later session, stored blank, deployed model. Two blanks are compared."""
    model = json.load(open(M.HERE/'firmware'/'AS7343_Standalone'/'model.json')); flags = M.load_flags(); rows = []
    short = {'O': 'Orange', 'P': 'Pineapple', 'BC': 'Blackcurrant', 'B': 'Blackcurrant'}
    for (sess, cid), f in flags.items():
        if not sess.startswith('20261210') or f['flag'] not in ('ok_stirred', 'not_affected_clear'): continue
        x = M.frames(sess, cid); lab = str(x.juice.iloc[0])
        juice = ('Pineapple' if 'Pineapple' in f['note'][:20] else 'Orange') if lab == 'Test' else short.get(lab, lab)
        r = dict(spec=f'{sess}:{cid}', juice=juice, conc=float(f['concentration_pct']))
        for tag, ref in (('', M.REF_FIXED), ('_other_blank', M.REF_1208)):
            p = M.predict(M.capture(sess, cid, ref)['A'], model)
            r['conc_pred'+tag] = p['conc']; r['juice_ok'+tag] = p['type_status'] == 0 and model['juices'][p['juice']] == juice
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    caps = load_captures(); fs = folds(caps)
    thr = [m['ANGLE_REJECT_DEG'] for m, _ in fs]
    S = dict(cups=len(fs), reject_threshold_per_fold=[min(thr), max(thr)], sigma=SIGMA, repeats=REPEATS, seed=SEED)

    raw = run(fs); raw.to_csv(OUT/'frames.csv', index=False, float_format='%.6g')
    S['raw'] = metrics(raw); S['raw_by_class'] = {c: metrics(g) for c, g in raw.groupby('cls')}
    cap = run(fs, average=True); cap.to_csv(OUT/'captures.csv', index=False, float_format='%.6g')
    S['raw_capture_means'] = metrics(cap)
    S['captures_correct_95ci_wilson'] = wilson(int(cap.juice_ok.sum()), len(caps))
    S['capture_status'] = cap.status.value_counts().to_dict()
    # Simulated common shifts, including the extremes observed on water reinsertion.
    shifts = []
    for delta in sorted(set(OFFSETS + [-0.038])):
        g = run(fs, lambda a: a + delta, average=True)
        shifts.append(dict(offset=delta, correct=int(g.class_ok.sum()), finite=int(g.conc_pred.count()),
                           numeric=int((g.status == 'OK').sum()), rmse=rmse(g.conc_pred-g.conc),
                           rmse_correct_class=rmse((g.conc_pred-g.conc)[g.class_ok]),
                           **{f'ok {c}': float(h.juice_ok.mean()) for c,h in g.groupby('cls')}))
    pd.DataFrame(shifts).to_csv(OUT/'capture_offsets.csv', index=False, float_format='%.8g')
    S['raw_failures'] = raw[~raw.juice_ok].groupby(['cls', 'conc', 'outcome']).size().rename('frames').reset_index().to_dict('records')

    rng = np.random.default_rng(SEED); runs = []; runs_avg = []; pool = []
    for k in range(REPEATS):
        f = run(fs, lambda a: a + rng.normal(0, SIGMA, 12)); runs.append(metrics(f) | dict(repeat=k)); pool.append(f)
        runs_avg.append(metrics(run(fs, lambda a: a + rng.normal(0, SIGMA, 12), average=True)))
    runs = pd.DataFrame(runs); runs.to_csv(OUT/'noise_runs.csv', index=False, float_format='%.6g')
    pool = pd.concat(pool); num = runs.select_dtypes('number').drop(columns='repeat')
    S['noise_single_frame'] = dict(mean=num.mean().to_dict(), mc_sd=num.std().to_dict())
    av = pd.DataFrame(runs_avg); S['noise_frames_averaged'] = dict(mean=av.mean().to_dict(), mc_sd=av.std().to_dict())
    S['noise_by_class'] = {c: metrics(g) for c, g in pool.groupby('cls')}
    w = pool[pool.conc_pred.notna()].assign(e2=lambda d: (d.conc_pred - d.conc)**2); tot = w.e2.sum(); w = w[~w.class_ok]
    g = w.groupby(['cls', 'conc', 'outcome'])
    g.agg(readings=('e2', 'size'), median_reported=('conc_pred', 'median'), share_of_squared_error=('e2', lambda v: v.sum()/tot)
          ).sort_values('share_of_squared_error', ascending=False).to_csv(OUT/'noise_wrong_class.csv', float_format='%.4g')
    S['noise_pooled'] = metrics(pool)
    pool.groupby(['cls', 'conc']).agg(juice_ok=('juice_ok', 'mean'), n=('juice_ok', 'size')).to_csv(OUT/'noise_by_cup.csv', float_format='%.4g')
    pool.groupby(['cls', 'outcome']).size().unstack(fill_value=0).div(pool.groupby('cls').size(), axis=0).to_csv(OUT/'noise_confusion.csv', float_format='%.5g')

    off = []
    for o in OFFSETS:
        f = run(fs, lambda a: a + o); off.append(dict(offset=o) | metrics(f))
        off[-1].update({f'ok {c}': float(g.juice_ok.mean()) for c, g in f.groupby('cls')})
    off = pd.DataFrame(off); off.to_csv(OUT/'offsets.csv', index=False, float_format='%.6g')
    assert off.loc[off.offset == 0, 'juice_frames_correct'].item() == S['raw']['juice_frames_correct']   # zero change = baseline

    r = repeat_captures(); r.to_csv(OUT/'repeat_captures.csv', index=False, float_format='%.6g')
    e = r.conc_pred - r.conc; g = r.assign(e=e, e2=r.conc_pred_other_blank - r.conc_pred).groupby(['juice', 'conc'])
    t = g.agg(n=('e', 'size'), mean=('conc_pred', 'mean'), sd=('conc_pred', 'std'), bias=('e', 'mean'), shift_other_blank=('e2', 'mean')).reset_index()
    S['repeat_captures'] = dict(n=len(r), juice_correct=int(r.juice_ok.sum()), rmse_capture_weighted=rmse(e),
                                rmse_combination_weighted=rmse(t.bias), bias=float(e.mean()), table=t.astype(object).where(t.notna(), None).to_dict('records'))
    (OUT/'summary.json').write_text(json.dumps(S, indent=1, default=float, allow_nan=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in S.items()}, indent=1, default=float)); print(off.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
