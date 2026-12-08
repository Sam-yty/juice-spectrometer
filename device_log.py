"""PC tool for the standalone analyser firmware. V2.2 and later (current: V2.3) have NO flash log: only info and selftest
apply. dump/erase are for V2.0/V2.1 logs (kept for those versions).

  python device_log.py --port COM5 info       # firmware, model id, number of records, button states
  python device_log.py --port COM5 dump       # copy the log to device_logs/<time>/ (never erases)
  python device_log.py --port COM5 erase      # dump first; erase only if that dump verified completely
  python device_log.py --port COM5 selftest   # run the on-board algorithm on the model.h test vectors

Output of dump (device_logs/<YYYYMMDD_HHMMSS_ffffff>/):
  raw_records.bin     the 1024-byte flash records exactly as read (lossless archive)
  frames.csv          same columns as collect.py; capture_id D<seq>; T/A recomputed from raw counts
  device_results.csv  one row per record: on-board result, Python recomputation, agreement, flags
  dump_info.txt       device info line, PC time of the dump, port
Analysis scripts can read a dump as session '../device_logs/<folder>' (paths are relative to data/).

The board has no real-time clock. Times are reconstructed only for records made since the last
power-up (PC time at dump minus elapsed board milliseconds); older records keep boot number + ms.
Close collect.py / Serial Monitor first: only one program can open the port.
"""
import argparse
import csv
import json
import struct
import sys
import time
import zlib
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import onboard_model as M  # noqa: E402

W = M.W
REC = 1024
FMT = '<IHBBIIIIIBBHBbBBffffHBB20I240H20B20B364sI'
assert struct.calcsize(FMT) == REC
FIELDS = ['magic', 'format', 'kind', 'n_frames', 'seq', 'boot', 'dark_seq', 'water_seq', 'model_id', 'gain_code',
          'atime', 'astep', 'led', 'cls', 'type_status', 'conc_status', 'angle', 'angle2', 'conc', 'spread',
          'good_mask', 'n_shape', 'n_conc']
MAGIC, NO_SEQ = 0x324C534A, 0xFFFFFFFF
KINDS = {0: 'dark', 1: 'water', 2: 'sample'}
CSV_COLS = (['capture_id', 'timestamp', 'kind', 'juice', 'concentration_pct', 'sample_id', 'reference_id', 'frame',
             'arduino_ms', 'led', 'gain', 'atime', 'astep'] + [f'raw_{w}' for w in W] + [f'T_{w}' for w in W]
            + [f'A_{w}' for w in W] + [f'valid_{w}' for w in W])


def parse_record(b):
    v = struct.unpack(FMT, b)
    r = dict(zip(FIELDS, v[:23]))
    r['frame_ms'] = list(v[23:43]); r['raw'] = np.array(v[43:283], dtype=float).reshape(20, 12)
    r['status2'] = list(v[283:303]); r['astatus'] = list(v[303:323])
    r['crc_ok'] = r['magic'] == MAGIC and (zlib.crc32(b[:REC-4]) & 0xFFFFFFFF) == v[324]
    n = r['n_frames'] if 0 < r['n_frames'] <= 20 else 20
    r['frame_ms'] = r['frame_ms'][:n]; r['raw'] = r['raw'][:n]
    r['status2'] = r['status2'][:n]; r['astatus'] = r['astatus'][:n]
    return r


def gain_value(code):
    return 0.5 if code == 0 else 2 ** (code - 1)


def cid(seq): return f'D{seq:04d}' if seq != NO_SEQ else ''


def per_frame(x, dark, water):
    """Per-frame T, A and validity exactly as collect.analyse()."""
    d = dark.mean(0); r = water.mean(0) - d; s = x - d
    noise = np.maximum(dark.std(0, ddof=1), 1)
    ok = (r > 5*noise) & (s > 5*noise) & (x < M.LIMIT) & (water.max(0) < M.LIMIT) & (dark.max(0) < M.LIMIT)
    T = np.full(x.shape, np.nan); np.divide(s, r, out=T, where=ok)
    with np.errstate(divide='ignore', invalid='ignore'):
        A = -np.log10(T)
    return T, A, ok


