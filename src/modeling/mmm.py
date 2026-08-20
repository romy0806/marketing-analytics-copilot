from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def geometric_adstock(values: np.ndarray, decay: float) -> np.ndarray:
    if not 0 <= decay < 1:
        raise ValueError("decay must be in [0, 1)")
    output = np.zeros_like(values, dtype=float)
    for index, value in enumerate(values):
        output[index] = value + (decay * output[index - 1] if index else 0.0)
    return output


def hill_saturation(values: np.ndarray, half_saturation: float, slope: float = 1.0) -> np.ndarray:
    if half_saturation <= 0 or slope <= 0:
        raise ValueError("Hill parameters must be positive")
    powered = np.power(np.maximum(values, 0), slope)
    return powered / (powered + half_saturation**slope + 1e-12)


@dataclass(frozen=True)
class MMMConfig:
    holdout_days: int = 28
    ridge: float = 1.0
    bootstrap_samples: int = 200
    random_seed: int = 42


class RegularizedMMM:
    """Transparent MMM with tuned carryover, saturation, controls, and uncertainty.

    Designed as a deterministic production baseline. A PyMC implementation can replace the
    coefficient estimator behind this interface when Bayesian sampling infrastructure is enabled.
    """

    def __init__(self, config: MMMConfig | None = None):
        self.config = config or MMMConfig()

    def fit(self, frame: pd.DataFrame) -> dict:
        daily, outcome, channels = self._prepare(frame)
        if len(daily) <= self.config.holdout_days + 56:
            raise ValueError("MMM requires at least 85 daily observations for train and holdout.")
        split = len(daily) - self.config.holdout_days
        decays = self._select_decays(daily.iloc[:split], outcome[:split])
        media = self._transform_media(daily, decays)
        features = self._design_matrix(media)
        coefficients = self._ridge_fit(features[:split], outcome[:split])
        predictions = features[split:] @ coefficients
        metrics = self._metrics(outcome[split:], predictions, outcome[:split].mean())
        intervals = self._bootstrap_intervals(features[:split], outcome[:split], media, channels)
        contributions = self._contributions(media, coefficients, daily, outcome, channels, intervals)
        return {"contributions": contributions, "holdout": metrics, "decays": decays,
                "holdout_days": self.config.holdout_days, "observations": len(daily),
                "method": "regularized_adstock_hill_mmm", "model_version": "1.0.0"}

    def _prepare(self, frame):
        required = {"date", "channel", "spend", "revenue"}
        if missing := required.difference(frame.columns):
            raise ValueError(f"Missing MMM columns: {', '.join(sorted(missing))}")
        daily = frame.pivot_table(index="date", columns="channel", values="spend", aggfunc="sum", fill_value=0).sort_index()
        outcome = frame.groupby("date").revenue.sum().reindex(daily.index).to_numpy(dtype=float)
        return daily, outcome, list(daily.columns)

    def _select_decays(self, daily, outcome):
        candidates = np.arange(0.1, 0.81, 0.1); selected = {}
        for channel in daily.columns:
            values = daily[channel].to_numpy(dtype=float)
            scores = []
            for decay in candidates:
                transformed = geometric_adstock(values, float(decay))
                scores.append(abs(np.corrcoef(transformed, outcome)[0, 1]) if np.std(transformed) else 0)
            selected[channel] = float(candidates[int(np.nanargmax(np.nan_to_num(scores)))])
        return selected

    def _transform_media(self, daily, decays):
        columns = []
        for channel in daily.columns:
            stocked = geometric_adstock(daily[channel].to_numpy(dtype=float), decays[channel])
            positive = stocked[stocked > 0]; half = float(np.median(positive)) if len(positive) else 1.0
            columns.append(hill_saturation(stocked, half))
        return np.column_stack(columns)

    def _design_matrix(self, media):
        time = np.arange(len(media), dtype=float)
        controls = np.column_stack([time / max(len(time) - 1, 1),
            np.sin(2 * np.pi * time / 7), np.cos(2 * np.pi * time / 7),
            np.sin(2 * np.pi * time / 365.25), np.cos(2 * np.pi * time / 365.25)])
        return np.column_stack([np.ones(len(media)), media, controls])

    def _ridge_fit(self, x, y):
        penalty = np.eye(x.shape[1]) * self.config.ridge; penalty[0, 0] = 0
        return np.linalg.solve(x.T @ x + penalty, x.T @ y)

    @staticmethod
    def _metrics(actual, predicted, baseline_mean):
        ss_total = np.sum((actual - baseline_mean) ** 2)
        return {"r2": float(1 - np.sum((actual - predicted) ** 2) / ss_total) if ss_total else 0.0,
                "mape": float(np.mean(np.abs(actual - predicted) / np.maximum(np.abs(actual), 1))),
                "rmse": float(np.sqrt(np.mean((actual - predicted) ** 2)))}

    def _bootstrap_intervals(self, x, y, media, channels):
        rng = np.random.default_rng(self.config.random_seed); samples = []
        for _ in range(self.config.bootstrap_samples):
            indices = rng.integers(0, len(y), len(y)); coefs = self._ridge_fit(x[indices], y[indices])
            raw = np.maximum(media * coefs[1:1 + len(channels)], 0).sum(axis=0)
            samples.append(raw / raw.sum() if raw.sum() else np.repeat(1 / len(channels), len(channels)))
        values = np.asarray(samples)
        return {channel: (float(np.quantile(values[:, i], .025)), float(np.quantile(values[:, i], .975))) for i, channel in enumerate(channels)}

    @staticmethod
    def _contributions(media, coefficients, daily, outcome, channels, intervals):
        raw = np.maximum(media * coefficients[1:1 + len(channels)], 0).sum(axis=0)
        shares = raw / raw.sum() if raw.sum() else np.repeat(1 / len(channels), len(channels))
        result = pd.DataFrame({"channel": channels, "contribution_share": shares,
            "lower_share": [intervals[c][0] for c in channels], "upper_share": [intervals[c][1] for c in channels],
            "estimated_revenue": shares * outcome.sum(), "spend": daily.sum().to_numpy()})
        result["estimated_roas"] = result.estimated_revenue / result.spend.replace(0, np.nan)
        return result.sort_values("contribution_share", ascending=False).reset_index(drop=True)
