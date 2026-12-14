"""On-board (Arduino) juice algorithm V2.4: Python reference implementation, training and evaluation.

The firmware firmware/AS7343_Standalone/juice_algo.h implements the SAME steps; this file is the reference
that the C++ port is tested against (host test and on-device SELFTEST).

Why two steps: A(l) = pigment absorption (identifies the juice) + particle scattering (how turbid it is).
A stirred (turbid) juice is mostly scattering, which flattens the spectrum: stirred pineapple and stirred
orange are only 2.4 deg apart in spectral angle, and a model trained on clear juice reads stirred
pineapple as orange. So the model keeps one class per juice AND state, and separates pineapple from
orange with a single band ratio where their pigments differ.

Algorithm:
 1. Absorbance: identical to collect.analyse(): per-frame T = (x - mean dark) / (mean water - mean dark),
    validity rule 5 x dark SD and 95 % of full scale, A = mean over frames of -log10(T); a channel is used
    only if valid in every frame.
 2. Class (juice + state): spectral angle between the sample's absorbance shape (9 channels, 425-690 nm,
    those with A <= A_SHAPE_MAX) and each class centroid. Classes: Apple (clear), Pineapple (clear),
    Orange (clear), Blackcurrant (clear), Pineapple (turbid), Orange (turbid). Beer-Lambert: dilution scales
    the vector but keeps its direction. Smallest angle wins; above ANGLE_REJECT_DEG -> "not recognised".
 3. Pineapple vs orange: if the winner is pineapple or orange (either state), the state of the winner is
    kept and the juice is decided by R = A(475)/A(550) against a per-state threshold (midpoint between
    the two training groups). The direction is opposite in the two states (clear pineapple has the higher
    R, turbid pineapple the lower). If A(475) is invalid or above RATIO_A_MAX -> AMBIGUOUS (dilute).
 4. Concentration: per class and wavelength an inverse calibration c(A) from the points with A <= A_FIT_MAX:
    c = q2 A^2 + q1 A + q0 if that increases over the A range of the data (tangent line outside the range,
    so it never turns back); otherwise (turbid orange, whose A saturates) a piecewise-linear table through
    the mean A of each concentration, made non-decreasing by isotonic regression, end segments extended.
    Wavelengths whose fit points span less than CAL_MIN_RANGE in A are dropped (too sensitive to blank
    error). The estimates of the remaining wavelengths are averaged. (Inverse fits gave a lower leave-one-out error
    than A(c) fits for every class; the table replaced a straight-line fallback that put turbid orange
    10 % at -11 % in leave-one-out.)

Training data (chosen 2026-12-08 with the user): clear apple/pineapple/orange = 12-04 captures (stock
that had stood and settled) with the 12-04 references; blackcurrant = 12-08 series (clear juice);
turbid pineapple/orange = 12-08 stirred captures selected by data/capture_flags.csv. Unstirred 12-08
captures, the old 12-04 blackcurrant batch and the earlier external captures are test sets only.

Usage (nothing in firmware/AS7343_Standalone/ is changed unless --install is given):
  python software/onboard_model.py                          # rebuild the published model from data/training_manifest.csv
  python software/onboard_model.py --manifest my.csv        # train on your own list of captures
  python software/onboard_model.py --manifest my.csv --blank SESSION:DARK:WATER --install
Outputs go to --out (default trained_model/): model.h, model.json, summary.txt, type_and_conc_loo.csv, test_sets.csv.
Manifest: CSV, one row per capture: session, capture_id, juice, state (clear or turbid), concentration_pct,
dark_session, dark_id, water_session, water_id. A new juice is added by adding its rows to data/training_manifest.csv.
--write-default-manifest writes the list of the published model (load_training()).
"""
import argparse
import csv
import json
import shutil
import zlib
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
DATA = HERE/'data'
W = np.array([405, 425, 450, 475, 515, 550, 555, 600, 640, 690, 745, 855])
WL = list(W)
GAIN, ATIME, ASTEP = 256, 99, 599
LIMIT = 0.95*min(65535, (ATIME+1)*(ASTEP+1))
RAW = [f'raw_{w}' for w in W]
SHAPE_NM = [425, 450, 475, 515, 550, 555, 600, 640, 690]
SHAPE_IDX = [WL.index(w) for w in SHAPE_NM]
A_SHAPE_MAX = 2.0      # shape channels used up to here (the 475/550 ratio stays stable to ~2 in the 12-08 data)
CENTROID_A_MAX = 2.5   # training samples enter a centroid only if all shape channels are valid and <= this
A_FIT_MAX = 2.0              # calibration points / sample channels used for concentration
A_MIN_SIGNAL = 0.02    # below this the shape is dominated by noise/reference drift
MIN_SHAPE_CH = 5
REJECT_FACTOR = 1.25   # reject threshold = factor x largest leave-one-out own-class angle (rule fixed in advance)
RATIO_NUM_NM, RATIO_DEN_NM = 475, 550
RATIO_A_MAX = 3.0      # A(475) must be valid and <= this for the pineapple/orange decision
RATIO_DEN_MIN = 0.03   # A(550) must be above this
CAL_CAND_NM = [425, 450, 475, 515, 550, 600, 640, 690]
CAL_MIN_POINTS = 4
MAX_KNOTS = 12
CAL_MIN_SIGNAL = 0.1   # a calibration channel needs at least this much absorbance in its fit points
# 2026-12-10: a calibration channel also needs its fit points to span at least this much absorbance.
# Channels where the juice hardly absorbs (blackcurrant 640/690 nm: A 0.03-0.16 over 10-100 %) turn a
# small blank error into a large concentration error (dc/dA ~1000 %/A: 0.01 A -> 10 points), and pulled
# blackcurrant 50 % on 12-10 down to 47.5 with the stored blank. Leave-one-out, with a uniform blank
# offset added to the held-out sample: blackcurrant RMSE 2.80/6.7/12.7 % (offset 0/0.02/0.04 A) ->
# 2.77/3.5/5.2; clear pineapple 3.85 -> 3.10 at no offset; apple 2.58 -> 2.67; other classes unchanged.
CAL_MIN_RANGE = 0.2
JUICES = ['Apple', 'Pineapple', 'Orange', 'Blackcurrant']
STATES = ['clear', 'turbid']
CLASSES = [('Apple', 'clear'), ('Pineapple', 'clear'), ('Orange', 'clear'), ('Blackcurrant', 'clear'),
           ('Pineapple', 'turbid'), ('Orange', 'turbid')]
