import pytest

from src.data import generate_demo_data, generate_demo_journeys
from src.measurement import compare_mta_models, fit_marketing_mix_model


def test_mta_models_reconcile_credit():
    journeys = generate_demo_journeys(journeys=300)
    result = compare_mta_models(journeys)
    assert result.model.nunique() == 7
    totals = result.groupby("model").credit_share.sum()
    assert all(value == pytest.approx(1.0) for value in totals)


def test_mmm_returns_holdout_and_all_channels():
    campaigns, _ = generate_demo_data(days=120)
    result = fit_marketing_mix_model(campaigns)
    assert len(result["contributions"]) == campaigns.channel.nunique()
    assert result["contributions"].contribution_share.sum() == pytest.approx(1.0)
    assert result["holdout_days"] == 28
