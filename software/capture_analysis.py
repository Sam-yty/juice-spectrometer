"""Grouped validation for the report. Run python software/capture_analysis.py.
Fits and scores one mean spectrum per acquisition. No firmware changes.
"""
from pathlib import Path
import numpy as np
import pandas as pd

import onboard_model as M
import validation as V

OUT = Path(__file__).resolve().parents[1] / "results" / "capture_analysis"


def fit_folds(caps, pool_states=False):
    def key(s):
        return (s["cls"][0], s["conc"]) if pool_states else s["cup"]
    folds = []
    for group in dict.fromkeys(map(key, caps)):
        train = [s for s in caps if key(s) != group]
        test = [s for s in caps if key(s) == group]
        assert {s["spec"] for s in train}.isdisjoint(s["spec"] for s in test)
        model = M.fit(train, V.reject_threshold(train))
        folds.extend((s, model) for s in test)
    assert len({s["spec"] for s, _ in folds}) == len(folds) == len(caps)
    return folds


def score(folds, perturb=lambda a: a, compare=False):
    rows = []
    for s, model in folds:
        a = perturb(s["A"])
        row = V.evaluate(a, s, model)
        if compare:
            p = M.classify(a, model)
            # Keep the same dilution, rejection and weak-signal decisions.
            best = model["classes"][p["best"]] if p["type_status"] == 0 else row["outcome"]
            row.update(nearest=best, angle_ok=best == row["cls"],
                       reject_deg=model["ANGLE_REJECT_DEG"], ratio=p["ratio"],
                       usable_bands=p["n_shape"], A475=a[model["ratio_num_ch"]])
        rows.append(row)
    return pd.DataFrame(rows)


def metrics(df):
    ok = df.class_ok
    err = df.conc_pred - df.conc
    assert err[ok].notna().all()
    return dict(n=len(df), correct=int(ok.sum()), accuracy=ok.mean(),
                rmse=np.sqrt((err[ok]**2).mean()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    caps = V.load_captures()
    assert len(caps) == 60 and len(set(s['cup'] for s in caps)) == 58
    assert len(set((s['cls'][0], s['conc']) for s in caps)) == 40
    for s in caps:
        np.testing.assert_allclose(s["A"], np.mean(s["F"], axis=0), equal_nan=True)
    folds = fit_folds(caps)
    clean = score(folds, compare=True)
    clean.to_csv(OUT / "captures.csv", index=False)
    pd.crosstab(clean.cls, clean.outcome).to_csv(OUT / "confusion_counts.csv")
    print("Measured:", metrics(clean), "nearest:", clean.angle_ok.sum())
    print(clean[clean.angle_ok != clean.class_ok][["spec","cls","conc","nearest","outcome"]])
    print(pd.crosstab(clean.status, clean.class_ok))
    print("Numerical only:", metrics(clean[clean.status == "OK"]))
    for name, group in clean.groupby("cls"):
        print(name, metrics(group))
    print("Threshold range:", clean.reject_deg.min(), clean.reject_deg.max())
    other = score(fit_folds(caps, pool_states=True))
    other.to_csv(OUT / "pooled_states.csv", index=False)
    print("States held out together:", metrics(other))
    offsets = []
    for delta in sorted(set(V.OFFSETS + [-0.038])):
        d = score(folds, lambda a: a + delta)
        by_class = {f"ok {name}": group.class_ok.mean() for name, group in d.groupby("cls")}
        offsets.append(dict(offset=delta, **metrics(d), **by_class))
        if delta in (-0.038, 0.014):
            print("Blank shift", delta, metrics(d), d.groupby('cls').class_ok.sum().to_dict())
    pd.DataFrame(offsets).to_csv(OUT / "offsets.csv", index=False)
    # Sensitivity to residual errors on one reported spectrum, after averaging.
    # The same 60 observations are reused in each trial; no fitting on noisy inputs.
    rng = np.random.default_rng(20261212)
    noisy = pd.concat([score(folds, lambda a: a + rng.normal(0, 0.01, a.shape)).assign(trial=t)
                       for t in range(100)], ignore_index=True)
    assert len(noisy) == 6000 and noisy.groupby("trial").spec.nunique().eq(60).all()
    pd.crosstab(noisy.cls, noisy.outcome, normalize="index").to_csv(OUT / "confusion_noise_fractions.csv")
    trial_stats = pd.DataFrame([metrics(g) for _, g in noisy.groupby("trial")])
    trial_stats.to_csv(OUT / "noise_trials.csv", index=False)
    print("Noise trial means:", trial_stats.mean().to_dict())
    print("Noise pooled:", metrics(noisy))
    print(pd.crosstab(noisy.cls, noisy.outcome).to_string())
    print("Noise status:", pd.crosstab(noisy.status, noisy.class_ok))
    print("Per-class errors:", noisy[~noisy.class_ok].groupby(["cls","outcome"]).size())
    # Secondary check: add equal noise SD to each original spectrum before averaging.
    rng = np.random.default_rng(20261212)
    scores = []
    for _ in range(100):
        trial = []
        for s, model in folds:
            X = np.asarray(s["F"])
            a = (X + rng.normal(0, 0.01, X.shape)).mean(axis=0)
            trial.append(V.evaluate(a, s, model))
        scores.append(metrics(pd.DataFrame(trial)))
    pd.DataFrame(scores).to_csv(OUT / "noise_before_average.csv", index=False)
    print("Noise before averaging, trial means:", pd.DataFrame(scores).mean().to_dict())


if __name__ == "__main__":
    main()