LABELS = {'Apple': 'Apple', 'Pineapple': 'Pineapple', 'Orange': 'Orange', 'B': 'Blackcurrant'}
TYPE_STATUS = ['OK', 'NOT_RECOGNISED', 'TOO_WEAK', 'TOO_FEW_CHANNELS', 'AMBIGUOUS']
CONC_STATUS = ['OK', 'ABOVE_RANGE', 'BELOW_RANGE', 'TOO_CONCENTRATED', 'NOT_AVAILABLE']


def class_name(c): return f'{c[0]} ({c[1]})'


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
    nk = len(model['classes'])
    out = dict(type_status=0, cls=-1, second=-1, angle=np.nan, angle2=np.nan, n_shape=int(use.sum()),
               angles=[np.nan]*nk, juice=-1, state=-1, ratio=np.nan, best=-1)
    if use.sum() < model['MIN_SHAPE_CH']:
        out['type_status'] = 3; return out
    angles = []
    for c in model['centroids']:
        c = np.asarray(c)[use]; v = a[use]
        cos = np.dot(v, c)/np.sqrt(np.dot(v, v)*np.dot(c, c))
        angles.append(float(np.degrees(np.arccos(np.clip(cos, -1, 1)))))
    best = int(np.argmin(angles))                       # first index on ties, as the C++ loop
    cls = best
    out.update(angles=angles, best=best)
    if np.max(a[use]) < model['A_MIN_SIGNAL']: out['type_status'] = 2
    elif angles[best] > model['ANGLE_REJECT_DEG']: out['type_status'] = 1
    else:
        j, s = model['class_juice'][best], model['class_state'][best]
        if j in (model['juice_pineapple'], model['juice_orange']):
            num, den = A[model['ratio_num_ch']], A[model['ratio_den_ch']]
            if np.isfinite(num) and np.isfinite(den) and num <= model['RATIO_A_MAX'] and den > model['RATIO_DEN_MIN']:
                q = float(num/den); out['ratio'] = q
                hi = q > model['ratio_thr'][s]
                pine = hi if model['ratio_pine_above'][s] else not hi
                cls = model['class_of'][model['juice_pineapple'] if pine else model['juice_orange']][s]
            else:
                out['type_status'] = 4
    second = -1
    for k in range(nk):
        if k != cls and (second < 0 or angles[k] < angles[second]): second = k
    out.update(cls=cls, second=second, angle=angles[cls], angle2=angles[second],
               juice=model['class_juice'][cls], state=model['class_state'][cls])
    return out


def cal_eval(cv, a):
    """Quadratic: c = q2 a^2 + q1 a + q0 inside [a_lo, a_hi], tangent line outside.
    Table (knots ka, kc): linear interpolation, end segments extended (same loop as the C++)."""
    ka, kc = cv.get('ka', []), cv.get('kc', [])
    if ka:
        i = 0
        while i < len(ka)-2 and a > ka[i+1]: i += 1
        return kc[i] + (kc[i+1]-kc[i])*(a-ka[i])/(ka[i+1]-ka[i])
    q2, q1, q0, lo, hi = cv['q2'], cv['q1'], cv['q0'], cv['a_lo'], cv['a_hi']
    e = lo if a < lo else hi if a > hi else a
    return q2*e*e + q1*e + q0 + (2*q2*e + q1)*(a - e)


def isotonic(y):
    """Non-decreasing least-squares fit (pool adjacent violators, equal weights)."""
    blocks = [[float(v), 1] for v in y]; i = 0
    while i < len(blocks)-1:
        if blocks[i][0] > blocks[i+1][0]:
            (v1, n1), (v2, n2) = blocks[i], blocks[i+1]
            blocks[i:i+2] = [[(v1*n1 + v2*n2)/(n1+n2), n1+n2]]; i = max(i-1, 0)
        else: i += 1
    return [v for v, n in blocks for _ in range(n)]


