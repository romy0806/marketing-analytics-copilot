import pandas as pd

from src.analytics import calculate_kpis, evaluate_experiment, safe_divide
from src.data import generate_demo_data


def test_safe_divide_handles_zero():
    assert safe_divide(10, 0) == 0.0


def test_kpis_reconcile_to_source_totals():
    campaigns, _ = generate_demo_data(days=5)
    result = calculate_kpis(campaigns)
    assert result["spend"] == campaigns.spend.sum()
    assert result["revenue"] == campaigns.revenue.sum()
    assert result["roas"] == campaigns.revenue.sum() / campaigns.spend.sum()


def test_experiment_detects_large_lift():
    row = pd.Series(
        {
            "control_users": 10_000,
            "control_conversions": 500,
            "variant_users": 10_000,
            "variant_conversions": 700,
        }
    )
    result = evaluate_experiment(row)
    assert result["significant"] is True
    assert result["relative_lift"] > 0
