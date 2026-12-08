"""On-board (Arduino) juice algorithm: Python reference implementation, training and evaluation.

The firmware AS7343_Standalone/juice_algo.h implements the SAME steps; this file is the reference
that the C++ port is tested against (host test and on-device SELFTEST).

Algorithm (all steps are simple enough for the Nano 33 BLE):
 1. Absorbance: identical to collect.analyse()/analyse_capture.calibrate(): per-frame
    T = (x - mean dark) / (mean water - mean dark), validity rule 5 x dark SD and 95 % of full scale,
    A = mean over frames of -log10(T); a channel is used only if valid in every frame.
 2. Juice type: spectral angle between the sample's absorbance shape (9 channels, 425-690 nm) and
    each juice's centroid shape. Beer-Lambert: A(l) = eps(l) c L, so dilution scales the vector but
    keeps its direction; the angle is independent of concentration. Channels with A > A_SHAPE_MAX
    (stray-light region) or invalid are dropped and the angle is computed on the remaining subset.
    Smallest angle wins; above ANGLE_REJECT_DEG the result is "not recognised".
 3. Concentration: per juice, A(c) quadratic calibration at several wavelengths (points with
    A <= A_FIT_MAX), inverted on its increasing branch; the estimates are averaged.

Usage:
  python onboard_model.py            # train on the 12-04 set, LOO-evaluate, write model.h/model.json
"""
import json
import zlib
from datetime import datetime
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
W = np.array([405, 425, 450, 475, 515, 550, 555, 600, 640, 690, 745, 855])
GAIN, ATIME, ASTEP = 256, 99, 599
LIMIT = 0.95*min(65535, (ATIME+1)*(ASTEP+1))
SHAPE_NM = [425, 450, 475, 515, 550, 555, 600, 640, 690]
SHAPE_IDX = [list(W).index(w) for w in SHAPE_NM]
A_SHAPE_MAX = 1.5      # above this the apparent A is stray-light limited (orange: curvature above ~1)
A_FIT_MAX = 1.0        # calibration points / sample channels used for concentration
A_MIN_SIGNAL = 0.02    # provisional: below this the shape is dominated by noise/reference drift
MIN_SHAPE_CH = 5
REJECT_FACTOR = 1.25   # reject threshold = factor x largest leave-one-out own-class angle (rule fixed in advance)
LABELS = {'Apple': 'Apple', 'Pineapple': 'Pineapple', 'Orange': 'Orange', 'B': 'Blackcurrant'}
CAL_NM = {'Apple': [425, 450, 475, 515], 'Pineapple': [425, 450, 475, 515],
          'Orange': [515, 550, 600, 640, 690], 'Blackcurrant': [450, 475, 515, 550]}
TYPE_STATUS = ['OK', 'NOT_RECOGNISED', 'TOO_WEAK', 'TOO_FEW_CHANNELS']
CONC_STATUS = ['OK', 'ABOVE_RANGE', 'BELOW_RANGE', 'TOO_CONCENTRATED', 'NOT_AVAILABLE']


# ---------------------------------------------------------------- algorithm (mirrored in C++)
def absorbance(xs, xd, xw):
    """xs/xd/xw: (frames, 12) raw counts of sample/dark/water. Returns A (NaN if invalid), good mask."""
    xs, xd, xw = (np.asarray(a, dtype=float) for a in (xs, xd, xw))
    dm = xd.mean(0); noise = np.maximum(xd.std(0, ddof=1), 1)
    r = xw.mean(0) - dm; sig = xs - dm
    ok = (r > 5*noise) & (sig > 5*noise) & (xs < LIMIT) & (xw.max(0) < LIMIT) & (xd.max(0) < LIMIT)
    good = ok.all(0)
    with np.errstate(divide='ignore', invalid='ignore'):
        A = -np.log10(sig/r)
    return np.where(good, A.mean(0), np.nan), good


def classify(A, model):
    A = np.asarray(A, dtype=float)
    a = A[SHAPE_IDX]
    use = np.isfinite(a) & (a <= model['A_SHAPE_MAX'])
    out = dict(type_status=0, cls=-1, second=-1, angle=np.nan, angle2=np.nan, n_shape=int(use.sum()),
               angles=[np.nan]*len(model['classes']))
    if use.sum() < model['MIN_SHAPE_CH']:
        out['type_status'] = 3; return out
    angles = []
    for c in model['centroids']:
        c = np.asarray(c)[use]; v = a[use]
        cos = np.dot(v, c)/np.sqrt(np.dot(v, v)*np.dot(c, c))
        angles.append(float(np.degrees(np.arccos(np.clip(cos, -1, 1)))))
    order = np.argsort(angles, kind='stable')
    out.update(angles=angles, cls=int(order[0]), second=int(order[1]), angle=angles[order[0]], angle2=angles[order[1]])
    if np.max(a[use]) < model['A_MIN_SIGNAL']: out['type_status'] = 2
    elif out['angle'] > model['ANGLE_REJECT_DEG']: out['type_status'] = 1
    return out