def knots(cc, yy):
    """Table knots: mean A per concentration, isotonic in concentration order, equal A merged."""
    cs = np.unique(cc); ys = isotonic([yy[cc == v].mean() for v in cs])
    ka, kc = [], []
    for a, c in zip(ys, cs):
        if ka and a - ka[-1] < 1e-9: kc[-1] = (kc[-1] + float(c))/2
        else: ka.append(float(a)); kc.append(float(c))
    return ka, kc


def quantify(A, cls, model):
    out = dict(conc_status=4, conc=np.nan, spread=np.nan, n_conc=0, per_nm={})
    if cls < 0: return out
    A = np.asarray(A, dtype=float)
    est, dense = [], False
    for cv in model['cal'][cls]:
        a = A[cv['ch']]
        if not np.isfinite(a): continue
        if a > model['A_FIT_MAX']: dense = True; continue
        c = cal_eval(cv, a); est.append(c); out['per_nm'][cv['nm']] = c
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


def ratio_of(A):
    num, den = A[WL.index(RATIO_NUM_NM)], A[WL.index(RATIO_DEN_NM)]
    if np.isfinite(num) and np.isfinite(den) and num <= RATIO_A_MAX and den > RATIO_DEN_MIN: return float(num/den)
    return np.nan


def fit(samples, reject=np.inf):
    """samples: list of dict(cls=(juice, state), conc, A). Returns a model dict."""
    model = dict(classes=[class_name(c) for c in CLASSES], juices=JUICES, states=STATES,
                 class_juice=[JUICES.index(c[0]) for c in CLASSES], class_state=[STATES.index(c[1]) for c in CLASSES],
                 class_of=[[CLASSES.index((j, s)) if (j, s) in CLASSES else -1 for s in STATES] for j in JUICES],
                 juice_pineapple=JUICES.index('Pineapple'), juice_orange=JUICES.index('Orange'),
                 SHAPE_NM=SHAPE_NM, SHAPE_IDX=SHAPE_IDX, A_SHAPE_MAX=A_SHAPE_MAX, A_FIT_MAX=A_FIT_MAX,
                 A_MIN_SIGNAL=A_MIN_SIGNAL, MIN_SHAPE_CH=MIN_SHAPE_CH, ANGLE_REJECT_DEG=reject,
                 ratio_num_ch=WL.index(RATIO_NUM_NM), ratio_den_ch=WL.index(RATIO_DEN_NM),
                 RATIO_A_MAX=RATIO_A_MAX, RATIO_DEN_MIN=RATIO_DEN_MIN, ratio_thr=[], ratio_pine_above=[], ratio_ranges=[],
                 centroids=[], cal=[], conc_min=[], conc_max=[], n_centroid=[])
    for c in CLASSES:
        ss = [s for s in samples if s['cls'] == c]
        full = [s for s in ss if np.all(np.isfinite(s['A'][SHAPE_IDX])) and s['A'][SHAPE_IDX].max() <= CENTROID_A_MAX
                and s['A'][SHAPE_IDX].max() >= 0.05]
        if len(full) < 2: raise ValueError(f'{c}: fewer than 2 samples with all shape channels usable')
        model['centroids'].append(unit(np.mean([unit(s['A'][SHAPE_IDX]) for s in full], 0)).tolist())
        model['n_centroid'].append(len(full))
        c_all = np.array([s['conc'] for s in ss])
        model['conc_min'].append(float(c_all.min())); model['conc_max'].append(float(c_all.max()))
        curves = []
        for nm in CAL_CAND_NM:
            ch = WL.index(nm)
            y = np.array([s['A'][ch] for s in ss]); use = np.isfinite(y) & (y <= A_FIT_MAX)
            if use.sum() < CAL_MIN_POINTS or y[use].max() < CAL_MIN_SIGNAL: continue
            cc, yy = c_all[use], y[use]
            lo, hi = float(yy.min()), float(yy.max())
            cv = dict(nm=nm, ch=ch, q2=0.0, q1=0.0, q0=0.0, a_lo=lo, a_hi=hi, ka=[], kc=[], n=int(use.sum()),
                      c_lo=float(cc.min()), c_hi=float(cc.max()))
            r2, r1, r0 = np.polyfit(yy, cc, 2) if use.sum() >= 5 else (0.0, 0.0, 0.0)
            if use.sum() >= 5 and 2*r2*lo+r1 > 0 and 2*r2*hi+r1 > 0:          # increasing over the data
                cv.update(q2=float(r2), q1=float(r1), q0=float(r0))
            else:
                ka, kc = knots(cc, yy)
                if len(ka) < 2: continue
                cv.update(ka=ka, kc=kc)
            curves.append(cv)
        if not curves: raise ValueError(f'{c}: no usable calibration wavelength')
        wide = [cv for cv in curves if cv['ka'] or cv['a_hi'] - cv['a_lo'] >= CAL_MIN_RANGE]
        curves = wide or curves
        model['cal'].append(curves)
    for s_i, st in enumerate(STATES):
        r = {j: np.array([ratio_of(s['A']) for s in samples if s['cls'] == (j, st)]) for j in ('Pineapple', 'Orange')}
        r = {j: v[np.isfinite(v)] for j, v in r.items()}
        p_above = bool(np.mean(r['Pineapple']) > np.mean(r['Orange']))
        if p_above: lo_side, hi_side = r['Orange'].max(), r['Pineapple'].min()
        else: lo_side, hi_side = r['Pineapple'].max(), r['Orange'].min()
        thr = float((lo_side + hi_side)/2) if hi_side > lo_side else float((np.mean(r['Pineapple']) + np.mean(r['Orange']))/2)
        model['ratio_thr'].append(thr); model['ratio_pine_above'].append(int(p_above))
        model['ratio_ranges'].append(dict(state=st, pineapple=[float(r['Pineapple'].min()), float(r['Pineapple'].max()), len(r['Pineapple'])],
                                          orange=[float(r['Orange'].min()), float(r['Orange'].max()), len(r['Orange'])],
                                          gap=float(hi_side - lo_side)))
    return model