def process_dump(info_line, hex_lines, pc_time, outdir, port=''):
    """info_line: 'LOGINFO,...'; hex_lines: list of 'LOG,<n>,<hex>'. Writes the dump folder. Returns summary."""
    p = info_line.split(',')
    info = dict(fw=p[1], rec=int(p[2]), count=int(p[3]), capacity=int(p[4]), boot=int(p[5]), now_ms=int(p[6]),
                model_id=int(p[7], 16), log_status=','.join(p[8:]))
    if info['rec'] != REC: raise SystemExit(f"record size {info['rec']} != {REC}: firmware/tool mismatch")
    blobs = [bytes.fromhex(line.split(',', 2)[2].strip()) for line in hex_lines]
    recs = [parse_record(b) for b in blobs]
    outdir.mkdir(parents=True, exist_ok=False)
    (outdir/'raw_records.bin').write_bytes(b''.join(blobs))
    by_seq = {r['seq']: r for r in recs if r['crc_ok']}

    def when(r, ms):
        if r['boot'] == info['boot'] and ms <= info['now_ms']:
            return (pc_time - timedelta(milliseconds=info['now_ms'] - ms)).isoformat(timespec='seconds'), 'estimated'
        return f"unknown(boot{r['boot']},+{ms/1000:.0f}s)", 'unknown'

    model_path = HERE/'AS7343_Standalone'/'model.json'
    model = json.loads(model_path.read_text(encoding='utf-8')) if model_path.exists() else None
    results = []
    with (outdir/'frames.csv').open('w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f); wr.writerow(CSV_COLS)
        for r in recs:
            if not r['crc_ok']:
                results.append(dict(seq=r['seq'], crc_ok=False)); continue
            kind = KINDS.get(r['kind'], f"kind{r['kind']}")
            x = r['raw']; n = len(x)
            T = A = np.full(x.shape, np.nan); ok = np.zeros(x.shape, bool)
            if kind == 'dark': ref = cid(r['seq'])
            elif kind == 'water': ref = f"{cid(r['dark_seq'])}+{cid(r['seq'])}"
            else: ref = f"{cid(r['dark_seq'])}+{cid(r['water_seq'])}"
            d, w = by_seq.get(r['dark_seq']), by_seq.get(r['water_seq'])
            py = {}
            if kind == 'sample' and d is not None and w is not None:
                T, A, ok = per_frame(x, d['raw'], w['raw'])
                Am, good = M.absorbance(x, d['raw'], w['raw'])
                if model is not None and model['model_id'] == r['model_id']:
                    q = M.predict(Am, model)
                    py = dict(py_type_status=M.TYPE_STATUS[q['type_status']],
                              py_juice=model['classes'][q['cls']] if q['cls'] >= 0 else '', py_angle=q['angle'],
                              py_conc=q['conc'], py_conc_status=M.CONC_STATUS[q['conc_status']],
                              agree=(q['type_status'] == r['type_status'] and q['cls'] == r['cls']
                                     and q['conc_status'] == r['conc_status']
                                     and (np.isnan(q['conc']) and np.isnan(r['conc'])
                                          or abs(q['conc'] - r['conc']) < 1e-3*max(1, abs(q['conc'])))))
                else:
                    py = dict(agree='model differs from model.json: not recomputed')
            ts0, source = when(r, r['frame_ms'][0])
            for i in range(n):
                ts, _ = when(r, r['frame_ms'][i])
                sid = f"DEV{r['seq']:04d}" if kind == 'sample' else ''
                wr.writerow([cid(r['seq']), ts, kind, '', '', sid, ref, i+1, r['frame_ms'][i], r['led'],
                             gain_value(r['gain_code']), r['atime'], r['astep']] + x[i].astype(int).tolist()
                            + T[i].tolist() + A[i].tolist() + ok[i].astype(int).tolist())
            sat = any((s2 & 0x18) or (a & 0x80) for s2, a in zip(r['status2'], r['astatus']))
            classes = model['classes'] if model else []
            results.append(dict(
                seq=r['seq'], capture_id=cid(r['seq']), boot=r['boot'], kind=kind, time=ts0, time_source=source,
                dark_seq=cid(r['dark_seq']), water_seq=cid(r['water_seq']), model_id=f"0x{r['model_id']:08X}",
                gain=gain_value(r['gain_code']), atime=r['atime'], astep=r['astep'], hw_saturation_flag=sat,
                onboard_type_status=M.TYPE_STATUS[r['type_status']] if r['type_status'] < len(M.TYPE_STATUS) else '',
                onboard_juice=classes[r['cls']] if 0 <= r['cls'] < len(classes) else '',
                onboard_angle_deg=r['angle'], onboard_conc=r['conc'], onboard_spread=r['spread'],
                onboard_conc_status=M.CONC_STATUS[r['conc_status']] if r['conc_status'] < 5 else '',
                n_shape=r['n_shape'], n_conc=r['n_conc'], crc_ok=True, **py))
    import pandas as pd
    pd.DataFrame(results).to_csv(outdir/'device_results.csv', index=False, float_format='%.5g')
    bad = sum(not r['crc_ok'] for r in recs)
    summary = dict(records=len(recs), expected=info['count'], crc_failures=bad,
                   complete=len(recs) == info['count'] and bad == 0)
    (outdir/'dump_info.txt').write_text(
        f"{info_line}\nPC time at dump: {pc_time.isoformat(timespec='seconds')}\nport: {port}\n{summary}\n", encoding='utf-8')
    return summary


# ---------------------------------------------------------------- serial
def open_port(port):
    import serial
    from serial.tools import list_ports
    if not port:
        for p in list_ports.comports(): print(p.device, p.description)
        port = input('Arduino COM port: ').strip()
    ser = serial.Serial(port, 115200, timeout=1)
    time.sleep(1.0); ser.reset_input_buffer()
    return ser, port


def command(ser, cmd):
    ser.write((cmd + '\n').encode()); ser.flush()


def read_until(ser, prefix_end, keep, timeout):
    """Collect lines whose prefix is in keep until a line starts with prefix_end."""
    out, deadline = [], time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = ser.readline().decode(errors='replace').strip()
        if not line: continue
        if line.startswith('ERR,UNKNOWN_COMMAND'):
            raise SystemExit(f'Firmware does not support this command ({line}). V2.2 keeps no flash log.')
        if line.startswith(prefix_end): out.append(line); return out
        if line.split(',', 1)[0] in keep: out.append(line); deadline = time.monotonic() + timeout
    raise SystemExit(f'Timeout waiting for {prefix_end}: is AS7343_STANDALONE_V2.0 uploaded and the port free?')


def do_dump(ser, port):
    command(ser, 'DUMP')
    lines = read_until(ser, 'LOGEND', {'LOGINFO', 'LOG'}, 10)
    pc_time = datetime.now()
    info = next((l for l in lines if l.startswith('LOGINFO')), None)
    if info is None: raise SystemExit('No LOGINFO line received')
    logs = [l for l in lines if l.startswith('LOG,')]
    end = int(lines[-1].split(',')[1])
    out = HERE/'device_logs'/pc_time.strftime('%Y%m%d_%H%M%S_%f')
    s = process_dump(info, logs, pc_time, out, port)
    s['complete'] = s['complete'] and end == len(logs)
    print(info); print(s); print('Saved to', out)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=['info', 'dump', 'erase', 'selftest'])
    ap.add_argument('--port')
    ap.add_argument('--yes', action='store_true', help='erase without typing ERASE (still dumps and verifies first)')
    a = ap.parse_args()
    ser, port = open_port(a.port)
    with ser:
        if a.action == 'info':
            command(ser, 'INFO'); print(read_until(ser, 'INFO', set(), 5)[-1])
        elif a.action == 'selftest':
            command(ser, 'SELFTEST')
            lines = read_until(ser, 'SELFTEST_END', {'SELFTEST'}, 5)
            print('\n'.join(lines))
            _, passed, total = lines[-1].split(',')
            sys.exit(0 if passed == total else 1)
        elif a.action == 'dump':
            do_dump(ser, port)
        else:
            s = do_dump(ser, port)
            if not s['complete']:
                raise SystemExit('Dump incomplete or CRC errors: NOT erasing. Run dump again.')
            if not a.yes and input(f"{s['records']} records saved. Type ERASE to erase the device log: ").strip() != 'ERASE':
                print('Not erased.'); return
            command(ser, 'ERASE ALL')
            print(read_until(ser, 'ERASED', set(), 60)[-1])


if __name__ == '__main__':
    main()
