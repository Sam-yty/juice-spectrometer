# Reproduce the coursework results offline

Use Python 3.10 or later in the project root. No board is required. Keep the supplied model installed.

    python -m pip install -r requirements.txt
    python software/onboard_model.py
    python software/validation.py
    python software/capture_analysis.py
    python software/report_figures.py
    python software/independent_test.py
    python software/docs_figures.py
    python software/tests/check_report.py
    python software/tests/check_folds.py

The last two commands check the results and the separation of training and validation groups. Generated PDFs are in `results/figures/`.
For an optional host comparison with C++17, compile `software/tests/host_algo_test.cpp` and pass the executable path to
`python software/tests/test_onboard_algo.py`. For example, on Linux with g++:

    g++ -std=c++17 software/tests/host_algo_test.cpp -o host_test
    python software/tests/test_onboard_algo.py ./host_test

The 10 December phone export (13:05 UTC) contains 25 events dated that day with 20 frames each.
Phone logging is checked separately from offline validation.
The separate unlabelled export is excluded. See `data/phone/notes.txt`.

The training manifest covers 57 captures. Validation adds three stirred captures, then holds out one of 58
juice, state and concentration combinations at a time. The two repeated combinations stay together in their
respective folds. Concentrations are volume percentages of stock juice in water. Settled samples were measured
directly, without removing the clear layer.

Each training capture contributes one mean absorbance spectrum. Each held-out capture receives one prediction.
For each fold the remaining captures determine the class references, ratio thresholds, rejection angle and
concentration curves. The same products informed the choice of bands and method, so this is internal validation.

## Method

Absorbance is A = −log10[(S − D)/(W − D)] in each channel, where S is the sample, D the dark and W the water signal.

1. **Juice.** The class is the one whose centroid spectrum has the smallest spectral angle to the sample (nine bands,
   425–690 nm). There are six classes: apple and blackcurrant (clear), and pineapple and orange, each clear (settled)
   and turbid (freshly stirred). Pineapple and orange are then separated by A(475)/A(550), with one threshold for
   each state. The deployed rejection angle is 14.5°.
   The angle requires at least five usable bands with A up to 2. The ratio needs valid readings with
   A(475) at most 3 and A(550) above 0.03. Insufficient light can trigger a request for fivefold dilution.
2. **Concentration.** An inverse calibration c(A) per class and band, averaged over the bands whose calibration
   points span at least 0.2 in A.

## Performance and limitations

The main results are in [capture_analysis](capture_analysis/). Plots and their underlying values are in [figures](figures/).

* `captures.csv` records 60 held-out predictions. The nearest angle alone identified 51 captures.
  The ratio corrected five stirred orange captures (40-80%). Two other captures were misclassified and
  the two strongest stirred orange samples prompted dilution. `pooled_states.csv` holds both states out
  together at each concentration (40 folds), giving the same classifications.
* Concentration RMSE is 3.45 percentage points for 56 correct classifications, including seven estimates
  displayed as bounds. Using just the 49 numerical readings gives 3.43 points.
* `confusion_counts.csv` counts captures. `confusion_noise_fractions.csv` gives row fractions over 100
  simulations of those same captures. Adding independent Gaussian noise (SD 0.01 in absorbance) to each
  band of each held-out mean gave 87.8% accuracy (`noise_trials.csv`). Adding it to individual frames
  before averaging gave 93.3% (`noise_before_average.csv`). Neither test refits on noisy data.
* `offsets.csv` shifts all bands together. The water reinsertion extremes of -0.038 and +0.014 gave
  48 and 52 correct captures. Orientation was not logged separately. `figures/figure_numbers.json`
  compares the local slope prediction with reprocessing five refills using a second blank.
* The independent test uses the stored blank and fixed model. The 30 preparations gave 41 captures, including
  11 additional readings after two days of settling. Routine accuracy was 28/30 with two rejections.
  RMSE over correct identifications was 5.0 points (apple 6.2, blackcurrant 5.3, orange 4.1, pineapple 2.9).
  The operator reported reversed 70% and 90% pineapple labels. The analysis uses capture_flags.csv for the
  corrected stirred concentrations and pair IDs. The session's metadata_corrections.txt records the assumption.
  With the recorded concentrations the same predictions give 7.4 points. Neither version enters training.
  All 11 settled readings were classified as turbid. Across all captures, 39/41 juices and 28/41 joint labels
  were correct. The settled subset therefore has no class-conditional RMSE. In independent_test/summary.json,
  mixing compares absolute errors regardless of predicted state, using ten complete pairs. The stirred 90% orange
  was rejected. The orange_50 entries apply both calibration curves to each of two settled spectra.
* `validation/` contains frame-level diagnostics, a separate frame-weighted comparison and supporting
  measurements for the benchtop and refill figures. Longer recordings have more weight in that comparison.
* One product was tested per juice. Grape passed as blackcurrant. Check calibration on a new product or device.
  Stir cloudy juice immediately before filling the cuvette.

## Data notes

* `frames.csv` has one row per frame: metadata, raw counts, T, A and validity for each channel. Corrected metadata
  are documented in `metadata_corrections.txt`, with the original file kept as `frames.original.csv`.
* Firmware settings: gain 256×, ATIME 99, ASTEP 599, except `20261127_130110_697602` (gain 16×, ATIME 29). In
  `20261201_134502_409323` the LED level looks inverted (dark bright, water dark), so it is not used as a blank.
* Use the manifest and validation outputs above for the report. Historical sessions are excluded unless
  explicitly referenced by the scripts.
