"""Read absorbance scans from a Thermo Scientific INSIGHT workbook (.iwbk).
Layout found by inspection: every data vector is an int32 count (401) followed by 401 little-endian doubles,
ordered 800 -> 400 nm in 1 nm steps. Each sample (header 'UVSpectrum' + Sample ID) has an absorbance vector and,
after an 'original data' header, the transmittance of the same scan; the two are checked against each other.
The array order was confirmed by the blackcurrant absorbance peak at 521 nm.

Usage:  py -3.10 read_iwbk.py <workbook.iwbk> <out.csv>   (columns = Sample ID, rows = wavelength 400-800 nm)
Used for SPEC/Benchtop_20261211_spectra.csv."""
import re, sys, numpy as np, pandas as pd
def read(path):
    b = open(path, 'rb').read()
    heads = [(m.start(), m.group(1).decode()) for m in re.finditer(rb'UVSpectrum[\x01-\x7f]([ -~]{3,40}?)(?:[^ -~]|$)', b)]
    vec = []
    for m in re.finditer(rb'\x91\x01\x00\x00', b):
        a = np.frombuffer(b[m.end():m.end()+3208], '<f8') if m.end()+3208 <= len(b) else None
        if a is not None and np.all(np.isfinite(a)) and np.abs(a).max() < 20 and np.count_nonzero(a) > 300:
            h = [s for p, s in heads if p < m.start()]
            vec.append((h[-1] if h else '', a[::-1].copy()))          # -> 400 ... 800 nm
    out = {}
    for (h1, A), (h2, T) in zip(vec[::2], vec[1::2]):
        assert h2.startswith('original data') and not h1.startswith('original data'), (h1, h2)
        name = re.match(r'(.*?Juice|Water blank)', h1).group(1)
        dev = np.max(np.abs(-np.log10(T) - A)); assert dev < 1e-6, (name, dev)
        out[name] = A
    print(f'{len(out)} samples; absorbance equals -log10(transmittance) for every sample')
    return pd.DataFrame(out, index=pd.Index(np.arange(400, 801), name='wavelength_nm'))
if __name__ == '__main__':
    df = read(sys.argv[1]); df.to_csv(sys.argv[2], float_format='%.5f'); print(df.shape)
