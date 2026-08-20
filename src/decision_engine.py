from __future__ import annotations

import re
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from src.analytics import calculate_kpis, channel_performance, deterministic_brief


@dataclass(frozen=True)
class DecisionResult:
    intent: str
    recommendation: str
    evidence: tuple[str, ...]
    assumptions: tuple[str, ...]
    risks: tuple[str, ...]
    next_step: str

    def to_dict(self) -> dict:
        return asdict(self)

    def to_markdown(self, mode: str = "Community mode") -> str:
        evidence = "\n".join(f"- {item}" for item in self.evidence)
        assumptions = "\n".join(f"- {item}" for item in self.assumptions)
        risks = "\n".join(f"- {item}" for item in self.risks)
        return (
            f"**{mode}**\n\n"
            f"**Recommendation**\n\n{self.recommendation}\n\n"
            f"**Evidence**\n\n{evidence}\n\n"
            f"**Assumptions**\n\n{assumptions}\n\n"
            f"**Risks**\n\n{risks}\n\n"
            f"**Next step**\n\n{self.next_step}"
        )


def analyze_question(question: str, frame: pd.DataFrame) -> DecisionResult:
    normalized = " ".join(question.lower().split())
    percent = _extract_percent(normalized)
    channel = _mentioned_channel(normalized, frame)
    if percent and channel and any(word in normalized for word in ("increase", "raise", "add")):
        return _channel_increase(frame, channel, percent)
    amount = _extract_amount(normalized)
    if amount and any(word in normalized for word in ("invest", "allocate", "budget", "spend")):
        return _budget_decision(frame, amount)
    if any(word in normalized for word in ("best", "strongest", "most efficient")):
        return _best_channel(frame)
    if any(word in normalized for word in ("worst", "weakest", "investigate", "underperform")):
        return _investigation(frame)
    return _portfolio_summary(frame)


def _extract_amount(question: str) -> float | None:
    match = re.search(r"\$?\s*([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)\s*([km])?\b", question)
    if not match:
        return None
    value = float(match.group(1).replace(",", ""))
    multiplier = {"k": 1_000, "m": 1_000_000}.get(match.group(2), 1)
    return value * multiplier


def _extract_percent(question: str) -> float | None:
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%", question)
    return float(match.group(1)) / 100 if match else None


def _mentioned_channel(question: str, frame: pd.DataFrame) -> str | None:
    return next((channel for channel in frame.channel.unique() if str(channel).lower() in question), None)


def _channel_weekly_roas(frame: pd.DataFrame, channel: str) -> np.ndarray:
    selected = frame[frame.channel == channel].copy()
    weekly = selected.assign(week=selected.date.dt.to_period("W").dt.start_time).groupby("week").agg(
        spend=("spend", "sum"), revenue=("revenue", "sum")
    )
    values = (weekly.revenue / weekly.spend.replace(0, np.nan)).dropna().to_numpy(dtype=float)
    return values


def _scenario_range(frame: pd.DataFrame, channel: str, amount: float) -> tuple[float, float, float]:
    values = _channel_weekly_roas(frame, channel)
    observed_spend = float(frame.loc[frame.channel == channel, "spend"].sum())
    saturation = 1 / (1 + 1.5 * amount / max(observed_spend, 1.0))
    if len(values) < 4:
        baseline = float(
            frame.loc[frame.channel == channel, "revenue"].sum()
            / max(frame.loc[frame.channel == channel, "spend"].sum(), 1.0)
        )
        values = np.array([baseline] * 4)
    rng = np.random.default_rng(42)
    draws = rng.choice(values, size=(1_000, len(values)), replace=True).mean(axis=1)
    outcomes = draws * saturation * amount
    low, base, high = np.quantile(outcomes, [0.1, 0.5, 0.9])
    return float(low), float(base), float(high)


