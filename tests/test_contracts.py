import pytest
from pydantic import ValidationError

from src.contracts import BudgetConstraint, CampaignRecord


def valid_record(**overrides):
    values = {"date": "2026-01-01", "channel": "Email", "campaign": "Retention",
              "impressions": 100, "clicks": 10, "spend": 20, "conversions": 2, "revenue": 100}
    values.update(overrides); return values


def test_campaign_contract_accepts_valid_funnel():
    assert CampaignRecord(**valid_record()).clicks == 10


def test_campaign_contract_rejects_impossible_funnel():
    with pytest.raises(ValidationError, match="clicks cannot exceed impressions"):
        CampaignRecord(**valid_record(clicks=101))


def test_budget_bounds_must_be_ordered():
    with pytest.raises(ValidationError): BudgetConstraint(channel="Email", minimum=200, maximum=100)
