from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

CHANNELS = ["Paid Search", "Paid Social", "Email", "Display", "Affiliate"]
DEFAULT_MAX_UPLOAD_MB = 25
DEFAULT_MAX_UPLOAD_ROWS = 250_000
DEFAULT_MAX_UPLOAD_FILES = 5
REQUIRED_CAMPAIGN_COLUMNS = {
    "date", "channel", "campaign", "impressions", "clicks", "spend", "conversions", "revenue"
}
REQUIRED_JOURNEY_COLUMNS = {"journey_id", "path", "converted", "revenue"}
REQUIRED_EXPERIMENT_COLUMNS = {
    "experiment",
    "control_users",
    "control_conversions",
    "variant_users",
    "variant_conversions",
}

CAMPAIGN_TEMPLATE = """date,channel,campaign,impressions,clicks,spend,conversions,revenue
2026-07-01,Paid Search,Brand Search,150000,4200,8500.50,310,38750.00
2026-07-01,Paid Social,Prospecting,240000,3100,7200.00,145,18125.00
"""
JOURNEY_TEMPLATE = """journey_id,path,converted,revenue
J001,Paid Social > Paid Search > Email,true,125.00
J002,Display > Paid Search,false,0.00
"""
EXPERIMENT_TEMPLATE = """experiment,control_users,control_conversions,variant_users,variant_conversions
Landing page value proposition,12400,521,12380,598
Paid social creative,9800,287,9910,326
"""


def campaign_sample_csv() -> str:
    """Return a realistic 180-day aggregate campaign sample."""
    campaigns, _ = generate_demo_data()
    export = campaigns.copy()
    export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    return export.to_csv(index=False)


def journey_sample_csv(journeys: int = 750) -> str:
    """Return a realistic ordered customer-journey sample."""
    export = generate_demo_journeys(journeys=journeys).copy()
    export["path"] = export["path"].apply(" > ".join)
    return export.to_csv(index=False)


def experiment_sample_csv() -> str:
    """Return an aggregated experiment sample."""
    _, experiments = generate_demo_data()
    return experiments.to_csv(index=False)


def generate_demo_data(seed: int = 42, days: int = 180) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create deterministic, portfolio-safe campaign and experiment data."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(end="2026-06-30", periods=days, freq="D")
    rows: list[dict] = []
    channel_cvr = dict(zip(CHANNELS, [0.052, 0.031, 0.071, 0.018, 0.044]))
    channel_cpc = dict(zip(CHANNELS, [2.25, 1.55, 0.42, 1.10, 1.80]))
    for date in dates:
        for idx, channel in enumerate(CHANNELS):
            impressions = int(rng.integers(12_000, 65_000) * (1 + 0.15 * np.sin(date.dayofyear / 14)))
            ctr = max(0.005, 0.018 + idx * 0.002 + rng.normal(0, 0.0025))
            clicks = int(impressions * ctr)
            spend = round(clicks * channel_cpc[channel] * rng.uniform(0.9, 1.1), 2)
            conversions = int(clicks * max(0.005, channel_cvr[channel] + rng.normal(0, 0.005)))
            revenue = round(conversions * rng.uniform(78, 132), 2)
            rows.append({
                "date": date, "channel": channel, "campaign": f"{channel} | Growth {idx + 1}",
                "impressions": impressions, "clicks": clicks, "spend": spend,
                "conversions": conversions, "revenue": revenue,
            })
    experiments = pd.DataFrame([
        {"experiment": "Landing page value proposition", "control_users": 12400,
         "control_conversions": 521, "variant_users": 12380, "variant_conversions": 598},
        {"experiment": "Paid social creative", "control_users": 9800,
         "control_conversions": 287, "variant_users": 9910, "variant_conversions": 326},
    ])
    return pd.DataFrame(rows), experiments


def generate_demo_journeys(seed: int = 42, journeys: int = 2500) -> pd.DataFrame:
    """Generate ordered, user-level paths for demonstrating MTA methods."""
    rng = np.random.default_rng(seed)
    channel_weights = np.array([0.30, 0.26, 0.18, 0.14, 0.12])
    conversion_effect = {"Paid Search": 0.11, "Paid Social": 0.05, "Email": 0.14,
                         "Display": 0.025, "Affiliate": 0.08}
    rows = []
    for journey_id in range(1, journeys + 1):
        length = int(rng.integers(1, 6))
        path = list(rng.choice(CHANNELS, size=length, replace=True, p=channel_weights))
        probability = min(0.75, 0.025 + sum(conversion_effect[c] for c in set(path)))
        converted = bool(rng.random() < probability)
        revenue = float(rng.uniform(80, 150)) if converted else 0.0
        rows.append({"journey_id": journey_id, "path": path, "converted": converted, "revenue": revenue})
    return pd.DataFrame(rows)


def _uploaded_size(file) -> int:
    if hasattr(file, "size"):
        return int(file.size)
    current = file.tell(); file.seek(0, 2); size = file.tell(); file.seek(current)
    return int(size)


