import pandas as pd
import pytest

from src.optimization import optimize_budget


def contributions():
    return pd.DataFrame({"channel": ["Email", "Search"], "estimated_roas": [4.0, 2.0],
                         "estimated_revenue": [400, 200], "spend": [100, 100]})


def test_optimizer_respects_budget_and_bounds():
    result = optimize_budget(contributions(), 300, {"Email": (100, 250), "Search": (50, 200)})
    assert result.recommended_budget.sum() == pytest.approx(300)
    assert result.set_index("channel").loc["Email", "recommended_budget"] >= 100


def test_optimizer_rejects_infeasible_constraints():
    with pytest.raises(ValueError, match="infeasible"):
        optimize_budget(contributions(), 100, {"Email": (100, 200), "Search": (100, 200)})
