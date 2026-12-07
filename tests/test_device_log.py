"""Offline test of device_log.process_dump (no hardware): builds flash records in the firmware's
format from real 12-04 raw frames, runs the dump processing, and checks the outputs.

  python tests/test_device_log.py OUTPUT_DIR
"""
import json
import struct
import sys
import zlib
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
import device_log as D  # noqa: E402
import onboard_model as M  # noqa: E402
from analyse_capture import calibrate, RAW  # noqa: E402


def frames(sess, cid):
    df = pd.read_csv(LAB/'data'/sess/'frames.csv')
    return df[df.capture_id == cid]


def record(seq, boot, kind, raw, ms0, dark_seq=D.NO_SEQ, water_seq=D.NO_SEQ, res=None, model_id=0):
    n = len(raw)
    raw20 = np.zeros((20, 12), int); raw20[:n] = raw
    ms = [ms0 + 600*i for i in range(n)] + [0]*(20-n)
    r = res or {}
    head = [D.MAGIC, 1, kind, n, seq, boot, dark_seq, water_seq, model_id, 9, 99, 599, int(kind != 0),
            r.get('cls', -1), r.get('type_status', 255), r.get('conc_status', 255),
            r.get('angle', np.nan), r.get('angle2', np.nan), r.get('conc', np.nan), r.get('spread', np.nan),
            r.get('good', 0), r.get('n_shape', 0), r.get('n_conc', 0)]
    body = ms + raw20.ravel().tolist() + [0]*20 + [0]*20 + [b'\xff'*364]
    b = struct.pack(D.FMT[:-1], *head, *body)
    return b + struct.pack('<I', zlib.crc32(b) & 0xFFFFFFFF)


def main():
    out = Path(sys.argv[1])
    model = json.loads((LAB/'AS7343_Standalone'/'model.json').read_text(encoding='utf-8'))
    N = '20261204_143212_082338'
    d, w = frames(N, 'R_DARK')[RAW].values[:20], frames(N, 'C0004')[RAW].values[:20]
    samples = [(N, 'C0010'), (N, 'C0020'), (N, 'C0028'), ('20261204_135859_053205', 'C0005')]
    blobs = [record(1, 3, 0, d, 1000), record(2, 3, 1, w, 20000, dark_seq=1)]
    expected = {}
    for k, (sess, cid) in enumerate(samples):
        x = frames(sess, cid)[RAW].values[:20]
        A, good = M.absorbance(x, d, w)
        p = M.predict(A, model)
        res = dict(cls=p['cls'], type_status=p['type_status'], conc_status=p['conc_status'], angle=p['angle'],
                   angle2=p['angle2'], conc=p['conc'], spread=p['spread'], n_shape=p['n_shape'], n_conc=p['n_conc'],
                   good=int(sum(1 << i for i, g in enumerate(good) if g)))
        seq = 3 + k
        blobs.append(record(seq, 3, 2, x, 40000 + 20000*k, 1, 2, res, model['model_id']))
        expected[f'D{seq:04d}'] = (A, p, f'{sess}:{cid}')
    blobs.append(bytes(1024))   # a corrupt record
    info = f"LOGINFO,AS7343_STANDALONE_V2.0,1024,{len(blobs)},448,3,200000,0x{model['model_id']:08X},OK"
    lines = [f'LOG,{i},{b.hex().upper()}' for i, b in enumerate(blobs)]
    s = D.process_dump(info, lines, datetime(2026, 12, 7, 15, 0, 0), out)
    print('summary', s)
    assert s['records'] == 7 and s['crc_failures'] == 1 and not s['complete']

    fr = pd.read_csv(out/'frames.csv'); res = pd.read_csv(out/'device_results.csv')
    for c, (A, p, spec) in expected.items():
        sm = fr[fr.capture_id == c]; dk, wk = sm.reference_id.iloc[0].split('+')
        _, _, A2, ok = calibrate(sm, fr[fr.capture_id == dk], fr[fr.capture_id == wk])
        A2 = np.where(ok.all(0), np.nanmean(A2, 0), np.nan)
        assert np.allclose(A, A2, equal_nan=True), c
        row = res[res.capture_id == c].iloc[0]
        assert row.agree in (True, 'True'), (c, row.agree)
        print(f"{c} {spec}: on-board {row.onboard_juice} {row.onboard_conc:.2f} ({row.onboard_conc_status}) | "
              f"python {row.py_juice} {row.py_conc:.2f} | agree {row.agree} | time {row.time} ({row.time_source})")
    assert fr.timestamp.iloc[0] == '2026-12-07T14:56:41', fr.timestamp.iloc[0]   # 199 s before 15:00:00
    assert fr.gain.iloc[0] == 256
    print('ALL CHECKS PASSED')


if __name__ == '__main__':
    main()
