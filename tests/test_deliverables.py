from io import BytesIO

from pptx import Presentation

from src.data import generate_demo_data
from src.deliverables import build_delivery_content, render_pdf, render_pptx


def test_delivery_exports_are_valid_documents():
    campaigns, _ = generate_demo_data()
    content = build_delivery_content(campaigns, "Demo Organization", "Monthly")
    powerpoint = render_pptx(content)
    pdf = render_pdf(content)
    assert powerpoint.startswith(b"PK")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 3_000
    assert len(Presentation(BytesIO(powerpoint)).slides) == 6


def test_delivery_content_contains_chart_data():
    campaigns, _ = generate_demo_data()
    content = build_delivery_content(campaigns)
    assert len(content.channel_rows) == 5
    assert content.trend_granularity == "Monthly"
    assert len(content.trend_rows) == 6


def test_auto_trend_granularity_uses_selected_period_length():
    short, _ = generate_demo_data(days=30)
    medium, _ = generate_demo_data(days=38)
    long, _ = generate_demo_data(days=180)

    assert build_delivery_content(short).trend_granularity == "Daily"
    assert build_delivery_content(medium).trend_granularity == "Weekly"
    assert build_delivery_content(long).trend_granularity == "Monthly"
