from io import StringIO

import pytest

from src.data import (
    campaign_sample_csv,
    experiment_sample_csv,
    generate_demo_journeys,
    journey_sample_csv,
    load_campaign_csv,
    load_campaign_files,
    load_experiment_csv,
    load_journey_csv,
)


def test_upload_schema_validation():
    with pytest.raises(ValueError, match="Missing required columns"):
        load_campaign_csv(StringIO("date,spend\n2026-01-01,10"))


def test_demo_journeys_are_valid():
    journeys = generate_demo_journeys(journeys=100)
    assert len(journeys) == 100
    assert journeys.path.map(len).between(1, 5).all()
    assert (journeys.loc[~journeys.converted, "revenue"] == 0).all()


def test_upload_rejects_impossible_funnel():
    data = "date,channel,campaign,impressions,clicks,spend,conversions,revenue\n2026-01-01,Email,A,10,11,10,1,20"
    with pytest.raises(ValueError, match="Clicks cannot exceed"):
        load_campaign_csv(StringIO(data))


def test_multiple_uploads_reject_duplicate_grain():
    data = "date,channel,campaign,impressions,clicks,spend,conversions,revenue\n2026-01-01,Email,A,100,10,10,1,20"
    first, second = StringIO(data), StringIO(data)
    first.name, second.name = "one.csv", "two.csv"
    with pytest.raises(ValueError, match="Duplicate date-channel-campaign"):
        load_campaign_files([first, second])


def test_combined_row_limit_is_enforced():
    header = "date,channel,campaign,impressions,clicks,spend,conversions,revenue\n"
    first = StringIO(header + "2026-01-01,Email,A,100,10,10,1,20\n")
    second = StringIO(header + "2026-01-02,Email,B,100,10,10,1,20\n")
    with pytest.raises(ValueError, match="Combined uploads"):
        load_campaign_files([first, second], max_rows=1)


def test_journey_upload_parses_ordered_path_and_boolean():
    data = StringIO("journey_id,path,converted,revenue\nJ1,A > B,true,25")
    result = load_journey_csv(data)
    assert result.loc[0, "path"] == ["A", "B"]
    assert bool(result.loc[0, "converted"])


def test_journey_upload_rejects_revenue_without_conversion():
    data = StringIO("journey_id,path,converted,revenue\nJ1,A > B,false,25")
    with pytest.raises(ValueError, match="Non-converting journeys"):
        load_journey_csv(data)


def test_experiment_upload_rejects_impossible_conversion_count():
    data = StringIO(
        "experiment,control_users,control_conversions,variant_users,variant_conversions\n"
        "Test,100,101,100,20"
    )
    with pytest.raises(ValueError, match="Control conversions cannot exceed"):
        load_experiment_csv(data)


def test_realistic_samples_pass_their_loaders():
    campaigns = StringIO(campaign_sample_csv())
    campaigns.name = "campaign-sample.csv"
    assert load_campaign_files([campaigns])["date"].nunique() == 180
    assert len(load_journey_csv(StringIO(journey_sample_csv()))) == 750
    assert len(load_experiment_csv(StringIO(experiment_sample_csv()))) >= 2
