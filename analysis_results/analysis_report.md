# Latest juice measurement analysis

Only the latest session is calibrated; no V1.0/V1.1 comparison is performed. Source: `data\20261201_135312_766244\frames.csv`.

## Acquisition audit
- 20261201_134502_409323/C0001: dark, 20 frames; mean raw range 69.00–6817.20 counts.
- 20261201_134502_409323/C0002: water, 20 frames; mean raw range 0.00–3.00 counts.
- 20261201_134502_409323/C0003: water, 20 frames; mean raw range 0.00–3.00 counts.
- 20261201_135312_766244/C0001: dark, 20 frames; mean raw range 0.00–3.00 counts.
- 20261201_135312_766244/C0002: water, 20 frames; mean raw range 86.45–8603.90 counts.
- 20261201_135312_766244/C0003: sample, 20 frames; mean raw range 26.55–1292.25 counts.

Latest CSV metadata: gain 256, ATIME 99, ASTEP 599. LED metadata is 0 for dark and 1 for water/sample. The checked-in firmware instead sets gain 16, ATIME 29 and does not emit the CFG acknowledgement required by collect.py. Thus the checked-in code is not a reproducible record of this capture; CSV settings are recorded metadata, not independently verified register values. Archive the actual uploaded sketch and library version next time. Latest data contains only one orange sample, not apple/red juice, and no independent water validation. Earlier-session water data cannot validate this session without additional evidence of unchanged setup. Earlier-session high dark counts are suspicious; LED polarity, illumination and metadata need checking, but the cause is not established.

## Methods and limitations
All 12 original wavelength labels are preserved. Statistics use sample SD (ddof=1). CV=100 SD/mean; undefined for zero mean. Signal/background=raw mean/dark mean, undefined at zero background. A zero SD can arise from integer quantisation and does not imply zero sensor noise. A provisional noise floor max(dark SD,1 count) avoids treating constant quantised dark data as noiseless. Reliable channels require reference and every sample frame corrected signal >5 times this floor. This is an operational screen, not a validated detection limit. Near-ceiling threshold is 95% of min(65535,(ATIME+1)(ASTEP+1)) using recorded settings; absence of digital clipping does not rule out analog saturation without status registers.

T=(sample-dark mean)/(water mean-dark mean). A=-log10(T), evaluated per valid frame and then averaged. A(mean T) may differ slightly from mean A. Invalid measured T values remain explicitly flagged in the table; reliable absorbance is blank. T>1 is flagged without clipping. Plot lines break at invalid channels. Error bars describe frame variability with fixed calibration means, not total uncertainty or independent preparation repeatability. Calibration uncertainty, cuvette placement and drift are not included. The 12 bands have finite bandwidths and different responses; raw counts are not spectral power. Turbid juice attenuation includes scattering and geometry effects, so reported absorbance is apparent absorbance.

## Numerical results
```
capture_id  wavelength_nm  corrected_sample_mean  corrected_water_mean  T_measured_mean         T_sd  T_above_1_frames  valid   A_mean         A_sd reason
     C0003            405                  33.00                283.70         0.116320 1.423831e-17                 0   True 0.934345 1.139065e-16  valid
     C0003            425                 597.00               5304.60         0.112544 3.963786e-04                 0   True 0.948681 1.528318e-03  valid
     C0003            450                1095.00               8603.90         0.127268 4.587475e-04                 0   True 0.895284 1.563945e-03  valid
     C0003            475                 513.10               3343.75         0.153450 5.125149e-04                 0   True 0.814034 1.449534e-03  valid
     C0003            515                 945.40               4390.95         0.215306 7.477040e-04                 0   True 0.666945 1.507126e-03  valid
     C0003            550                 406.00               1670.25         0.243077 7.769923e-04                 0   True 0.614258 1.386626e-03  valid
     C0003            555                1290.25               5202.35         0.248013 8.128368e-04                 0   True 0.605528 1.422184e-03  valid
     C0003            600                1007.95               3562.35         0.282945 9.615909e-04                 0   True 0.548300 1.474794e-03  valid
     C0003            640                 532.05               1641.30         0.324164 1.109004e-03                 0   True 0.489238 1.484509e-03  valid
     C0003            690                 207.70                588.50         0.352931 1.245021e-03                 0   True 0.452313 1.530713e-03  valid
     C0003            745                  26.55                 86.45         0.307114 5.904196e-03                 0   True 0.512777 8.365960e-03  valid
     C0003            855                  32.05                105.90         0.302644 2.111490e-03                 0   True 0.519078 2.988273e-03  valid
```

## Interpretation and next measurements
Usable bands are those marked valid in absorbance_results.csv, under the provisional screen above. Weak reference bands cannot establish strong juice absorption because incident signal is already limited. Weak NIR reference signal is compatible with limited white LED NIR emission, but LED spectral output, detector response and geometry cannot be separated with these measurements. Measure source/reference response with a suitable additional light source and controlled geometry before assigning a cause.

Use five independent cuvette removals/refills for water and each juice, with 20 frames each; repeat on three days and bracket samples with water checks and a final dark. Record physical LED state, cuvette orientation, path length, dilution and actual firmware. For a dilution experiment prepare independent 0,10,25,50,75,100% v/v samples in triplicate, randomise acquisition and compare against a laboratory spectrophotometer using matched dilutions/path length and band-averaged spectra where possible. Check linearity and scattering before concentration regression. For classification collect independently labelled juice batches/preparations across days, then split by preparation/batch/day rather than frame. Twenty correlated frames from one sample do not justify ML training. Do not increase gain solely to improve weak bands without a controlled exposure series and saturation flags; verify stability and optical coupling first. Averaging may reduce random variation but cannot fix absent reference light, quantisation, drift or scattering.