def _budget_decision(frame: pd.DataFrame, amount: float) -> DecisionResult:
    performance = channel_performance(frame)
    scenarios = []
    for row in performance.itertuples():
        low, base, high = _scenario_range(frame, str(row.channel), amount)
        scenarios.append((str(row.channel), low, base, high, float(row.roas), float(row.spend)))
    scenarios.sort(key=lambda row: row[1], reverse=True)
    best, second = scenarios[0], scenarios[1] if len(scenarios) > 1 else scenarios[0]
    pilot = amount * 0.3
    second_pilot = amount * 0.2 if len(scenarios) > 1 else 0.0
    reserve = amount - pilot - second_pilot
    best_low, best_base, best_high = _scenario_range(frame, best[0], pilot)
    second_low, second_base, second_high = _scenario_range(frame, second[0], second_pilot)
    total_range = (best_low + second_low, best_base + second_base, best_high + second_high)
    return DecisionResult(
        intent="budget_allocation",
        recommendation=(
            f"Use a controlled pilot: allocate ${pilot:,.0f} to {best[0]} and "
            f"${second_pilot:,.0f} to {second[0]}, while holding ${reserve:,.0f} in reserve. "
            "Release the reserve only if marginal performance remains acceptable."
        ),
        evidence=(
            f"{best[0]} leads the risk-adjusted scenario ranking and has {best[4]:.2f}x observed ROAS.",
            f"{second[0]} is the next diversification candidate with {second[4]:.2f}x observed ROAS.",
            f"The combined pilot has a modeled measured-revenue range of ${total_range[0]:,.0f} to "
            f"${total_range[2]:,.0f}, with a base scenario of ${total_range[1]:,.0f}.",
        ),
        assumptions=(
            "Scenario ranges bootstrap historical weekly efficiency and apply a diminishing-return penalty.",
            "Historical measured ROAS is used as directional evidence, not as a causal forecast.",
        ),
        risks=(
            "Higher spend can reduce efficiency because of saturation, audience overlap, or inventory constraints.",
            "Attribution and tracking quality can overstate or understate measured channel return.",
        ),
        next_step=(
            "Run the pilot with a holdout or geo test, monitor marginal ROAS and conversion quality, "
            "and define the threshold required to release the remaining budget."
        ),
    )


def _best_channel(frame: pd.DataFrame) -> DecisionResult:
    performance = channel_performance(frame)
    best = performance.iloc[0]
    return DecisionResult(
        intent="best_channel",
        recommendation=f"Prioritize {best.channel} for deeper validation before increasing investment.",
        evidence=(
            f"It has the highest observed ROAS at {best.roas:.2f}x.",
            f"It generated ${best.revenue:,.0f} from ${best.spend:,.0f} in measured spend.",
        ),
        assumptions=("The comparison uses the selected reporting period and current filters.",),
        risks=("Highest average ROAS does not guarantee the highest marginal return at additional spend.",),
        next_step="Review campaign-level drivers and validate incremental lift with a controlled test.",
    )


def _investigation(frame: pd.DataFrame) -> DecisionResult:
    performance = channel_performance(frame)
    weakest = performance.iloc[-1]
    return DecisionResult(
        intent="channel_investigation",
        recommendation=f"Investigate {weakest.channel} before reducing or reallocating its budget.",
        evidence=(
            f"It has the lowest observed ROAS at {weakest.roas:.2f}x.",
            f"Its observed CPA is ${weakest.cpa:,.2f}.",
        ),
        assumptions=("Channel totals are comparable and use consistent conversion definitions.",),
        risks=("Tracking gaps, lagged conversions, and upper-funnel effects may make the channel look weaker.",),
        next_step="Audit tracking, campaign mix, audience quality, creative fatigue, and conversion lag.",
    )


def _channel_increase(frame: pd.DataFrame, channel: str, percent: float) -> DecisionResult:
    spend = float(frame.loc[frame.channel == channel, "spend"].sum())
    amount = spend * percent
    low, base, high = _scenario_range(frame, channel, amount)
    return DecisionResult(
        intent="channel_increase",
        recommendation=f"Treat a {percent:.0%} increase in {channel} as a controlled ${amount:,.0f} scenario.",
        evidence=(
            f"Modeled measured revenue ranges from ${low:,.0f} to ${high:,.0f}, with a ${base:,.0f} base scenario.",
        ),
        assumptions=("The scenario bootstraps historical weekly efficiency and applies diminishing returns.",),
        risks=("The estimate does not account for unobserved competitive, pricing, or inventory changes.",),
        next_step="Test a smaller first tranche and compare marginal performance with a holdout.",
    )


def _portfolio_summary(frame: pd.DataFrame) -> DecisionResult:
    kpis = calculate_kpis(frame)
    return DecisionResult(
        intent="portfolio_summary",
        recommendation=deterministic_brief(frame),
        evidence=(
            f"Selected-period spend is ${kpis['spend']:,.0f} and measured revenue is ${kpis['revenue']:,.0f}.",
            f"Portfolio ROAS is {kpis['roas']:.2f}x and CPA is ${kpis['cpa']:,.2f}.",
        ),
        assumptions=("The answer uses only the uploaded data and active filters.",),
        risks=("Observational performance does not independently prove incremental impact.",),
        next_step=(
            "Try a specific question such as 'Where should I invest an additional $10K?', "
            "'Which channel should I investigate?', or 'What if Paid Search spend increases 20%?'"
        ),
    )
