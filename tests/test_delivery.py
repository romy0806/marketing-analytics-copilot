from src.data import generate_demo_data
from src.deliverables import build_delivery_content, render_pdf, render_pptx


def test_client_deliverables_have_expected_signatures():
    frame, _ = generate_demo_data(days=30); content = build_delivery_content(frame, "Demo Client", "Monthly")
    assert render_pdf(content).startswith(b"%PDF")
    assert render_pptx(content).startswith(b"PK")
    assert "observational" in " ".join(content.caveats).lower()