def invert(p2, p1, p0, a):
    """Concentration on the increasing branch of A = p2 c^2 + p1 c + p0 (NaN if none)."""
    if abs(p2) < 1e-12:
        return (a-p0)/p1 if p1 > 0 else np.nan
    disc = p1*p1 - 4*p2*(p0-a)
    if disc < 0: return np.nan
    return (-p1 + np.sqrt(disc))/(2*p2)


def quantify(A, cls, model):
    out = dict(conc_status=4, conc=np.nan, spread=np.nan, n_conc=0, per_nm={})
    if cls < 0: return out
    A = np.asarray(A, dtype=float)
    est, dense = [], False
    for cv in model['cal'][cls]:
        a = A[cv['ch']]
        if not np.isfinite(a): continue
        if a > model['A_FIT_MAX']: dense = True; continue
        c = invert(cv['p2'], cv['p1'], cv['p0'], a)
        if np.isfinite(c): est.append(c); out['per_nm'][cv['nm']] = c
    if not est:
        out['conc_status'] = 3 if dense else 4; return out
    lo, hi = model['conc_min'][cls], model['conc_max'][cls]; span = hi-lo
    c = float(np.mean(est))
    out.update(conc=c, spread=float(np.max(est)-np.min(est)), n_conc=len(est), conc_status=0)
    if c > hi + .1*span: out['conc_status'] = 1
    elif c < lo - .1*span: out['conc_status'] = 2
    return out


def predict(A, model):
    t = classify(A, model)
    q = quantify(A, t['cls'] if t['type_status'] == 0 else -1, model)
    return {**t, **q}


# ---------------------------------------------------------------- training
def unit(v): return v/np.linalg.norm(v)


def fit(samples, base=None):
    """samples: list of dict(cls_name, conc, A). Returns a model dict (reject threshold/RMSE added later)."""
    classes = list(dict.fromkeys(s['cls_name'] for s in samples)) if base is None else base['classes']
    model = dict(classes=classes, SHAPE_NM=SHAPE_NM, SHAPE_IDX=SHAPE_IDX, A_SHAPE_MAX=A_SHAPE_MAX,
                 A_FIT_MAX=A_FIT_MAX, A_MIN_SIGNAL=A_MIN_SIGNAL, MIN_SHAPE_CH=MIN_SHAPE_CH,
                 ANGLE_REJECT_DEG=np.inf if base is None else base['ANGLE_REJECT_DEG'],
                 centroids=[], cal=[], conc_min=[], conc_max=[], n_centroid=[])
    for k in classes:
        ss = [s for s in samples if s['cls_name'] == k]
        full = [s for s in ss if (np.isfinite(s['A'][SHAPE_IDX]) & (s['A'][SHAPE_IDX] <= A_SHAPE_MAX)).all()]
        if len(full) < 3: raise ValueError(f'{k}: fewer than 3 samples with all shape channels usable')
        model['centroids'].append(unit(np.mean([unit(s['A'][SHAPE_IDX]) for s in full], 0)).tolist())
        model['n_centroid'].append(len(full))
        c_all = np.array([s['conc'] for s in ss])
        model['conc_min'].append(float(c_all.min())); model['conc_max'].append(float(c_all.max()))
        curves = []
        for nm in CAL_NM[k]:
            ch = list(W).index(nm)
            y = np.array([s['A'][ch] for s in ss]); use = np.isfinite(y) & (y <= A_FIT_MAX)
            if use.sum() < 5: continue
            c, yy = c_all[use], y[use]
            p2, p1, p0 = np.polyfit(c, yy, 2)
            if not (2*p2*c.min()+p1 > 0 and 2*p2*c.max()+p1 > 0):   # not monotonic over the data: use a line
                p1, p0 = np.polyfit(c, yy, 1); p2 = 0.0
            curves.append(dict(nm=nm, ch=ch, p2=float(p2), p1=float(p1), p0=float(p0), n=int(use.sum()),
                               c_lo=float(c.min()), c_hi=float(c.max())))
        if not curves: raise ValueError(f'{k}: no usable calibration wavelength')
        model['cal'].append(curves)
    return model