# ---------------------------------------------------------------- data
_cache = {}
def frames(sess, cid):
    if sess not in _cache: _cache[sess] = pd.read_csv(DATA/'measurements'/sess[:8]/sess/'frames.csv')
    df = _cache[sess]; return df[df.capture_id == cid]


REF_1204 = ('20261204_143212_082338', 'R_DARK', 'C0004')   # 12-04 decision: newest water for all 12-04 samples
REF_1208 = ('20261208_122809_469154', 'R_DARK', 'C0001')   # the 12:29 water, used by every 12-08 session
# Device default blank (FIXED_REF), chosen 2026-12-10: the 12-04 lab ultrapure water. Against it, the waters of
# 12-01, 12-02 and 12-10 lie within +/-0.014 A (flat); 12-08 was ~0.04 A brighter all day (both waters), so the
# 12-08 water is the training reference of the 12-08 data but a poor default.
REF_FIXED = REF_1204


def ref_frames(ref):
    s, d, w = ref
    return frames(s, d)[RAW].values.astype(float), frames(s, w)[RAW].values.astype(float)


def capture(sess, cid, ref, cls=None, conc=None, **extra):
    x = frames(sess, cid)
    if x.empty: raise ValueError(f'{sess}:{cid} not found')
    d, w = ref_frames(ref)
    A, _ = absorbance(x[RAW].values, d, w)
    juice = LABELS.get(str(x.juice.iloc[0]), str(x.juice.iloc[0]))
    return dict(spec=f'{sess}:{cid}', juice=juice, cls=cls, sample=str(x.sample_id.iloc[0]),
                conc=float(x.concentration_pct.iloc[0]) if conc is None else conc, A=A, ref=ref, **extra)


def load_flags():
    rows = list(csv.DictReader(open(DATA/'capture_flags.csv', encoding='utf-8')))
    return {(r['session'], r['capture_id']): r for r in rows}


def load_training():
    N, M, O, P1, Q = ('20261204_143212_082338', '20261204_160549_603792', '20261204_135859_053205',
                      '20261204_135259_028118', '20261204_161834_067703')
    train = []
    train += [capture(s, c, REF_1204, ('Apple', 'clear')) for s, c in [(O, 'C0001')] + [(N, f'C{i:04d}') for i in range(7, 16)]]
    # Pineapple 12-04 set without the two excluded captures (Q C0003: other aliquot, Q C0001: bubble)
    train += [capture(s, c, REF_1204, ('Pineapple', 'clear')) for s, c in
              [(P1, 'C0001')] + [(O, f'C{i:04d}') for i in range(3, 8)] + [(N, 'C0003'), (Q, 'C0002')]]
    train += [capture(N, f'C{i:04d}', REF_1204, ('Orange', 'clear')) for i in range(16, 26)]
    flags = load_flags()
    for (sess, cid), f in flags.items():
        if not sess.startswith('20261208') or f['use_for_fit'] != 'yes': continue
        x = frames(sess, cid); juice = LABELS.get(str(x.juice.iloc[0]), str(x.juice.iloc[0]))
        if f['flag'] == 'not_affected_clear' and juice == 'Blackcurrant': cls = ('Blackcurrant', 'clear')
        elif f['flag'] in ('ok_stirred', 'ok_fresh') and juice in ('Pineapple', 'Orange'): cls = (juice, 'turbid')
        else: continue
        train.append(capture(sess, cid, REF_1208, cls, flag=f['flag']))
    return train


MANIFEST = DATA/'training_manifest.csv'
MANIFEST_COLS = ['session', 'capture_id', 'juice', 'state', 'concentration_pct', 'dark_session', 'dark_id', 'water_session', 'water_id']


def write_manifest(train, path=MANIFEST):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(MANIFEST_COLS)
        for s in train:
            sess, cid = s['spec'].split(':'); r, d, wa = s['ref']
            w.writerow([sess, cid, *s['cls'], f"{s['conc']:g}", r, d, r, wa])


