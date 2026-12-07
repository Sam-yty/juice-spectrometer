"""Check that the C++ firmware algorithm (juice_algo.h) reproduces onboard_model.py on real raw data.

  python tests/test_onboard_algo.py path/to/host_algo_test.exe

Feeds every training capture (with the training references) and the external captures (with their
own references) as RAW frames to the host build of juice_algo.h, and compares absorbance, juice type,
angle and concentration with the Python reference implementation.
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
import onboard_model as M  # noqa: E402

RAW = [f'raw_{w}' for w in M.W]


def frames(sess, cid):
    df = pd.read_csv(LAB/'data'/sess/'frames.csv')
    return df[df.capture_id == cid]


def cases():
    argv = sys.argv; sys.argv = sys.argv[:1]
    import evaluate_discrimination as E
    sys.argv = argv
    d, w = frames(E.N, 'R_DARK')[RAW].values, frames(E.N, 'C0004')[RAW].values
    for specs in E.SETS.values():
        for spec in specs:
            sess, cid = spec.split(':')
            yield spec, d, w, frames(sess, cid)[RAW].values
    for sess, cid in [('20261202_111703_892421', 'C0003'), ('20261202_123043_716219', 'C0004'),
                      ('20261202_123043_716219', 'C0001'), ('20261201_135312_766244', 'C0003'),
                      ('20261204_163706_525857', 'C0001')]:
        s = frames(sess, cid); dk, wk = s.reference_id.iloc[0].split('+')
        yield f'{sess}:{cid}', frames(sess, dk)[RAW].values, frames(sess, wk)[RAW].values, s[RAW].values


def main():
    model = json.loads((LAB/'AS7343_Standalone'/'model.json').read_text(encoding='utf-8'))
    cs = list(cases())
    lines = [str(len(cs))]
    for name, d, w, s in cs:
        lines.append(f'{name} {len(d)} {len(w)} {len(s)}')
        lines += [' '.join(str(int(v)) for v in row) for row in np.vstack([d, w, s])]
    out = subprocess.run([sys.argv[1]], input='\n'.join(lines), capture_output=True, text=True, check=True).stdout
    fails = 0
    for line in out.splitlines():
        p = line.split()
        if p[0] == 'SELFTEST':
            fails += p[2] != 'PASS'; print(line); continue
        name, good = p[1], int(p[2])
        A_c = np.array([float(x) for x in p[3:15]]); ts, cls, ang, cst, conc = int(p[15]), int(p[16]), float(p[17]), int(p[18]), float(p[19])
        _, d, w, s = next(c for c in cs if c[0] == name)
        A_p, good_p = M.absorbance(s, d, w)
        r = M.predict(A_p, model)
        mask_p = int(sum(1 << i for i, g in enumerate(good_p) if g))
        ok = (good == mask_p and np.allclose(A_c, A_p, rtol=0, atol=1e-12, equal_nan=True)
              and (ts, cls, cst) == (r['type_status'], r['cls'], r['conc_status'])
              and np.allclose([ang, conc], [r['angle'], r['conc']], rtol=0, atol=1e-9, equal_nan=True))
        fails += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {name:32s} C++: {M.TYPE_STATUS[ts]:16s} cls={cls:2d} angle={ang:8.4f} "
              f"conc={conc:8.3f} {M.CONC_STATUS[cst]:16s} | Python: cls={r['cls']:2d} angle={r['angle']:8.4f} conc={r['conc']:8.3f}")
    print('FAILURES:', fails)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