def load_training():
    """12-04 training set as decided on 2026-12-04: dark R_DARK + newest water C0004 for every capture."""
    import sys
    argv = sys.argv; sys.argv = sys.argv[:1]
    import analyse_series as S
    import evaluate_discrimination as E
    sys.argv = argv
    S.REF_OVERRIDE['dark'] = S.frames(f'{E.N}:R_DARK', 'dark')
    S.REF_OVERRIDE['water'] = S.frames(f'{E.N}:C0004', 'water')
    ref_frames = (S.REF_OVERRIDE['dark'][[f'raw_{w}' for w in W]].values.astype(float),
                  S.REF_OVERRIDE['water'][[f'raw_{w}' for w in W]].values.astype(float),
                  str(S.REF_OVERRIDE['dark'].timestamp.iloc[0]), str(S.REF_OVERRIDE['water'].timestamp.iloc[0]))
    exclude = {f'{E.Q}:C0003': 'Pineapple 100 %: ~2x above dilution line (different stock?)',
               f'{E.Q}:C0001': 'Pineapple 10 %: flat ~60 % T at all wavelengths (bubble/obstruction)'}
    train, excluded = [], []
    for j, specs in E.SETS.items():
        for spec in specs:
            r = S.load(spec)
            s = dict(spec=spec, cls_name=LABELS[j], sample=r['sample'], conc=r['conc'], A=r['A'])
            (excluded if spec in exclude else train).append({**s, 'why': exclude.get(spec, '')})
    S.REF_OVERRIDE.clear()
    return train, excluded, f'{E.N}:R_DARK', f'{E.N}:C0004', ref_frames


def ref_stats(xd, xw):
    """Fixed blank for the firmware: the statistics juice_algo.h juiceRefStats() would compute."""
    return dict(dark_mean=xd.mean(0).tolist(), dark_noise=np.maximum(xd.std(0, ddof=1), 1).tolist(),
                dark_max=xd.max(0).tolist(), water_mean=xw.mean(0).tolist(), water_max=xw.max(0).tolist(),
                n_dark=len(xd), n_water=len(xw))


def load_external():
    """Captures NOT used for training, each with its own references."""
    from analyse_capture import load_capture, calibrate, RAW
    specs = [('20261202_111703_892421', 'C0003', 'out-of-library'), ('20261202_123043_716219', 'C0004', 'out-of-library'),
             ('20261202_123043_716219', 'C0001', 'out-of-library (dye)'),
             ('20261201_135312_766244', 'C0003', 'in-library, other day, own references'),
             ('20261204_163706_525857', 'C0001', 'unlabelled unknown')]
    out = []
    for sess, cid, role in specs:
        s, d, w, ref = load_capture(sess, cid)
        A, good = absorbance(s[RAW].values, d[RAW].values, w[RAW].values)
        _, _, A2, ok = calibrate(s, d, w)          # consistency check against the existing pipeline
        A2 = np.where(ok.all(0), np.nanmean(A2, 0), np.nan)
        assert np.allclose(A, A2, equal_nan=True), f'{sess}:{cid} absorbance mismatch'
        m = s.iloc[0]
        out.append(dict(spec=f'{sess}:{cid}', cls_name=str(m.juice), sample=str(m.sample_id),
                        conc=float(m.concentration_pct), A=A, role=role))
    return out


def model_id(model):
    keep = {k: v for k, v in model.items() if k not in ('model_id', 'meta', 'selftest')}
    return zlib.crc32(json.dumps(keep, sort_keys=True, default=float).encode()) & 0xFFFFFFFF


def cf(x):
    """C float literal."""
    if not np.isfinite(x): return 'NAN'
    s = f'{x:.9g}'
    return s + ('f' if ('.' in s or 'e' in s) else '.0f')