def load_manifest(path):
    """Training captures listed in a manifest. New juices and states extend JUICES and CLASSES."""
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    missing = [c for c in MANIFEST_COLS if not rows or c not in rows[0]]
    if missing: raise SystemExit(f'{path}: missing column(s) {missing}')
    train = []
    for n, r in enumerate(rows, 2):
        where = f'{path}, line {n}'
        if r['state'] not in STATES: raise SystemExit(f"{where}: state must be clear or turbid, not {r['state']!r}")
        if r['dark_session'] != r['water_session']: raise SystemExit(f'{where}: dark and water must come from one session')
        cls = (r['juice'].strip(), r['state'])
        if not (DATA/'measurements'/r['session'][:8]/r['session']/'frames.csv').exists(): raise SystemExit(f"{where}: no data/measurements/{r['session'][:8]}/{r['session']}/frames.csv")
        if cls[0] not in JUICES: JUICES.append(cls[0])
        if cls not in CLASSES: CLASSES.append(cls)
        train.append(capture(r['session'], r['capture_id'], (r['dark_session'], r['dark_id'], r['water_id']), cls, float(r['concentration_pct'])))
    for c in list(CLASSES):
        n = len({s['conc'] for s in train if s['cls'] == c})
        if n == 0 and c[0] in ('Pineapple', 'Orange'):
            raise SystemExit(f'{path}: {class_name(c)} is missing; the 475/550 nm step needs pineapple and orange in both states')
        if n == 0: CLASSES.remove(c)
        elif n < CAL_MIN_POINTS + 1: raise SystemExit(f'{path}: {class_name(c)} has {n} concentrations; at least {CAL_MIN_POINTS + 1} are needed')
    for j in [j for j in JUICES if not any(c[0] == j for c in CLASSES)]: JUICES.remove(j)
    return train


def load_tests():
    """Captures NOT used for training."""
    tests = []
    flags = load_flags()
    for (sess, cid), f in flags.items():
        if sess.startswith('20261208') and f['use_for_fit'] != 'yes':
            x = frames(sess, cid); juice = LABELS.get(str(x.juice.iloc[0]), str(x.juice.iloc[0]))
            st = 'clear' if juice == 'Blackcurrant' else 'turbid'
            tests.append(capture(sess, cid, REF_1208, (juice, st), role=f'12-08 {f["flag"]}', expect=juice))
    N, M, Q = '20261204_143212_082338', '20261204_160549_603792', '20261204_161834_067703'
    for s, c in [(N, f'C{i:04d}') for i in range(26, 31)] + [(M, 'C0001'), (M, 'C0002'), (N, 'C0033'), (N, 'C0034'), (N, 'C0035')]:
        t = capture(s, c, REF_1204, ('Blackcurrant', 'clear'), role='12-04 blackcurrant (other batch)', expect='Blackcurrant')
        t['conc'] = t['conc']/12*100; tests.append(t)       # labels 12..6.6 = juice content; 12 = stock
    tests.append(capture(Q, 'C0003', REF_1204, ('Pineapple', 'clear'), role='12-04 excluded: better-mixed aliquot?', expect='Pineapple'))
    tests.append(capture(Q, 'C0001', REF_1204, ('Pineapple', 'clear'), role='12-04 excluded: bubble/obstruction', expect='Pineapple'))
    for sess, cid, role, expect in [('20261202_111703_892421', 'C0003', 'out-of-library (grape)', 'reject'),
                                    ('20261202_123043_716219', 'C0004', 'out-of-library (grape)', 'reject'),
                                    ('20261202_123043_716219', 'C0001', 'out-of-library (blue dye)', 'reject'),
                                    ('20261201_135312_766244', 'C0003', 'orange 12-01, own references', 'Orange'),
                                    ('20261204_163706_525857', 'C0001', 'unlabelled unknown', '?')]:
        x = frames(sess, cid); dk, wk = x.reference_id.iloc[0].split('+')
        tests.append(capture(sess, cid, (sess, dk, wk), None, role=role, expect=expect))
    return tests


def ref_stats(xd, xw):
    """Fixed blank for the firmware: the statistics juice_algo.h juiceRefStats() would compute."""
    return dict(dark_mean=xd.mean(0).tolist(), dark_noise=np.maximum(xd.std(0, ddof=1), 1).tolist(),
                dark_max=xd.max(0).tolist(), water_mean=xw.mean(0).tolist(), water_max=xw.max(0).tolist(),
                n_dark=len(xd), n_water=len(xw))


def model_id(model):
    keep = {k: v for k, v in model.items() if k not in ('model_id', 'meta', 'selftest')}
    return zlib.crc32(json.dumps(keep, sort_keys=True, default=float).encode()) & 0xFFFFFFFF