def load_campaign_csv(file, max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
                      max_rows: int = DEFAULT_MAX_UPLOAD_ROWS) -> pd.DataFrame:
    size = _uploaded_size(file)
    if size > max_upload_mb * 1024 * 1024:
        raise ValueError(f"File exceeds the {max_upload_mb} MB upload limit.")
    frame = pd.read_csv(file)
    if len(frame) > max_rows:
        raise ValueError(f"File contains {len(frame):,} rows; the limit is {max_rows:,} rows.")
    missing = REQUIRED_CAMPAIGN_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    if frame.empty:
        raise ValueError("The uploaded file has no rows.")
    if (frame[["impressions", "clicks", "spend", "conversions", "revenue"]].fillna(0) < 0).any().any():
        raise ValueError("Metric columns cannot contain negative values.")
    if frame[list(REQUIRED_CAMPAIGN_COLUMNS)].isna().any().any():
        raise ValueError("Required columns cannot contain blank values.")
    if (frame.clicks > frame.impressions).any():
        raise ValueError("Clicks cannot exceed impressions.")
    if (frame.conversions > frame.clicks).any():
        raise ValueError("Conversions cannot exceed clicks.")
    return frame


def load_campaign_files(files, max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
                        max_rows: int = DEFAULT_MAX_UPLOAD_ROWS,
                        max_files: int = DEFAULT_MAX_UPLOAD_FILES) -> pd.DataFrame:
    files = list(files or [])
    if not files:
        raise ValueError("Select at least one CSV file.")
    if len(files) > max_files:
        raise ValueError(f"A maximum of {max_files} files can be uploaded at once.")
    frames = []
    for file in files:
        frame = load_campaign_csv(file, max_upload_mb=max_upload_mb, max_rows=max_rows)
        frame["source_file"] = getattr(file, "name", "uploaded.csv")
        frames.append(frame)
    combined = pd.concat(frames, ignore_index=True)
    if len(combined) > max_rows:
        raise ValueError(f"Combined uploads contain {len(combined):,} rows; the limit is {max_rows:,} rows.")
    grain = ["date", "channel", "campaign"]
    duplicated = combined.duplicated(grain, keep=False)
    if duplicated.any():
        examples = combined.loc[duplicated, grain].drop_duplicates().head(3).astype(str).agg(" | ".join, axis=1)
        raise ValueError("Duplicate date-channel-campaign rows were found across the upload: " + "; ".join(examples))
    return combined


def _read_validated_csv(file, required_columns: set[str], max_upload_mb: int,
                        max_rows: int) -> pd.DataFrame:
    if _uploaded_size(file) > max_upload_mb * 1024 * 1024:
        raise ValueError(f"File exceeds the {max_upload_mb} MB upload limit.")
    frame = pd.read_csv(file)
    if frame.empty:
        raise ValueError("The uploaded file has no rows.")
    if len(frame) > max_rows:
        raise ValueError(f"File contains {len(frame):,} rows; the limit is {max_rows:,} rows.")
    missing = required_columns.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    if frame[list(required_columns)].isna().any().any():
        raise ValueError("Required columns cannot contain blank values.")
    return frame


def load_journey_csv(file, max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
                     max_rows: int = DEFAULT_MAX_UPLOAD_ROWS) -> pd.DataFrame:
    """Validate customer journeys and convert the path string to an ordered list."""
    frame = _read_validated_csv(file, REQUIRED_JOURNEY_COLUMNS, max_upload_mb, max_rows)
    converted = frame["converted"].astype(str).str.strip().str.lower()
    allowed = {"true", "false", "1", "0", "yes", "no"}
    if not converted.isin(allowed).all():
        raise ValueError("Converted must use true/false, yes/no, or 1/0 values.")
    frame["converted"] = converted.isin({"true", "1", "yes"})
    frame["revenue"] = pd.to_numeric(frame["revenue"], errors="coerce")
    if frame["revenue"].isna().any() or (frame["revenue"] < 0).any():
        raise ValueError("Revenue must contain non-negative numbers.")
    frame["path"] = frame["path"].astype(str).apply(
        lambda value: [item.strip() for item in value.split(">") if item.strip()]
    )
    if frame["path"].map(len).eq(0).any():
        raise ValueError("Every journey must contain at least one channel in path.")
    if frame["journey_id"].duplicated().any():
        raise ValueError("Journey IDs must be unique.")
    if ((~frame["converted"]) & (frame["revenue"] > 0)).any():
        raise ValueError("Non-converting journeys must have zero revenue.")
    return frame


def load_experiment_csv(file, max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
                        max_rows: int = DEFAULT_MAX_UPLOAD_ROWS) -> pd.DataFrame:
    """Validate aggregated control-versus-variant experiment results."""
    frame = _read_validated_csv(file, REQUIRED_EXPERIMENT_COLUMNS, max_upload_mb, max_rows)
    metrics = ["control_users", "control_conversions", "variant_users", "variant_conversions"]
    for column in metrics:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if frame[metrics].isna().any().any() or (frame[metrics] < 0).any().any():
        raise ValueError("Experiment metrics must contain non-negative numbers.")
    if (frame["control_users"] <= 0).any() or (frame["variant_users"] <= 0).any():
        raise ValueError("Control and variant users must be greater than zero.")
    if (frame["control_conversions"] > frame["control_users"]).any():
        raise ValueError("Control conversions cannot exceed control users.")
    if (frame["variant_conversions"] > frame["variant_users"]).any():
        raise ValueError("Variant conversions cannot exceed variant users.")
    return frame


def to_sqlite(frame: pd.DataFrame, path: str | Path = ":memory:") -> sqlite3.Connection:
    connection = sqlite3.connect(path, check_same_thread=False)
    export = frame.copy()
    export["date"] = export["date"].astype(str)
    export.to_sql("campaign_performance", connection, if_exists="replace", index=False)
    return connection
