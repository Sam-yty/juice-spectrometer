# Juice spectrometer (AS7343)

A low-cost, open-source spectrophotometer that identifies fruit juices and estimates their concentration in
water. It uses an AS7343 multispectral sensor, a white LED, an Arduino Nano 33 BLE Sense Rev2 and a 240 × 280 LCD.
Built for the *Principles of Sensing* MRes coursework, University of Cambridge, 2026.

**Phone app:** <https://sam-yty.github.io/juice-spectrometer/phone_app/>. Open it in Chrome on Android or a
desktop computer. On an iPhone, open it in the free **Bluefy** browser, because iOS browsers have no Web Bluetooth.

## Repository layout

| Path | Contents |
|---|---|
| `AS7343_Lab/` | Firmware V1.2 for PC data collection with `collect.py`. All of the data in `data/` was taken with V1.x. |
| `AS7343_Standalone/` | Firmware V2.3 for standalone use. It detects a cuvette automatically, shows the result on the LCD and sends it over Bluetooth LE. Blank: the stored one by default, or a new water blank on request from the phone. `model.h` is generated. |
| `phone_app/index.html` | Web Bluetooth page. It shows the absorbance and the sample-versus-blank signal (last result or live), can trigger a recalibration, and stores the results and raw frames on the phone (CSV export). |
| `collect.py` | PC acquisition: dark, water and sample captures. It writes `data/<session>/frames.csv`. |
| `onboard_model.py` | Trains and evaluates the on-board algorithm with leave-one-out, and writes `model.h` and `model.json`. |
| `analyse_*.py`, `evaluate_discrimination.py`, `identify_unknown.py`, `plot_*.py` | Offline analysis. |
| `device_log.py` | USB tool for the standalone firmware: `info`, `selftest`. |
| `tests/` | Offline tests: dump processing, and C++ against Python for the algorithm. |
| `data/` | Raw data: one folder per acquisition session, every frame of every capture. |
| `analysis_results/` | Figures and tables produced by the scripts. |
| `firmware_archive/` | Exact sources and binaries of earlier firmware (V1.0, V1.1), and which session used which version. |
| `hardware/` | Enclosure (OpenSCAD source + STL, V8) and the optical-path fixture. |

Setup and operating notes for each part are in `README.txt`.

## Method in one paragraph

Absorbance is computed as A = −log10[(S − D)/(W − D)] in 12 channels (405–855 nm), where S is the sample signal, D is
dark and W is water; each value is the mean of 20 frames. The juice type is the class whose centroid
absorbance *shape* has the smallest spectral angle to the sample (425–690 nm). Under Beer–Lambert the shape
does not depend on concentration. Above a rejection angle the sample is reported as "not recognised". The
concentration comes from per-juice quadratic calibration curves at 4–5 wavelengths, averaged.

## Status and known limitations (2026-12-07)

* Training and validation data come from one stock bottle per juice (apple, pineapple, orange, blackcurrant).
  The leave-one-out figures are therefore optimistic: an orange juice measured on another day was identified
  correctly, but its concentration read about 35 % instead of 100 %.
* The on-board algorithm passes its self-test on the board (8/8 vectors identical to the Python reference).
  Firmware V2.3 and the phone app have **not yet been tested together on the hardware**; the detection and
  recalibration thresholds are provisional.
* By default the device uses a stored blank (dark and water references from 2026-12-02 and 2026-12-04, the ones
  the model was trained with). Water measured on another day read between −0.014 and +0.002 AU against it. A new
  water blank can be measured from the phone; it lasts until the phone reconnects.

## Data

`data/<YYYYMMDD_HHMMSS_ffffff>/frames.csv` has one row per frame, with metadata, raw counts, T, A and validity
for each channel. Captures flagged as faulty, and relabelled metadata, are documented in the session folders
(`metadata_corrections.txt`, `frames.original.csv`) and in the analysis scripts.

## Licences

* Software (`*.py`, firmware, `phone_app/`): MIT, see `LICENSE`.
* Hardware design files (`hardware/`): CERN-OHL-P-2.0, see `hardware/LICENSE`.
* Data (`data/`, `analysis_results/`): CC BY 4.0, see `data/LICENSE`.