def write_header(model, path):
    k = len(model['classes']); ncal = max(len(c) for c in model['cal'])
    ls = lambda v, f=repr: ', '.join(f(x) for x in v)
    L = [f"// GENERATED by onboard_model.py on {model['meta']['created']} -- do not edit by hand.",
         f"// Training: {model['meta']['training']}",
         f"// References: {model['meta']['refs']}",
         f"// Excluded/test only: {model['meta']['excluded']}",
         '#pragma once', '#include <stdint.h>', '#include <math.h>', '',
         f"#define MODEL_ID 0x{model['model_id']:08X}UL",
         f'#define N_CLASSES {k}', f"#define N_JUICES {len(model['juices'])}", f'#define N_SHAPE {len(SHAPE_IDX)}', f'#define MAX_CAL {ncal}',
         f"static const char *const CLASS_NAMES[N_CLASSES] = {{{ls(model['classes'], lambda c: chr(34)+c+chr(34))}}};",
         f"static const char *const JUICE_NAMES[N_JUICES] = {{{ls(model['juices'], lambda c: chr(34)+c+chr(34))}}};",
         f"static const char *const STATE_NAMES[2] = {{{ls(model['states'], lambda c: chr(34)+c+chr(34))}}};",
         f"static const int8_t CLASS_JUICE[N_CLASSES] = {{{ls(model['class_juice'], str)}}};",
         f"static const int8_t CLASS_STATE[N_CLASSES] = {{{ls(model['class_state'], str)}}};",
         f"static const int8_t CLASS_OF[N_JUICES][2] = {{{ls(model['class_of'], lambda v: '{' + ', '.join(map(str, v)) + '}')}}};",
         f"static const int8_t JUICE_PINEAPPLE = {model['juice_pineapple']}, JUICE_ORANGE = {model['juice_orange']};",
         f"static const uint8_t SHAPE_IDX[N_SHAPE] = {{{ls(SHAPE_IDX, str)}}};",
         f"static const double A_SHAPE_MAX = {model['A_SHAPE_MAX']!r}, A_FIT_MAX = {model['A_FIT_MAX']!r}, A_MIN_SIGNAL = {model['A_MIN_SIGNAL']!r};",
         f"static const uint8_t MIN_SHAPE_CH = {model['MIN_SHAPE_CH']};",
         f"static const double ANGLE_REJECT_DEG = {model['ANGLE_REJECT_DEG']!r};",
         f"// Pineapple vs orange: R = A({RATIO_NUM_NM})/A({RATIO_DEN_NM}) against a threshold per state (0 clear, 1 turbid).",
         f"static const uint8_t RATIO_NUM_CH = {model['ratio_num_ch']}, RATIO_DEN_CH = {model['ratio_den_ch']};",
         f"static const double RATIO_A_MAX = {model['RATIO_A_MAX']!r}, RATIO_DEN_MIN = {model['RATIO_DEN_MIN']!r};",
         f"static const double RATIO_THR[2] = {{{ls(model['ratio_thr'])}}};",
         f"static const uint8_t RATIO_PINE_ABOVE[2] = {{{ls(model['ratio_pine_above'], str)}}};",
         'static const double CENTROID[N_CLASSES][N_SHAPE] = {']
    L += ['  {' + ls(c) + '},' for c in model['centroids']] + ['};']
    L += ['// Inverse calibration c(A): nk == 0: c = q2 A^2 + q1 A + q0 on [aLo, aHi], tangent line outside;',
          '// nk >= 2: piecewise-linear table (ka ascending, kc), end segments extended.',
          f'#define MAX_KNOTS {MAX_KNOTS}',
          'struct CalCurve { uint8_t ch, nk; double q2, q1, q0, aLo, aHi; double ka[MAX_KNOTS], kc[MAX_KNOTS]; };',
          f"static const uint8_t N_CAL[N_CLASSES] = {{{ls([len(c) for c in model['cal']], str)}}};",
          'static const CalCurve CAL[N_CLASSES][MAX_CAL] = {']
    for curves in model['cal']:
        assert all(len(c['ka']) <= MAX_KNOTS for c in curves)
        items = [f"{{{c['ch']}, {len(c['ka'])}, {c['q2']!r}, {c['q1']!r}, {c['q0']!r}, {c['a_lo']!r}, {c['a_hi']!r}, "
                 f"{{{ls(c['ka']) or '0.0'}}}, {{{ls(c['kc']) or '0.0'}}}}}" for c in curves]
        items += ['{0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, {0.0}, {0.0}}']*(ncal-len(curves))
        L.append('  {' + ', '.join(items) + '},')
    rs = model['ref']
    L += ['};',
          f"// Stored blank, the device default (a new one can be measured from the phone, RAM only): {model['meta']['fixed_ref']}.",
          'static const RefStats FIXED_REF = {'] + \
         [f"  {{{', '.join(repr(float(v)) for v in rs[key])}}}," for key in ('dark_mean', 'dark_noise', 'dark_max', 'water_mean', 'water_max')] + \
         ['};',
          f"static const double CONC_MIN[N_CLASSES] = {{{ls(model['conc_min'])}}};",
          f"static const double CONC_MAX[N_CLASSES] = {{{ls(model['conc_max'])}}};",
          f"static const double CONC_LOO_RMSE[N_CLASSES] = {{{ls(model['conc_loo_rmse'])}}};",
          '// Self-test vectors: A per channel (NAN = invalid) and the Python reference results.',
          f"#define N_SELFTEST {len(model['selftest'])}",
          'struct SelfTest { const char *name; double A[12]; int8_t type_status, cls; double angle, ratio; int8_t conc_status; double conc; };',
          'static const SelfTest SELFTEST[N_SELFTEST] = {']
    fl = lambda v: repr(float(v)) if np.isfinite(v) else 'NAN'
    for t in model['selftest']:
        L.append(f"  {{\"{t['name']}\", {{{', '.join(fl(v) for v in t['A'])}}}, "
                 f"{t['type_status']}, {t['cls']}, {fl(t['angle'])}, {fl(t['ratio'])}, {t['conc_status']}, {fl(t['conc'])}}},")
    L += ['};', '']
    path.write_text('\n'.join(L), encoding='utf-8')


