import numpy as np
import pytest

from src.data import generate_demo_data
from src.modeling.mmm import MMMConfig, RegularizedMMM, geometric_adstock, hill_saturation


def test_adstock_and_saturation_are_bounded():
    stocked = geometric_adstock(np.array([1.0, 0, 0]), .5)
    assert stocked.tolist() == [1.0, .5, .25]
    saturated = hill_saturation(stocked, .5)
    assert ((saturated >= 0) & (saturated <= 1)).all()


def test_mmm_has_uncertainty_and_holdout_metrics():
    campaigns, _ = generate_demo_data(days=120)
    result = RegularizedMMM(MMMConfig(bootstrap_samples=20)).fit(campaigns)
    assert result["contributions"].contribution_share.sum() == pytest.approx(1)
    assert {"lower_share", "upper_share"}.issubset(result["contributions"].columns)
    assert {"r2", "mape", "rmse"} == set(result["holdout"])
