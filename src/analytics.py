from __future__ import annotations

import math
from statistics import NormalDist

import pandas as pd


def safe_divide(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def calculate_kpis(frame: pd.DataFrame) -> dict[str, float]:
    totals = frame[["impressions", "clicks", "spend", "conversions", "revenue"]].sum()
    return {
        "spend": float(totals.spend),
        "revenue": float(totals.revenue),
        "roas": safe_divide(totals.revenue, totals.spend),
        "ctr": safe_divide(totals.clicks, totals.impressions),
        "cvr": safe_divide(totals.conversions, totals.clicks),
        "cpa": safe_divide(totals.spend, totals.conversions),
    }


def channel_performance(frame: pd.DataFrame) -> pd.DataFrame:
    grouped = frame.groupby("channel", as_index=False).agg(
        impressions=("impressions", "sum"),
        clicks=("clicks", "sum"),
        spend=("spend", "sum"),
        conversions=("conversions", "sum"),
        revenue=("revenue", "sum"),
    )
    grouped["roas"] = grouped.apply(lambda r: safe_divide(r.revenue, r.spend), axis=1)
    grouped["cpa"] = grouped.apply(lambda r: safe_divide(r.spend, r.conversions), axis=1)
    return grouped.sort_values("roas", ascending=False)


def weekly_performance(frame: pd.DataFrame) -> pd.DataFrame:
    weekly = (
        frame.assign(week=frame.date.dt.to_period("W").dt.start_time)
        .groupby("week", as_index=False)
        .agg(spend=("spend", "sum"), revenue=("revenue", "sum"), conversions=("conversions", "sum"))
    )
    weekly["roas"] = weekly.apply(lambda r: safe_divide(r.revenue, r.spend), axis=1)
    return weekly


def evaluate_experiment(row: pd.Series) -> dict[str, float | bool]:
    p_control = safe_divide(row.control_conversions, row.control_users)
    p_variant = safe_divide(row.variant_conversions, row.variant_users)
    pooled = safe_divide(
        row.control_conversions + row.variant_conversions, row.control_users + row.variant_users
    )
    se = math.sqrt(pooled * (1 - pooled) * (1 / row.control_users + 1 / row.variant_users))
    z_score = safe_divide(p_variant - p_control, se)
    p_value = 2 * (1 - NormalDist().cdf(abs(z_score)))
    return {
        "control_rate": p_control,
        "variant_rate": p_variant,
        "relative_lift": safe_divide(p_variant - p_control, p_control),
        "p_value": p_value,
        "significant": p_value < 0.05,
    }


def deterministic_brief(frame: pd.DataFrame) -> str:
    kpis = calculate_kpis(frame)
    channels = channel_performance(frame)
    best, weakest = channels.iloc[0], channels.iloc[-1]
    return (
        f"Performance generated ${kpis['revenue']:,.0f} revenue from ${kpis['spend']:,.0f} spend "
        f"({kpis['roas']:.2f}x ROAS). {best.channel} leads efficiency at {best.roas:.2f}x ROAS; "
        f"{weakest.channel} is lowest at {weakest.roas:.2f}x. Protect measurement quality, "
        f"shift a controlled share of budget toward the strongest channel, and validate the change "
        f"with an incrementality test before scaling."
    )
