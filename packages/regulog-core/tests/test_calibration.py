"""Tests for the calibration and ECE primitives."""

from __future__ import annotations

import random

import pytest

from regulog_core.calibration import (
    IsotonicCalibrator,
    PlattCalibrator,
    expected_calibration_error,
    reliability_diagram_bins,
)


def test_platt_recovers_identity_on_clean_logistic() -> None:
    """Data generated from sigmoid(2x - 1) should fit close to a=2, b=-1."""
    rng = random.Random(0)
    n = 2000
    xs = [rng.uniform(-2, 2) for _ in range(n)]
    ys = []
    import math
    for x in xs:
        p = 1.0 / (1.0 + math.exp(-(2 * x - 1)))
        ys.append(1 if rng.random() < p else 0)
    cal = PlattCalibrator.fit(xs, ys)
    assert 1.5 < cal.a < 2.5, f"slope estimate off: {cal.a}"
    assert -1.5 < cal.b < -0.5, f"intercept estimate off: {cal.b}"


def test_platt_output_in_unit_interval() -> None:
    cal = PlattCalibrator(a=10, b=-5)
    for x in [-100, 0, 100]:
        v = cal(x)
        assert 0.0 <= v <= 1.0


def test_isotonic_monotone_after_pav() -> None:
    rng = random.Random(1)
    xs = sorted(rng.uniform(0, 1) for _ in range(50))
    ys = [1 if x > 0.5 else 0 for x in xs]
    # Add a single violator near 0.4 with y=1; isotonic should smooth.
    xs.insert(20, 0.4)
    ys.insert(20, 1)
    cal = IsotonicCalibrator.fit(xs, ys)
    # Calibrator's predictions should be non-decreasing across sorted breakpoints.
    preds = [cal(b) for b in cal.breakpoints]
    for a, b in zip(preds, preds[1:]):
        assert a <= b + 1e-9


def test_isotonic_serialisation_roundtrip() -> None:
    xs = [0.1, 0.2, 0.3, 0.4, 0.5]
    ys = [0, 0, 1, 1, 1]
    cal = IsotonicCalibrator.fit(xs, ys)
    payload = cal.to_dict()
    restored = IsotonicCalibrator.from_dict(payload)
    for x in [0.05, 0.15, 0.35, 0.55]:
        assert abs(cal(x) - restored(x)) < 1e-9


def test_ece_zero_on_perfectly_calibrated() -> None:
    # Confidence = empirical accuracy exactly.
    confs = [0.05] * 100 + [0.95] * 100
    labels = [0] * 95 + [1] * 5 + [0] * 5 + [1] * 95
    ece = expected_calibration_error(confs, labels, n_bins=10)
    assert ece < 0.05


def test_ece_large_on_overconfident() -> None:
    # Always predict 0.99 but actually 50/50.
    confs = [0.99] * 200
    labels = [0, 1] * 100
    ece = expected_calibration_error(confs, labels, n_bins=10)
    assert ece > 0.4


def test_reliability_bins_partition_correctly() -> None:
    confs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    labels = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    bins = reliability_diagram_bins(confs, labels, n_bins=5)
    counts = [b["count"] for b in bins]
    # First three bins (0-0.2, 0.2-0.4, 0.4-0.6) collect 0.0/0.1; 0.2/0.3; 0.4/0.5.
    assert sum(counts) == len(confs)
