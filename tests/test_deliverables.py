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
    assert len(Presentation(BytesIO(powerpoint)).slides) == 6


def test_delivery_content_contains_chart_data():
    campaigns, _ = generate_demo_data()
    content = build_delivery_content(campaigns)
    assert len(content.channel_rows) == 5
    assert len(content.weekly_rows) >= 6