def compare(old, new):
    """Is the new model the installed one? Compares every number, because the ID is a checksum of their last digits."""
    worst = 0.0
    def walk(x, y):
        nonlocal worst
        if isinstance(x, dict): return x.keys() == y.keys() and all(walk(x[k], y[k]) for k in x)
        if isinstance(x, (list, tuple)): return len(x) == len(y) and all(walk(p, q) for p, q in zip(x, y))
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            if x == y or (np.isnan(x) and np.isnan(y)): return True
            worst = max(worst, abs(x - y)/max(1.0, abs(x))); return True
        return x == y
    strip = lambda m: json.loads(json.dumps({k: v for k, v in m.items() if k not in ('model_id', 'meta', 'selftest')}, default=float))
    same = walk(strip(old), strip(new))
    ids = f"installed 0x{old['model_id']:08X}, new 0x{new['model_id']:08X}"
    return (f'{ids}: same model, largest relative difference {worst:.1e}' if same and worst < 1e-9 else f'{ids}: different model')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Train the juice model and write model.h')
    ap.add_argument('--manifest', type=Path, default=MANIFEST, help='training list (default data/training_manifest.csv)')
    ap.add_argument('--out', type=Path, default=HERE/'trained_model', help='output folder (default trained_model/)')
    ap.add_argument('--blank', help='SESSION:DARK_ID:WATER_ID, stored blank of the device (default: the published one)')
    ap.add_argument('--install', action='store_true', help='also copy model.h and model.json to firmware/AS7343_Standalone/')
    ap.add_argument('--write-default-manifest', action='store_true', help='write data/training_manifest.csv and stop')
    a = ap.parse_args(argv)
    if a.write_default_manifest: write_manifest(load_training()); print('wrote', MANIFEST); return
    default = a.manifest.resolve() == MANIFEST.resolve()
    train = load_manifest(a.manifest); used = {s['spec'] for s in train}
    tests = [t for t in load_tests() if t['spec'] not in used]
    fixed = tuple(a.blank.split(':')) if a.blank else REF_FIXED
    if len(fixed) != 3: raise SystemExit('--blank must be SESSION:DARK_ID:WATER_ID')
    out = a.out; out.mkdir(parents=True, exist_ok=True)
    names = [class_name(c) for c in CLASSES]

    # Leave-one-out: refit everything without sample i (no rejection here).
    loo = []
    for i, s in enumerate(train):
        m = fit(train[:i] + train[i+1:])
        p = predict(s['A'], m); own = CLASSES.index(s['cls'])
        q_true = quantify(s['A'], own, m)
        loo.append(dict(spec=s['spec'], cls=class_name(s['cls']), juice=s['cls'][0], state=s['cls'][1], sample=s['sample'],
                        conc=s['conc'], n_shape=p['n_shape'], type_status=TYPE_STATUS[p['type_status']],
                        predicted=names[p['cls']] if p['cls'] >= 0 else '', ratio=p['ratio'],
                        angle_pred=p['angle'], angle_own=p['angles'][own] if p['type_status'] != 3 else np.nan,
                        conc_pred=p['conc'], conc_status=CONC_STATUS[p['conc_status']],
                        conc_true_class=q_true['conc'], conc_err=q_true['conc']-s['conc'],
                        conc_status_true_class=CONC_STATUS[q_true['conc_status']], n_conc=q_true['n_conc']))
    loo = pd.DataFrame(loo)
    strong = loo[loo.type_status.isin(['OK', 'AMBIGUOUS'])]
    reject = float(REJECT_FACTOR*strong.angle_own.max())
    loo['juice_ok'] = loo.predicted.str.split(' ').str[0] == loo.juice
    loo['class_ok'] = loo.predicted == loo.cls
    loo['rejected_at_threshold'] = loo.angle_pred > reject
    loo.to_csv(out/'type_and_conc_loo.csv', index=False, float_format='%.5g')
    rmse = []
    for c in names:
        e = loo[(loo.cls == c) & (loo.conc_status_true_class.isin(['OK', 'ABOVE_RANGE', 'BELOW_RANGE']))].conc_err
        rmse.append(float(np.sqrt(np.mean(e**2))) if len(e) else float('nan'))

    model = fit(train, reject)
    xd, xw = ref_frames(fixed)
    model.update(conc_loo_rmse=rmse, ref=ref_stats(xd, xw))
    rows = []
    for t in tests:
        p = predict(t['A'], model)
        pj = model['juices'][p['juice']] if p['juice'] >= 0 else ''
        if t['expect'] == 'reject': ok = p['type_status'] in (1, 3)
        elif t['expect'] == '?': ok = ''
        else: ok = (p['type_status'] == 0 and pj == t['expect'])
        rows.append(dict(spec=t['spec'], role=t['role'], label=t['juice'], sample=t['sample'], conc=t['conc'],
                         type_status=TYPE_STATUS[p['type_status']], predicted=names[p['cls']] if p['cls'] >= 0 else '',
                         juice_ok=ok, angle=p['angle'], ratio=p['ratio'], conc_pred=p['conc'], conc_status=CONC_STATUS[p['conc_status']],
                         n_shape=p['n_shape']))
    ext = pd.DataFrame(rows); ext.to_csv(out/'test_sets.csv', index=False, float_format='%.5g')

    # self-test vectors: one or two per class plus the special cases
    by = {}
    for s in train: by.setdefault(s['cls'], []).append(s)
    pick = []
    for c in CLASSES:
        ss = sorted(by[c], key=lambda s: s['conc'])
        pick += [ss[0], ss[len(ss)//2]] if c[1] == 'turbid' else [ss[len(ss)//2]]
    pick += [t for t in tests if t['spec'] in ('20261202_123043_716219:C0004', '20261202_123043_716219:C0001')]
    hi_or = [s for s in by.get(('Orange', 'turbid'), []) if s['conc'] in (90, 100)]
    pick += hi_or
    model['selftest'] = []
    for t in pick:
        p = predict(t['A'], model)
        model['selftest'].append(dict(name=f"{t['sample']}_{t['spec'][-5:]}"[:24], A=[float(v) for v in t['A']], type_status=p['type_status'],
                                      cls=p['cls'], angle=p['angle'], ratio=p['ratio'], conc_status=p['conc_status'], conc=p['conc']))
    model['meta'] = dict(created=datetime.now().isoformat(timespec='seconds'),
                         training=f'{len(train)} captures listed in {a.manifest.name}' if not default else f"{len(train)} captures: clear apple/pineapple/orange 12-04, blackcurrant 12-08, "
                                  f"turbid pineapple/orange 12-08 stirred (data/capture_flags.csv)",
                         refs=f"12-04 captures: {REF_1204[0]}:{REF_1204[1]}+{REF_1204[2]}; 12-08 captures: {REF_1208[0]}:{REF_1208[1]}+{REF_1208[2]}",
                         fixed_ref=f'dark {fixed[0]}:{fixed[1]}, water {fixed[0]}:{fixed[2]}' if a.blank else f"dark {REF_FIXED[0]}:{REF_FIXED[1]} (12-02 dark), water {REF_FIXED[0]}:{REF_FIXED[2]} (2026-12-04 14:42, lab ultrapure water)",
                         excluded='12-04 pineapple Q:C0003/C0001; unstirred/superseded 12-08 captures; 12-04 blackcurrant (other batch)',
                         reject_rule=f'{REJECT_FACTOR} x max LOO own-class angle ({strong.angle_own.max():.3f} deg)',
                         blackcurrant_units='% of stock (12-08 series 10-100)')
    model['model_id'] = model_id(model)
    (out/'model.json').write_text(json.dumps(model, indent=1, default=float), encoding='utf-8')
    write_header(model, out/'model.h')

    lines = [f"model_id 0x{model['model_id']:08X}; classes {names}; centroid n {model['n_centroid']}",
             f"reject threshold {reject:.2f} deg ({model['meta']['reject_rule']})",
             'ratio thresholds: ' + '; '.join(f"{r['state']}: thr {t:.3f} pineapple {'above' if pa else 'below'}; P {r['pineapple']} O {r['orange']} gap {r['gap']:+.3f}"
                                             for r, t, pa in zip(model['ratio_ranges'], model['ratio_thr'], model['ratio_pine_above'])),
             'LOO juice correct (no rejection): ' + ', '.join(f"{k} {int(g.juice_ok.sum())}/{len(g)}" for k, g in loo.groupby('cls')),
             'LOO class (juice+state) correct: ' + ', '.join(f"{k} {int(g.class_ok.sum())}/{len(g)}" for k, g in loo.groupby('cls')),
             'LOO type status: ' + ', '.join(f"{k} {dict(g.type_status.value_counts())}" for k, g in loo.groupby('cls')),
             'LOO conc RMSE (true class, % units): ' + ', '.join(f'{k} {r:.2f}' for k, r in zip(names, rmse))]
    for k, curves in zip(names, model['cal']):
        lines.append(f"  {k}: " + '; '.join(f"{c['nm']} nm {'table' if c['ka'] else 'quad'} n={c['n']} c{c['c_lo']:.0f}-{c['c_hi']:.0f}" for c in curves))
    (out/'summary.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    pd.set_option('display.width', 250)
    print(loo[['cls', 'sample', 'conc', 'type_status', 'predicted', 'ratio', 'angle_own', 'conc_pred', 'conc_status', 'conc_err']].round(3).to_string(index=False))
    print(ext.drop(columns=['sample']).round(3).to_string(index=False))
    sk = HERE/'firmware'/'AS7343_Standalone'; now = json.loads((sk/'model.json').read_text(encoding='utf-8'))
    print('\n' + compare(now, model)); print('wrote', out/'model.h')
    if a.install:
        for f in ('model.h', 'model.json'): shutil.copy(out/f, sk/f)
        print('installed in', sk, '- now upload AS7343_Standalone.ino; "git checkout firmware/AS7343_Standalone/model.h firmware/AS7343_Standalone/model.json" restores the published model')
    else: print('firmware/AS7343_Standalone/ unchanged (use --install to copy the new model there)')


if __name__ == '__main__':
    main()