def write_header(model, path):
    k = len(model['classes']); ncal = max(len(c) for c in model['cal'])
    L = [f"// GENERATED by onboard_model.py on {model['meta']['created']} -- do not edit by hand.",
         f"// Training: {model['meta']['training']}",
         f"// References: dark {model['meta']['dark']}, water {model['meta']['water']}",
         f"// Excluded: {model['meta']['excluded']}",
         '#pragma once', '#include <stdint.h>', '#include <math.h>', '',
         f"#define MODEL_ID 0x{model['model_id']:08X}UL",
         f'#define N_CLASSES {k}', f'#define N_SHAPE {len(SHAPE_IDX)}', f'#define MAX_CAL {ncal}',
         f"static const char *const CLASS_NAMES[N_CLASSES] = {{{', '.join(chr(34)+c+chr(34) for c in model['classes'])}}};",
         f"static const uint8_t SHAPE_IDX[N_SHAPE] = {{{', '.join(map(str, SHAPE_IDX))}}};",
         f"static const double A_SHAPE_MAX = {model['A_SHAPE_MAX']!r}, A_FIT_MAX = {model['A_FIT_MAX']!r}, A_MIN_SIGNAL = {model['A_MIN_SIGNAL']!r};",
         f"static const uint8_t MIN_SHAPE_CH = {model['MIN_SHAPE_CH']};",
         f"static const double ANGLE_REJECT_DEG = {model['ANGLE_REJECT_DEG']!r};",
         'static const double CENTROID[N_CLASSES][N_SHAPE] = {']
    L += ['  {' + ', '.join(f'{v!r}' for v in c) + '},' for c in model['centroids']] + ['};']
    L += ['struct CalCurve { uint8_t ch; double p2, p1, p0; };',
          f"static const uint8_t N_CAL[N_CLASSES] = {{{', '.join(str(len(c)) for c in model['cal'])}}};",
          'static const CalCurve CAL[N_CLASSES][MAX_CAL] = {']
    for curves in model['cal']:
        items = [f"{{{c['ch']}, {c['p2']!r}, {c['p1']!r}, {c['p0']!r}}}" for c in curves]
        items += ['{0, 0.0, 0.0, 0.0}']*(ncal-len(curves))
        L.append('  {' + ', '.join(items) + '},')
    rs = model['ref']
    L += ['};',
          f"// Stored blank, the device default (a new one can be measured from the phone, RAM only): dark {model['meta']['dark']} "
          f"({model['meta']['dark_time']}), water {model['meta']['water']} ({model['meta']['water_time']}).",
          'static const RefStats FIXED_REF = {'] + \
         [f"  {{{', '.join(repr(float(v)) for v in rs[k])}}}," for k in ('dark_mean', 'dark_noise', 'dark_max', 'water_mean', 'water_max')] + \
         ['};',
          f"static const double CONC_MIN[N_CLASSES] = {{{', '.join(repr(v) for v in model['conc_min'])}}};",
          f"static const double CONC_MAX[N_CLASSES] = {{{', '.join(repr(v) for v in model['conc_max'])}}};",
          f"static const double CONC_LOO_RMSE[N_CLASSES] = {{{', '.join(repr(v) for v in model['conc_loo_rmse'])}}};",
          '// Self-test vectors: A per channel (NAN = invalid) and the Python reference results.',
          f"#define N_SELFTEST {len(model['selftest'])}",
          'struct SelfTest { const char *name; double A[12]; int8_t type_status, cls; double angle; int8_t conc_status; double conc; };',
          'static const SelfTest SELFTEST[N_SELFTEST] = {']
    for t in model['selftest']:
        L.append(f"  {{\"{t['name']}\", {{{', '.join('NAN' if not np.isfinite(v) else repr(float(v)) for v in t['A'])}}}, "
                 f"{t['type_status']}, {t['cls']}, {t['angle'] if np.isfinite(t['angle']) else 'NAN'}, "
                 f"{t['conc_status']}, {t['conc'] if np.isfinite(t['conc']) else 'NAN'}}},")
    L += ['};', '']
    path.write_text('\n'.join(L), encoding='utf-8')


