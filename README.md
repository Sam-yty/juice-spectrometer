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
| `AS7343_Standalone/` | Firmware V2.4 for standalone use (V2.3, the clear-juice-only model, is in `firmware_archive/V2_3_clear_model/`). It detects a cuvette automatically, shows the result on the LCD and sends it over Bluetooth LE. Blank: the stored one by default, or a new water blank on request from the phone. `model.h` is generated. |
| `phone_app/index.html` | Web Bluetooth page. It shows the absorbance and the sample-versus-blank signal (last result or live), can trigger a recalibration, and stores the results and raw frames on the phone (CSV export). |
| `collect.py` | PC acquisition: dark, water and sample captures. It writes `data/<session>/frames.csv`. |
| `onboard_model.py` | Trains and evaluates the on-board algorithm with leave-one-out, and writes `model.h` and `model.json`. |
| `analyse_*.py`, `evaluate_discrimination.py`, `identify_unknown.py`, `plot_*.py` | Offline analysis. |
| `device_log.py` | USB tool for the standalone firmware: `info`, `selftest`. |
| `tests/` | Offline tests: dump processing, and C++ against Python for the algorithm. |
| `data/` | Raw data: one folder per acquisition session, every frame of every capture. |
| `analysis_results/` | Figures and tables produced by the scripts. |
| `firmware_archive/` | Exact sources and binaries of earlier firmware (V1.0, V1.1), and which session used which version. |
| `hardware/` | Enclosure (OpenSCAD source + STL, V8.7), the optical-path fixture and the bill of materials (`BOM.csv`). |
| `report_figures.py`, `docs_figures.py` | Figures for the coursework report and its documentation appendix (written to `report/figures/`). |

Setup and operating notes for each part are in `README.txt`.

## Method in one paragraph

Absorbance is computed as A = −log10[(S − D)/(W − D)] in 12 channels (405–855 nm), where S is the sample signal, D is
dark and W is water; each value is the mean of 20 frames. The juice type is the class whose centroid
absorbance *shape* has the smallest spectral angle to the sample (425–690 nm). Under Beer–Lambert the shape
does not depend on concentration. Above a rejection angle the sample is reported as "not recognised".
Since V2.4 (2026-12-08) there are six classes: juice × state, where *clear* = juice that has settled (or is clear,
apple and blackcurrant) and *turbid* = freshly stirred pineapple or orange. Particle scattering flattens the
spectrum, so stirred pineapple and stirred orange are only ~3° apart. The class with the smallest angle fixes the
state, and pineapple versus orange is then decided by A(475)/A(550) against a threshold for that state; the
direction reverses between the clear and turbid states. If A(475) > 3, the device asks for a 1 + 4 dilution.
Concentration uses per-class inverse calibrations c(A) at 4–8 wavelengths (quadratic, or an isotonic
piecewise-linear table where c(A) is not monotonic over the range, i.e. turbid orange), averaged over the
wavelengths whose calibration points span at least 0.2 in A. Narrower channels (e.g. blackcurrant at 640/690 nm)
turn a small blank error into a large concentration error and are not used (model 0xEB03E674, 2026-12-10).

## Status and known limitations (2026-12-10)

* Training and validation data come from one stock bottle per juice (apple, pineapple, orange, blackcurrant).
  The leave-one-out figures are therefore optimistic: an orange juice measured on another day was identified
  correctly, but its concentration read 12 % instead of 100 % (model 0xEB03E674).
* V2.4.1 (two-step model 0xEB03E674) is on the board: `selftest` 12/12 PASS on 2026-12-10 (C++ identical to Python
  within 1e-6, including the AMBIGUOUS, TOO_DARK and NOT_RECOGNISED cases). The automatic detection and
  recalibration thresholds are still provisional.
* Leave-one-out (model 0xEB03E674, 2026-12-10): juice correct apple 10/10, clear pineapple 7/8 (20 % → apple), clear orange
  10/10, blackcurrant 9/10 (10 % → pineapple), turbid pineapple 10/10, turbid orange 7/9 (90 % → dilute, 100 %
  → too dark; no wrong juice). Concentration RMSE (% units): 2.67, 3.10, 1.16, 2.77, 2.48, 7.00. Grape is accepted
  as blackcurrant (6° away): both are anthocyanin spectra and cannot be separated by shape.
* Settled and freshly stirred juice cannot be told apart reliably from one measurement (shape change 0.6–1.7°).
  Measuring the same cuvette before and after stirring can: A(600) settled/stirred = 0.81–0.94.
* By default the device uses a stored blank (dark from 2026-12-02, laboratory ultrapure water from 2026-12-04).
  Water on the PC set-up read within ±0.014 AU of it on four of five days (−0.04 on 2026-12-08); re-inserting
  the same water cuvette in the standalone device gave −0.038 to +0.014 AU, depending on its orientation. A new
  water blank can be measured from the phone; it lasts until the phone reconnects.

## Data

`data/<YYYYMMDD_HHMMSS_ffffff>/frames.csv` has one row per frame, with metadata, raw counts, T, A and validity
for each channel. Captures flagged as faulty, and relabelled metadata, are documented in the session folders
(`metadata_corrections.txt`, `frames.original.csv`) and in the analysis scripts.

## Licences

* Software (`*.py`, firmware, `phone_app/`): MIT, see `LICENSE`.
* Hardware design files (`hardware/`): CERN-OHL-P-2.0, see `hardware/LICENSE`.
* Data (`data/`, `analysis_results/`): CC BY 4.0, see `data/LICENSE`.
