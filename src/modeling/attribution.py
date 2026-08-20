from __future__ import annotations

from collections import Counter, defaultdict
from itertools import pairwise

import numpy as np
import pandas as pd

CONVERSION, NULL, START = "__conversion__", "__null__", "__start__"


def transition_probabilities(journeys: pd.DataFrame, removed: str | None = None) -> dict[str, dict[str, float]]:
    counts: dict[str, Counter] = defaultdict(Counter)
    for row in journeys.itertuples():
        path = [c for c in row.path if c != removed]
        states = [START, *path, CONVERSION if row.converted else NULL]
        for source, target in pairwise(states):
            counts[source][target] += 1
    return {source: {target: count / sum(targets.values()) for target, count in targets.items()} for source, targets in counts.items()}


def absorption_probability(transitions: dict[str, dict[str, float]]) -> float:
    transient = sorted(set(transitions) - {CONVERSION, NULL})
    if START not in transient: return 0.0
    index = {state: i for i, state in enumerate(transient)}
    q = np.zeros((len(transient), len(transient))); r = np.zeros(len(transient))
    for source in transient:
        for target, probability in transitions.get(source, {}).items():
            if target in index: q[index[source], index[target]] += probability
            elif target == CONVERSION: r[index[source]] += probability
    try: absorption = np.linalg.solve(np.eye(len(q)) - q, r)
    except np.linalg.LinAlgError: absorption = np.linalg.pinv(np.eye(len(q)) - q) @ r
    return float(np.clip(absorption[index[START]], 0, 1))


def markov_attribution(journeys: pd.DataFrame) -> pd.DataFrame:
    channels = sorted({c for path in journeys.path for c in path})
    baseline = absorption_probability(transition_probabilities(journeys))
    effects = {channel: max(0.0, baseline - absorption_probability(transition_probabilities(journeys, channel))) for channel in channels}
    return _scaled_credits(effects, float(journeys.loc[journeys.converted, "revenue"].sum()))


def rule_based_attribution(journeys: pd.DataFrame, model: str) -> pd.DataFrame:
    credits: dict[str, float] = defaultdict(float)
    for row in journeys[journeys.converted & (journeys.revenue > 0)].itertuples():
        path = row.path
        if model == "first_touch": weights = np.r_[1.0, np.zeros(len(path) - 1)]
        elif model == "last_touch": weights = np.r_[np.zeros(len(path) - 1), 1.0]
        elif model == "linear": weights = np.repeat(1 / len(path), len(path))
        elif model == "position_based":
            weights = np.array([1.0]) if len(path) == 1 else (np.array([.5, .5]) if len(path) == 2 else np.r_[.4, np.repeat(.2 / (len(path) - 2), len(path) - 2), .4])
        elif model == "time_decay":
            raw = np.array([.5 ** ((len(path) - i - 1) / 2) for i in range(len(path))]); weights = raw / raw.sum()
        else: raise ValueError(f"Unsupported model: {model}")
        for channel, weight in zip(path, weights): credits[channel] += row.revenue * float(weight)
    return _credit_frame(credits)


def _credit_frame(credits):
    result = pd.DataFrame({"channel": list(credits), "attributed_revenue": list(credits.values())})
    total = result.attributed_revenue.sum(); result["credit_share"] = result.attributed_revenue / total if total else 0
    return result.sort_values("attributed_revenue", ascending=False).reset_index(drop=True)


def _scaled_credits(values, total):
    denominator = sum(values.values())
    if not denominator: return _credit_frame({key: total / len(values) for key in values})
    return _credit_frame({key: value / denominator * total for key, value in values.items()})