def main():
    import pandas as pd
    train, excluded, dark, water, (xd, xw, dark_time, water_time) = load_training()
    external = load_external()
    out = HERE/'analysis_results'/f"onboard_model_{datetime.now():%Y%m%d}"
    out.mkdir(parents=True, exist_ok=True)

    # Leave-one-out: refit everything without sample i (threshold kept infinite here).
    full0 = fit(train)
    classes = full0['classes']
    loo = []
    for i, s in enumerate(train):
        m = fit(train[:i] + train[i+1:], base={'classes': classes, 'ANGLE_REJECT_DEG': np.inf})
        p = predict(s['A'], m)
        own = classes.index(s['cls_name'])
        q_true = quantify(s['A'], own, m)
        loo.append(dict(spec=s['spec'], juice=s['cls_name'], sample=s['sample'], conc=s['conc'],
                        A450=s['A'][2], n_shape=p['n_shape'], type_status_noreject=TYPE_STATUS[p['type_status']],
                        predicted=classes[p['cls']] if p['cls'] >= 0 else '', angle_best=p['angle'],
                        angle_own=p['angles'][own], angle_nearest_other=min(a for j, a in enumerate(p['angles']) if j != own),
                        conc_pred_true_class=q_true['conc'], conc_err=q_true['conc']-s['conc'],
                        conc_status_true_class=CONC_STATUS[q_true['conc_status']], n_conc=q_true['n_conc'],
                        **{f'angle_{c}': a for c, a in zip(classes, p['angles'])}))
    loo = pd.DataFrame(loo)
    strong = loo[loo.type_status_noreject != 'TOO_WEAK']
    reject = float(REJECT_FACTOR*strong.angle_own.max())
    loo['correct'] = loo.predicted == loo.juice
    loo['rejected_at_threshold'] = loo.angle_best > reject
    loo.to_csv(out/'type_and_conc_loo.csv', index=False, float_format='%.5g')

    rmse = []
    for k in classes:
        e = loo[(loo.juice == k) & (loo.conc_status_true_class.isin(['OK', 'ABOVE_RANGE', 'BELOW_RANGE']))].conc_err
        rmse.append(float(np.sqrt(np.mean(e**2))))

    model = fit(train)
    model.update(ANGLE_REJECT_DEG=reject, conc_loo_rmse=rmse, ref=ref_stats(xd, xw))
    # External captures and selftest vectors with the final model.
    ext_rows = []
    for e in external + [dict(x, role='excluded from training: ' + x['why']) for x in excluded]:
        p = predict(e['A'], model)
        ext_rows.append(dict(spec=e['spec'], role=e['role'], label=e['cls_name'], sample=e['sample'], conc=e['conc'],
                             type_status=TYPE_STATUS[p['type_status']],
                             predicted=classes[p['cls']] if p['cls'] >= 0 else '', angle=p['angle'], angle2=p['angle2'],
                             conc_pred=p['conc'], conc_status=CONC_STATUS[p['conc_status']], n_shape=p['n_shape']))
    ext = pd.DataFrame(ext_rows); ext.to_csv(out/'external_tests.csv', index=False, float_format='%.5g')

    pick = {'Apple_005', 'Apple_010', 'Pineapple_005', 'Orange_001', 'Orange_006', 'B_003'}
    tests = [s for s in train if s['sample'] in pick] + [e for e in external if e['sample'] in ('Grape_002', 'Blue_001')]
    model['selftest'] = []
    for t in tests:
        p = predict(t['A'], model)
        model['selftest'].append(dict(name=f"{t['sample']}", A=[float(v) for v in t['A']], type_status=p['type_status'],
                                      cls=p['cls'], angle=p['angle'], conc_status=p['conc_status'], conc=p['conc']))
    model['meta'] = dict(created=datetime.now().isoformat(timespec='seconds'),
                         training=f"{len(train)} captures from evaluate_discrimination.SETS (12-04)",
                         dark=dark, water=water, dark_time=dark_time, water_time=water_time, excluded='; '.join(f"{x['spec']} ({x['why']})" for x in excluded),
                         reject_rule=f'{REJECT_FACTOR} x max LOO own-class angle ({strong.angle_own.max():.3f} deg)',
                         blackcurrant_units='as entered in collect.py (% v/v) - to be confirmed')
    model['model_id'] = model_id(model)
    sk = HERE/'AS7343_Standalone'; sk.mkdir(exist_ok=True)
    (sk/'model.json').write_text(json.dumps(model, indent=1, default=float), encoding='utf-8')
    write_header(model, sk/'model.h')

    # Summary
    lines = [f"model_id 0x{model['model_id']:08X}; classes {classes}; centroid n {model['n_centroid']}",
             f"reject threshold {reject:.2f} deg ({model['meta']['reject_rule']})",
             'LOO type (no rejection): ' + ', '.join(f"{k} {int(g.correct.sum())}/{len(g)}" for k, g in loo.groupby('juice')),
             'LOO with rejection, rejected own samples: ' + ', '.join(f"{k} {int(g.rejected_at_threshold.sum())}" for k, g in loo.groupby('juice')),
             'LOO conc RMSE (true class, % units): ' + ', '.join(f'{k} {r:.2f}' for k, r in zip(classes, rmse))]
    for k, curves in zip(classes, model['cal']):
        lines.append(f"  {k}: " + '; '.join(f"{c['nm']} nm {'quad' if c['p2'] else 'line'} n={c['n']}" for c in curves))
    (out/'summary.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    print(loo[['juice', 'sample', 'conc', 'A450', 'predicted', 'angle_own', 'angle_nearest_other', 'conc_err']].round(3).to_string(index=False))
    print(ext.round(3).to_string(index=False))
    print(out); print(sk/'model.h')


if __name__ == '__main__':
    main()
