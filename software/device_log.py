"""Query standalone firmware over USB. Phone logging uses the browser app."""
import argparse
import sys
import time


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
            raise SystemExit(f'Firmware does not support this command ({line}).')
        if line.startswith(prefix_end): out.append(line); return out
        if line.split(',', 1)[0] in keep: out.append(line); deadline = time.monotonic() + timeout
    raise SystemExit(f'Timeout waiting for {prefix_end}: is the standalone sketch uploaded and the port free?')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=['info', 'selftest'])
    ap.add_argument('--port')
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


if __name__ == '__main__':
    main()
