"""Paired question-level inference; no run or resample is an extra question."""

import numpy as np
from scipy.stats import binomtest


def holm(pvalues):
    order = np.argsort(pvalues)
    adjusted = np.empty(len(pvalues))
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(pvalues) - rank) * pvalues[index])
        adjusted[index] = min(1.0, running)
    return adjusted.tolist()


def paired_summary(base, treatment, seed=640, bootstrap=10000):
    base = np.asarray(base, dtype=int)
    treatment = np.asarray(treatment, dtype=int)
    if base.shape != treatment.shape or base.ndim != 1 or not len(base):
        raise ValueError("Require nonempty paired correctness vectors")
    if not np.isin(base, [0, 1]).all() or not np.isin(treatment, [0, 1]).all():
        raise ValueError("Correctness must be binary")
    n = len(base)
    delta = treatment - base
    repairs = int(((base == 0) & (treatment == 1)).sum())
    regressions = int(((base == 1) & (treatment == 0)).sum())
    # Multinomial resampling is exactly the paired bootstrap of {-1, 0, +1}
    # and avoids allocating bootstrap x question-count matrices.
    rng = np.random.default_rng(seed)
    draws = rng.multinomial(n, [regressions / n, (n - repairs - regressions) / n, repairs / n], size=bootstrap)
    effects = (draws[:, 2] - draws[:, 0]) / n
    low, high = np.quantile(effects, [0.025, 0.975])
    loo = (delta.sum() - delta) / (n - 1) if n > 1 else np.array([np.nan])
    discordant = repairs + regressions
    return {"n": n, "baseline_correct": int(base.sum()), "treatment_correct": int(treatment.sum()),
            "baseline_accuracy": float(base.mean()), "treatment_accuracy": float(treatment.mean()),
            "repairs": repairs, "regressions": regressions, "delta_pp": float(delta.mean() * 100),
            "ci95_pp": [float(low * 100), float(high * 100)],
            "mcnemar_p": float(binomtest(repairs, discordant, 0.5).pvalue) if discordant else 1.0,
            "leave_one_out_pp": [float(loo.min() * 100), float(loo.max() * 100)]}
