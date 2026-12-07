# Follow-up water and pineapple measurements

Source: data/20261202_113420_164413/frames.csv (now 80 frames). C0003 is new water; C0004 is Pineapple_004. Each capture has 20 frames. No dark exists in this session. Recorded settings match earlier session (gain 256, ATIME 99, ASTEP 599); actual firmware mismatch remains unresolved.

The water reference changed by only -0.18% to +0.60% at 425-690 nm against the earlier 11:17 session water. New water frame CV is approximately 0.02-0.06% in these bands. This does not support persistent common illumination drift as the sole explanation for much larger pineapple changes, but two water measurements do not rule out transient drift during samples or cuvette/geometry effects.

Pineapple_004 is 2.43-3.05% higher than Pineappe_003 at 425-690 nm. Within the new capture, CV is 0.07-0.26%, and final/initial five-frame mean changes are between -0.46% and +0.05% in those bands. Thus the latest capture is internally stable, while the sequence of pineapple captures has changed. Settling/clearing, bubbles and changed coupling after water replacement remain hypotheses. Record mixing and waiting time and measure a longer stationary sample time series.

water_normalised_results.csv provides sample/new-water ratios and -log10 ratios WITHOUT dark subtraction. The same new water is applied retrospectively to earlier captures only as a diagnostic, not a claim of contemporaneous calibration. Separate estimated columns use the earlier session's measured dark, explicitly assuming stable background. These estimates must not be labelled fully calibrated current-session measurements. Raw CSV files remain unchanged. Stored valid=0 and T/A=NaN reflect the intended raw-only acquisition, not a raw-signal fault.
