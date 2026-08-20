from src.data import generate_demo_data
from src.decision_engine import analyze_question


def test_budget_question_returns_scenario_specific_answer():
    campaigns, _ = generate_demo_data()
    result = analyze_question("Where should I invest an additional $10K?", campaigns)
    assert result.intent == "budget_allocation"
    assert "$3,000" in result.recommendation
    assert "modeled measured-revenue range" in " ".join(result.evidence)


def test_channel_increase_extracts_channel_and_percent():
    campaigns, _ = generate_demo_data()
    result = analyze_question("What if Paid Search spend increases 20%?", campaigns)
    assert result.intent == "channel_increase"
    assert "Paid Search" in result.recommendation


def test_investigation_question_identifies_a_channel():
    campaigns, _ = generate_demo_data()
    result = analyze_question("Which channel should I investigate?", campaigns)
    assert result.intent == "channel_investigation"
    assert "Investigate" in result.recommendation
