from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

from src.modeling.attribution import markov_attribution as transition_markov_attribution
from src.modeling.mmm import MMMConfig, RegularizedMMM


def _adstock(values: np.ndarray, decay: float) -> np.ndarray:
    output = np.zeros_like(values, dtype=float)
    for index, value in enumerate(values):
        output[index] = value + (decay * output[index - 1] if index else 0)
    return output


def _saturate(values: np.ndarray) -> np.ndarray:
    scale = np.median(values[values > 0]) if np.any(values > 0) else 1.0
    return 1 - np.exp(-values / max(scale, 1e-9))


def fit_marketing_mix_model(frame: pd.DataFrame, holdout_days: int = 28, ridge: float = 1.0) -> dict:
    """Fit an educational ridge MMM with adstock, saturation, trend, and seasonality.

    The implementation is transparent and dependency-light. It is not a substitute for a
    calibrated Bayesian production MMM or incrementality experiments.
    """
    result = RegularizedMMM(MMMConfig(holdout_days=holdout_days, ridge=ridge, bootstrap_samples=100)).fit(frame)
    return {**result, "holdout_r2": result["holdout"]["r2"], "holdout_mape": result["holdout"]["mape"]}


def _converted_paths(journeys: pd.DataFrame) -> pd.DataFrame:
    return journeys[journeys.converted & (journeys.revenue > 0)].copy()


def rule_based_attribution(journeys: pd.DataFrame, model: str) -> pd.DataFrame:
    credits: dict[str, float] = {}
    for row in _converted_paths(journeys).itertuples():
        path, revenue = row.path, row.revenue
        if model == "first_touch": weights = [1.0] + [0.0] * (len(path) - 1)
        elif model == "last_touch": weights = [0.0] * (len(path) - 1) + [1.0]
        elif model == "linear": weights = [1 / len(path)] * len(path)
        elif model == "position_based":
            weights = [1.0] if len(path) == 1 else ([0.5, 0.5] if len(path) == 2 else [0.4] + [0.2 / (len(path) - 2)] * (len(path) - 2) + [0.4])
        elif model == "time_decay":
            raw = np.array([0.5 ** ((len(path) - 1 - i) / 2) for i in range(len(path))]); weights = list(raw / raw.sum())
        else: raise ValueError(f"Unknown rule-based model: {model}")
        for channel, weight in zip(path, weights): credits[channel] = credits.get(channel, 0) + revenue * weight
    return _credit_frame(credits)


def _conversion_rate_without(journeys: pd.DataFrame, removed: set[str]) -> float:
    if not len(journeys): return 0.0
    eligible = journeys[journeys.path.apply(lambda p: any(c not in removed for c in p))]
    return float(eligible.converted.mean()) if len(eligible) else 0.0


def markov_attribution(journeys: pd.DataFrame) -> pd.DataFrame:
    """Absorbing Markov-chain removal effects."""
    return transition_markov_attribution(journeys)


def shapley_attribution(journeys: pd.DataFrame) -> pd.DataFrame:
    """Exact Shapley values over channel coalitions for the small demo channel set."""
    channels = sorted({c for path in journeys.path for c in path})
    n = len(channels); values = {c: 0.0 for c in channels}
    for channel in channels:
        others = [c for c in channels if c != channel]
        for size in range(n):
            for subset_tuple in itertools.combinations(others, size):
                subset = set(subset_tuple)
                without = _conversion_rate_without(journeys, set(channels) - subset)
                with_channel = _conversion_rate_without(journeys, set(channels) - subset - {channel})
                weight = math.factorial(size) * math.factorial(n - size - 1) / math.factorial(n)
                values[channel] += weight * max(0.0, with_channel - without)
    total_revenue = float(_converted_paths(journeys).revenue.sum())
    return _credit_frame(_scale_to_total(values, total_revenue))


def _scale_to_total(values: dict[str, float], total: float) -> dict[str, float]:
    denominator = sum(values.values())
    return {key: (value / denominator * total if denominator else total / len(values)) for key, value in values.items()}


def _credit_frame(credits: dict[str, float]) -> pd.DataFrame:
    result = pd.DataFrame({"channel": credits.keys(), "attributed_revenue": credits.values()})
    total = result.attributed_revenue.sum()
    result["credit_share"] = result.attributed_revenue / total if total else 0.0
    return result.sort_values("attributed_revenue", ascending=False).reset_index(drop=True)


def compare_mta_models(journeys: pd.DataFrame) -> pd.DataFrame:
    models = {name: rule_based_attribution(journeys, name) for name in
              ["first_touch", "last_touch", "linear", "position_based", "time_decay"]}
    models["markov_removal"] = markov_attribution(journeys)
    models["shapley_value"] = shapley_attribution(journeys)
    return pd.concat([table.assign(model=name) for name, table in models.items()], ignore_index=True)
