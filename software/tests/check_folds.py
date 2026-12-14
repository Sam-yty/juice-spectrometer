"""Check grouped predictions and compare them with capture-weighted training.
Run from the repository root with python software/tests/check_folds.py.
"""
import sys
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validation as v
import onboard_model as M


def main():
    caps = v.load_captures()
    manifest = pd.read_csv(M.MANIFEST)
    training = set(manifest.session + ':' + manifest.capture_id)
    ids = {s['spec'] for s in caps}
    assert len(ids) == len(caps) == 60
    assert training == {s['spec'] for s in M.load_training()} and len(training) == 57
    raw = {}
    for s in caps:
        session, dark, water = s['ref']
        assert not {session + ':' + dark, session + ':' + water} & ids
        for row in M.frames(*s['spec'].split(':'))[M.RAW].values:
            key = tuple(row)
            assert raw.setdefault(key, s['spec']) == s['spec']
    assert sum(len(s['F']) for s in caps) == 720
    # Sample SD for each capture and each of the nine selected bands, excluding invalid readings.
    frame_sd = np.array([np.std(s['F'], axis=0, ddof=1)[M.SHAPE_IDX] for s in caps])
    assert np.isfinite(frame_sd).sum() == 531 and round(np.nanmedian(frame_sd), 4) == .0002
    print(f'Median within-capture SD in absorbance: {np.nanmedian(frame_sd):.7f}')
    assert not ids.intersection(v.repeat_captures().spec)
    print(f'60 captures, {len(raw)} distinct raw vectors in 720 rows, no duplicates across captures')
    recorded = v.fit_frames
    seen = []

    def inspect(train):
        seen.append({s['spec'] for s in train})
        return recorded(train)

    v.fit_frames = inspect
    try:
        fs = v.folds(caps)
    finally:
        v.fit_frames = recorded
    assert len(seen) == len(fs) == 58
    tested = Counter()
    for train, (_, held) in zip(seen, fs):
        group = held[0]['cup']
        expected = {s['spec'] for s in caps if s['cup'] == group}
        assert {s['spec'] for s in held} == expected and train == ids - expected
        tested.update(expected)
    assert tested == Counter(ids)
    for avg, name in [(False, 'frames'), (True, 'captures')]:
        f = v.run(fs, average=avg)
        old = pd.read_csv(v.OUT / (name + '.csv'))
        assert f[['spec','frame','outcome']].equals(old[['spec','frame','outcome']])
        np.testing.assert_allclose(f.conc_pred, old.conc_pred, rtol=0.000006, equal_nan=True)
        describe(f, name)
    for label, key in [('class and concentration', lambda s: s['cup']),
                       ('juice and concentration', lambda s: (s['cls'][0], s['conc']))]:
        groups = list(dict.fromkeys(key(s) for s in caps))
        out = []
        for group in groups:
            train = [s for s in caps if key(s) != group]
            held = [s for s in caps if key(s) == group]
            model = M.fit(train, v.reject_threshold(train))
            out.extend(v.evaluate(s['A'], s, model) for s in held)
        data = pd.DataFrame(out).set_index('spec').sort_index()
        assert data.index.is_unique and set(data.index) == ids
        filename = 'captures.csv' if len(groups) == 58 else 'pooled_states.csv'
        saved = pd.read_csv(v.OUT.parent / 'capture_analysis' / filename, index_col='spec').sort_index()
        assert saved.outcome.equals(data.outcome)
        np.testing.assert_allclose(saved.conc_pred, data.conc_pred, equal_nan=True)
        describe(data, f'Capture-weighted, {len(groups)} folds by {label}')


def describe(f, label):
    good = f[f.class_ok]
    assert good.conc_pred.notna().all()
    rmse = np.sqrt(np.mean((good.conc_pred - good.conc)**2))
    print(f'{label}: {len(good)}/{len(f)}, conditional RMSE {rmse:.5f} points')


if __name__ == '__main__':
    main()
