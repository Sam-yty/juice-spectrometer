"""Check the published dataset after validation.py, capture_analysis.py and report_figures.py."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[2]
out = root / "results" / "validation"
# Main report: each capture contributes one mean spectrum in both fitting and scoring.
base = root / "results" / "capture_analysis"
data = pd.read_csv(base / "captures.csv")
assert len(data) == data.spec.nunique() == 60
assert data.angle_ok.sum() == 51 and data.class_ok.sum() == 56
changed = data[data.angle_ok != data.class_ok]
assert set(changed.cls) == {"Orange (turbid)"} and sorted(changed.conc) == [40, 50, 60, 70, 80]
dark = data[data.outcome == "dilute"].set_index("conc")
assert len(dark) == 2 and pd.isna(dark.loc[90, "A475"]) and dark.loc[100, "usable_bands"] == 4
correct = data[data.class_ok]
assert (correct.status != "OK").sum() == 7 and correct.conc_pred.notna().all()
assert abs(np.sqrt(((correct.conc_pred - correct.conc)**2).mean()) - 3.45248) < .00001
other = pd.read_csv(base / "pooled_states.csv")
assert other.set_index("spec").outcome.sort_index().equals(data.set_index("spec").outcome.sort_index())
for filename, acc in [("noise_trials.csv", .878), ("noise_before_average.csv", .933)]:
    trials = pd.read_csv(base / filename)
    assert len(trials) == 100 and trials.n.eq(60).all() and np.isclose(trials.accuracy.mean(), acc)
shifts = pd.read_csv(base / "offsets.csv", index_col="offset")
assert shifts.loc[[-.038, .014], "correct"].tolist() == [48, 52]
print("PASS: capture-level predictions, ratio, display limits, noise and offsets")

# Supplementary frame-weighted diagnostics.
caps = pd.read_csv(out / "captures.csv")
frames = pd.read_csv(out / "frames.csv")
offsets = pd.read_csv(out / "capture_offsets.csv").set_index("offset")
summary = json.loads((out / "summary.json").read_text())
assert len(pd.read_csv(root / "data/training_manifest.csv")) == 57
assert len(caps) == caps.spec.nunique() == 60
assert len(caps.groupby(["cls", "conc"])) == summary["cups"] == 58
assert caps.class_ok.sum() == 56 and caps.conc_pred.count() == 58
assert caps.status.value_counts().to_dict() == summary["capture_status"] == {
    "OK": 51, "ABOVE_RANGE": 3, "BELOW_RANGE": 4, "NO_ID": 2}
assert len(frames) == 720 and frames.juice_ok.sum() == 685 and frames.conc_pred.count() == 710
assert set(frames.spec) == set(caps.spec)
for data, key, expected in [(caps, "raw_capture_means", 3.4501), (frames, "raw", 2.7602)]:
    valid = data[data.class_ok & data.conc_pred.notna()]
    value = np.sqrt(((valid.conc_pred-valid.conc)**2).mean())
    assert abs(value-expected) < 0.0001 and abs(value-summary[key]["rmse_correct_class"]) < 0.0001
for key, accuracy, error in [("noise_single_frame", 86.3, 3.0), ("noise_frames_averaged", 93.3, 3.5)]:
    stats = summary[key]["mean"]
    assert round(stats["class_accuracy"]*100,1)==accuracy and round(stats["rmse_correct_class"],1)==error
for delta, correct, finite, rmse in [(-.038,48,52,5.934), (0,56,58,3.467), (.014,52,55,4.128)]:
    row = offsets.loc[delta]
    assert row.correct == correct and row.finite == finite and abs(row.rmse-rmse)<0.001
fig = json.loads((root / "results/figures/figure_numbers.json").read_text())
refills = pd.read_csv(out / "repeat_captures.csv")
for label, values in fig["error_budget"].items():
    juice = label.split()[0]
    subset = refills[(refills.juice == juice) & (refills.conc == (50 if juice == 'Blackcurrant' else 40))]
    assert len(subset) == 5
    delta = subset.conc_pred_other_blank - subset.conc_pred
    assert abs(values["Alternative blank"] - delta.mean()) < 0.001
    assert abs(values["Between-refill SD"] - subset.conc_pred.std()) < 0.001
    assert round(values["Simulated offset"],1) == (4.5 if juice == "Blackcurrant" else 2.7)
    prediction = values["Local slope (points per A)"] * .043
    assert abs(prediction - values["Linear prediction for +0.043 A"]) < 1e-8
    assert abs(prediction - delta.mean()) < .05
    print(juice, values)
water = [r["off"] for r in fig["blank"] if r["src"] == "device" and r["kind"] == "water"]
assert len(water) == 6 and round(min(water),3) == -.038 and round(max(water),3) == .014
print("PASS: validation totals, reporting limits, RMSE and measured water offset endpoints")

# Samples prepared after the model was fixed (independent_test.py).
test = pd.read_csv(root / "results/independent_test/captures.csv", keep_default_na=True)
assert len(test) == test.capture_id.nunique() == 41
main, unstirred = test[test.mixing != "unstirred"], test[test.mixing == "unstirred"]
assert len(main) == 30 and main.class_ok.sum() == main.conc_pred.count() == 28
assert abs(np.sqrt(((main.conc_pred - main.conc)**2).mean()) - 5.0269) < .0001
for juice, rmse in [("Apple", 6.2), ("Blackcurrant", 5.3), ("Orange", 4.1), ("Pineapple", 2.9)]:
    g = main[main.juice == juice]
    assert round(np.sqrt(((g.conc_pred - g.conc)**2).mean()), 1) == rmse
share = unstirred.conc_pred / unstirred.conc
assert len(unstirred) == 11 and unstirred.state_turbid.all() and share.between(.425, .595).sum() == 10
assert unstirred.juice_ok.all() and not unstirred.class_ok.any()
assert test.juice_ok.sum() == 39 and test.class_ok.sum() == 28
summary = json.loads((root/'results/independent_test/summary.json').read_text())
assert round(summary['rmse_as_recorded'], 1) == 7.4
for group, n, before, after in [('overall',10,21.5,2.7), ('Orange',4,19.5,3.5), ('Pineapple',6,22.8,2.2)]:
    stats = summary['mixing'][group]
    assert stats['n'] == stats['improved'] == n
    assert round(stats['mae_before'],1) == before and round(stats['mae_after'],1) == after
for row, expected in zip(summary['orange_50'], [(81.3,81.3,25.2),(25.8,81.1,25.8)]):
    assert tuple(round(row[k],1) for k in ('estimate','clear','turbid')) == expected
print("PASS: 30 preparations, 11 settled readings, paired errors and orange calibrations")

# Earlier phone session, kept separate from model validation.
phone = root / "data/phone"
results = pd.read_csv(phone / "juicespec_results_2026-12-10-13-05-26.csv")
raw = pd.read_csv(phone / "juicespec_frames_2026-12-10-13-05-45.csv")
results = results[results.phone_time.str.startswith("2026-12-10")]
raw = raw[raw.phone_time.str.startswith("2026-12-10")]
keys = ["phone_time", "seq", "kind"]
assert len(results) == 25 and len(raw) == 500
assert not results.duplicated(keys).any()
assert len(raw.merge(results[keys], on=keys, validate="many_to_one")) == 500
assert all(sorted(g.frame) == list(range(1, 21)) for _,g in raw.groupby(keys))
assert raw.filter(regex="^raw_").shape == (500, 12)
assert raw.filter(regex="^raw_").notna().all().all()
# Times and sample identities follow data/phone/notes.txt (sequence numbers restart).
orange = results[results.phone_time.str.startswith(("2026-12-10T12:35:", "2026-12-10T12:36:20"))]
np.testing.assert_allclose(orange.conc, [28.53, 19.79])
settling = results[(results.phone_time >= "2026-12-10T12:57:38") &
                   (results.phone_time < "2026-12-10T12:59:22")].sort_values("phone_time")
np.testing.assert_allclose(settling.conc, [42.22, 39.87, 38.22, 36.10])
times = pd.to_datetime(settling.phone_time)
assert round((times.iloc[-1] - times.iloc[0]).total_seconds()) == 103
print("PASS: 25 logged events with 20 complete frames each, stirring and settling comparisons")
