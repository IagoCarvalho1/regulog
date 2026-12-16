"""Probability calibration for principle-assessment confidence scores.

The raw scores produced by :class:`regulog_core.principle_engine.PrincipleAssessor`
are sigmoids of a cosine-similarity difference and live roughly in
``[0.12, 0.88]``. They are not probabilities. CECA fits a Platt-scaling
logistic on a development split so reported confidences correspond to actual
empirical compliance probabilities, and reports Expected Calibration Error
(ECE) and reliability-diagram data.

Implemented without scikit-learn so the calibration is fully serialisable
to ``runs/calibrators/<principle>_<method>.json`` (slope + intercept for
Platt, breakpoint table for isotonic).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple


@dataclass
class PlattCalibrator:
    """Logistic calibration ``p(y=1|s) = sigma(a * s + b)``.

    Parameters are fit by Newton-Raphson on the cross-entropy loss.
    """

    a: float = 1.0
    b: float = 0.0

    @classmethod
    def fit(cls, scores: Sequence[float], labels: Sequence[int], max_iter: int = 100, tol: float = 1e-7) -> "PlattCalibrator":
        if len(scores) != len(labels):
            raise ValueError("scores and labels length mismatch")
        if not scores:
            return cls()
        # Newton-Raphson on logistic regression with a single feature.
        a, b = 0.0, 0.0
        for _ in range(max_iter):
            sum_g_a = 0.0
            sum_g_b = 0.0
            sum_h_aa = 0.0
            sum_h_ab = 0.0
            sum_h_bb = 0.0
            for s, y in zip(scores, labels):
                z = a * s + b
                p = 1.0 / (1.0 + math.exp(-z)) if -50 < z < 50 else (1.0 if z >= 50 else 0.0)
                err = p - y
                sum_g_a += err * s
                sum_g_b += err
                w = p * (1.0 - p)
                sum_h_aa += w * s * s
                sum_h_ab += w * s
                sum_h_bb += w
            # Newton step with small regularization for stability.
            reg = 1e-6
            det = (sum_h_aa + reg) * (sum_h_bb + reg) - sum_h_ab * sum_h_ab
            if abs(det) < 1e-12:
                break
            inv_aa = (sum_h_bb + reg) / det
            inv_ab = -sum_h_ab / det
            inv_bb = (sum_h_aa + reg) / det
            da = inv_aa * sum_g_a + inv_ab * sum_g_b
            db = inv_ab * sum_g_a + inv_bb * sum_g_b
            a -= da
            b -= db
            if abs(da) + abs(db) < tol:
                break
        return cls(a=a, b=b)

    def __call__(self, score: float) -> float:
        z = self.a * score + self.b
        if z >= 50:
            return 1.0
        if z <= -50:
            return 0.0
        return 1.0 / (1.0 + math.exp(-z))

    def predict_proba(self, scores: Sequence[float]) -> List[float]:
        return [self(s) for s in scores]

    def to_dict(self) -> Dict[str, float]:
        return {"type": "platt", "a": self.a, "b": self.b}

    @classmethod
    def from_dict(cls, payload: Dict[str, float]) -> "PlattCalibrator":
        return cls(a=float(payload["a"]), b=float(payload["b"]))


@dataclass
class IsotonicCalibrator:
    """Pool-adjacent-violators isotonic regression (monotone non-decreasing).

    ``breakpoints`` are the sorted input thresholds; ``values`` the calibrated
    probabilities at those thresholds. Inputs are mapped by piecewise-constant
    interpolation between breakpoints (step function).
    """

    breakpoints: List[float] = field(default_factory=list)
    values: List[float] = field(default_factory=list)

    @classmethod
    def fit(cls, scores: Sequence[float], labels: Sequence[int]) -> "IsotonicCalibrator":
        if len(scores) != len(labels):
            raise ValueError("scores and labels length mismatch")
        if not scores:
            return cls()
        order = sorted(range(len(scores)), key=lambda i: scores[i])
        xs = [float(scores[i]) for i in order]
        ys = [float(labels[i]) for i in order]
        weights = [1.0] * len(xs)
        # PAV
        i = 0
        while i < len(ys) - 1:
            if ys[i] > ys[i + 1]:
                total_w = weights[i] + weights[i + 1]
                merged = (ys[i] * weights[i] + ys[i + 1] * weights[i + 1]) / total_w
                ys[i] = merged
                weights[i] = total_w
                # Drop i+1
                del ys[i + 1]
                del xs[i + 1]
                del weights[i + 1]
                # Step back to recheck.
                if i > 0:
                    i -= 1
            else:
                i += 1
        return cls(breakpoints=xs, values=ys)

    def __call__(self, score: float) -> float:
        if not self.breakpoints:
            return 0.5
        if score <= self.breakpoints[0]:
            return self.values[0]
        if score >= self.breakpoints[-1]:
            return self.values[-1]
        # Step function: find largest breakpoint <= score.
        lo, hi = 0, len(self.breakpoints) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.breakpoints[mid] <= score:
                lo = mid
            else:
                hi = mid - 1
        return self.values[lo]

    def predict_proba(self, scores: Sequence[float]) -> List[float]:
        return [self(s) for s in scores]

    def to_dict(self) -> Dict[str, object]:
        return {"type": "isotonic", "breakpoints": self.breakpoints, "values": self.values}

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "IsotonicCalibrator":
        return cls(
            breakpoints=[float(x) for x in payload["breakpoints"]],  # type: ignore[arg-type]
            values=[float(x) for x in payload["values"]],  # type: ignore[arg-type]
        )


def expected_calibration_error(
    confidences: Sequence[float],
    labels: Sequence[int],
    n_bins: int = 15,
) -> float:
    """Top-label ECE for binary classification.

    Confidence here is ``max(p, 1-p)`` (i.e. confidence in the predicted class).
    Returns the weighted average gap between confidence and accuracy across bins.
    """
    if len(confidences) != len(labels):
        raise ValueError("length mismatch")
    if not confidences:
        return 0.0
    n = len(confidences)
    bin_edges = [i / n_bins for i in range(n_bins + 1)]
    total = 0.0
    for k in range(n_bins):
        lo, hi = bin_edges[k], bin_edges[k + 1]
        in_bin: List[Tuple[float, int]] = []
        for c, y in zip(confidences, labels):
            # Use confidence in the predicted class.
            pred = 1 if c >= 0.5 else 0
            conf = c if pred == 1 else 1.0 - c
            correct = 1 if pred == y else 0
            if (k == 0 and lo <= conf <= hi) or (lo < conf <= hi):
                in_bin.append((conf, correct))
        if not in_bin:
            continue
        avg_conf = sum(b[0] for b in in_bin) / len(in_bin)
        accuracy = sum(b[1] for b in in_bin) / len(in_bin)
        total += (len(in_bin) / n) * abs(avg_conf - accuracy)
    return total


def reliability_diagram_bins(
    confidences: Sequence[float],
    labels: Sequence[int],
    n_bins: int = 10,
) -> List[Dict[str, float]]:
    """Return per-bin reliability-diagram data for plotting."""
    bin_edges = [i / n_bins for i in range(n_bins + 1)]
    rows: List[Dict[str, float]] = []
    for k in range(n_bins):
        lo, hi = bin_edges[k], bin_edges[k + 1]
        bucket = [
            (c, y)
            for c, y in zip(confidences, labels)
            if (k == 0 and lo <= c <= hi) or (lo < c <= hi)
        ]
        if not bucket:
            rows.append({"bin_lo": lo, "bin_hi": hi, "count": 0, "avg_conf": 0.0, "accuracy": 0.0})
            continue
        avg_conf = sum(c for c, _ in bucket) / len(bucket)
        accuracy = sum(y for _, y in bucket) / len(bucket)
        rows.append(
            {
                "bin_lo": lo,
                "bin_hi": hi,
                "count": len(bucket),
                "avg_conf": avg_conf,
                "accuracy": accuracy,
            }
        )
    return rows


def save_calibrator(calibrator, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(calibrator.to_dict(), indent=2))


def load_calibrator(path: str | Path):
    payload = json.loads(Path(path).read_text())
    if payload["type"] == "platt":
        return PlattCalibrator.from_dict(payload)
    if payload["type"] == "isotonic":
        return IsotonicCalibrator.from_dict(payload)
    raise ValueError(f"Unknown calibrator type: {payload.get('type')!r}")


__all__ = [
    "PlattCalibrator",
    "IsotonicCalibrator",
    "expected_calibration_error",
    "reliability_diagram_bins",
    "save_calibrator",
    "load_calibrator",
]
