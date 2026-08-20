import pytest

from src.data import generate_demo_journeys
from src.modeling.attribution import (
    absorption_probability,
    markov_attribution,
    transition_probabilities,
)


def test_transition_rows_sum_to_one():
    transitions = transition_probabilities(generate_demo_journeys(journeys=200))
    assert all(sum(targets.values()) == pytest.approx(1) for targets in transitions.values())


def test_markov_credit_reconciles_and_probability_is_valid():
    journeys = generate_demo_journeys(journeys=200)
    probability = absorption_probability(transition_probabilities(journeys))
    result = markov_attribution(journeys)
    assert 0 <= probability <= 1
    assert result.credit_share.sum() == pytest.approx(1)
