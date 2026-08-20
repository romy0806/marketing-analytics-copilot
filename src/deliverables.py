from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from math import ceil

import pandas as pd
from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

from src.analytics import calculate_kpis, channel_performance, deterministic_brief
from src.communication import TERMINOLOGY

PLUM = RGBColor(45, 27, 61)
MID_PLUM = RGBColor(109, 63, 114)
APRICOT = RGBColor(231, 111, 81)
IVORY = RGBColor(250, 247, 242)
INK = RGBColor(42, 31, 51)
MUTED = RGBColor(118, 107, 122)
WHITE = RGBColor(255, 255, 255)


@dataclass(frozen=True)
class DeliveryContent:
    title: str
    organization: str
    reporting_period: str
    executive_summary: str
    observations: tuple[str, ...]
    recommendations: tuple[str, ...]
    caveats: tuple[str, ...]
    kpis: dict[str, float]
    channel_rows: tuple[tuple[str, float], ...]
    trend_granularity: str
    trend_rows: tuple[tuple[str, float], ...]


def build_delivery_content(
    frame: pd.DataFrame,
    organization: str = "Marketing Performance Demo",
    trend_granularity: str = "Auto",
) -> DeliveryContent:
    kpis = calculate_kpis(frame)
    channels = channel_performance(frame)
    resolved_granularity, trend = _reporting_trend(frame, trend_granularity)
    best, lowest = channels.iloc[0], channels.iloc[-1]
    start, end = frame.date.min().date(), frame.date.max().date()
    return DeliveryContent(
        title="Marketing Performance Review",
        organization=organization,
        reporting_period=f"{start} to {end}",
        executive_summary=deterministic_brief(frame),
        observations=(
            f"Marketing generated ${kpis['revenue']:,.0f} in measured revenue from ${kpis['spend']:,.0f} in spend.",
            f"{best.channel} had the strongest observed return at {best.roas:.2f}x ROAS.",
            f"{lowest.channel} had the lowest observed return at {lowest.roas:.2f}x ROAS.",
        ),
        recommendations=(
            f"Review the campaigns and audiences driving {best.channel} performance before increasing investment.",
            f"Investigate tracking, targeting, and creative performance in {lowest.channel} before reducing investment.",
            "Use a controlled experiment before making a material budget shift.",
        ),
        caveats=(
            "Channel efficiency is observational and does not independently prove incremental impact.",
            "Results depend on the accuracy and completeness of the supplied data.",
        ),
        kpis=kpis,
        channel_rows=tuple((str(row.channel), float(row.roas)) for row in channels.itertuples()),
        trend_granularity=resolved_granularity,
        trend_rows=tuple((str(row.period_label), float(row.roas)) for row in trend.itertuples()),
    )


def _reporting_trend(frame: pd.DataFrame, requested: str) -> tuple[str, pd.DataFrame]:
    allowed = {"Auto", "Daily", "Weekly", "Monthly"}
    if requested not in allowed:
        raise ValueError(f"Trend granularity must be one of: {', '.join(sorted(allowed))}.")

    start, end = frame.date.min().date(), frame.date.max().date()
    observed_days = (end - start).days + 1
    resolved = requested
    if requested == "Auto":
        resolved = (
            "Daily" if observed_days <= 31 else "Weekly" if observed_days <= 120 else "Monthly"
        )

    if resolved == "Daily":
        period = frame.date.dt.normalize()
        label_format = "%b %d"
    elif resolved == "Weekly":
        period = frame.date.dt.to_period("W").dt.start_time
        label_format = "%b %d"
    else:
        period = frame.date.dt.to_period("M").dt.start_time
        label_format = "%b %Y"

    trend = (
        frame.assign(period=period)
        .groupby("period", as_index=False)
        .agg(spend=("spend", "sum"), revenue=("revenue", "sum"))
    )
    trend["roas"] = trend.apply(
        lambda row: float(row.revenue / row.spend) if row.spend else 0.0,
        axis=1,
    )
    trend["period_label"] = trend.period.dt.strftime(label_format)
    return resolved, trend


def render_pptx(content: DeliveryContent) -> bytes:
    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)
    _title_slide(deck, content)
    _scorecard_slide(deck, content)
    _trend_slide(deck, content)
    _channel_slide(deck, content)
    _actions_slide(deck, content)
    _method_slide(deck, content)
    output = BytesIO()
    deck.save(output)
    return output.getvalue()


def _blank_slide(deck: Presentation, title: str, number: int):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = IVORY
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.16), deck.slide_height)
    accent.fill.solid()
    accent.fill.fore_color.rgb = APRICOT
    accent.line.fill.background()
    _text(slide, title, 0.65, 0.42, 11.7, 0.55, 28, INK, bold=True)
    _text(
        slide, f"{number:02d}", 12.05, 0.48, 0.55, 0.3, 11, MUTED, bold=True, align=PP_ALIGN.RIGHT
    )
    return slide


def _title_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PLUM
    band = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(9.8), 0, Inches(3.533), deck.slide_height
    )
    band.fill.solid()
    band.fill.fore_color.rgb = APRICOT
    band.line.fill.background()
    _text(
        slide, "MARKETING MEASUREMENT", 0.85, 0.72, 6.5, 0.3, 12, RGBColor(255, 214, 201), bold=True
    )
    _text(slide, content.title, 0.85, 1.65, 8.1, 1.55, 34, WHITE, bold=True)
    _text(slide, content.organization, 0.85, 4.3, 7.4, 0.45, 20, WHITE, bold=True)
    _text(slide, content.reporting_period, 0.85, 4.85, 7.4, 0.35, 15, RGBColor(232, 220, 235))
    _text(
        slide,
        "Prepared with Marketing Analytics Copilot",
        0.85,
        6.6,
        7.4,
        0.3,
        11,
        RGBColor(232, 220, 235),
    )


def _scorecard_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = _blank_slide(deck, "The portfolio generated measurable return", 2)
    _text(slide, content.executive_summary, 0.68, 1.15, 11.9, 0.85, 17, MUTED)
    metrics = [
        ("MEDIA SPEND", f"${content.kpis['spend']:,.0f}"),
        ("MEASURED REVENUE", f"${content.kpis['revenue']:,.0f}"),
        ("ROAS", f"{content.kpis['roas']:.2f}x"),
        ("CPA", f"${content.kpis['cpa']:,.2f}"),
        ("CTR", f"{content.kpis['ctr']:.2%}"),
        ("CVR", f"{content.kpis['cvr']:.2%}"),
    ]
    for index, (label, value) in enumerate(metrics):
        x = 0.7 + (index % 3) * 4.15
        y = 2.35 + (index // 3) * 1.72
        _text(slide, label, x, y, 3.6, 0.25, 11, APRICOT, bold=True)
        _text(slide, value, x, y + 0.38, 3.6, 0.62, 27, INK, bold=True)


def _trend_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = _blank_slide(
        deck,
        f"ROAS trend shown at {content.trend_granularity.lower()} granularity",
        3,
    )
    data = ChartData()
    data.categories = [row[0] for row in content.trend_rows]
    data.add_series("ROAS", [row[1] for row in content.trend_rows])
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.LINE_MARKERS,
        Inches(0.75),
        Inches(1.35),
        Inches(11.85),
        Inches(4.75),
        data,
    ).chart
    chart.has_legend = False
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.tick_labels.font.size = Pt(11)
    chart.category_axis.tick_labels.font.size = Pt(10)
    series = chart.series[0]
    series.format.line.color.rgb = MID_PLUM
    series.format.line.width = Pt(2.5)
    series.marker.format.fill.solid()
    series.marker.format.fill.fore_color.rgb = APRICOT
    _footer(
        slide, "Observed ROAS is descriptive; validate major budget shifts with controlled tests."
    )


def _channel_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = _blank_slide(deck, "Channel efficiency identifies where to investigate next", 4)
    data = ChartData()
    data.categories = [row[0] for row in content.channel_rows]
    data.add_series("ROAS", [row[1] for row in content.channel_rows])
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED,
        Inches(0.7),
        Inches(1.35),
        Inches(7.35),
        Inches(4.9),
        data,
    ).chart
    chart.has_legend = False
    chart.value_axis.has_major_gridlines = True
    chart.series[0].format.fill.solid()
    chart.series[0].format.fill.fore_color.rgb = MID_PLUM
    best, weakest = content.channel_rows[0], content.channel_rows[-1]
    _text(slide, "STRONGEST OBSERVED RETURN", 8.55, 1.55, 3.7, 0.3, 11, APRICOT, bold=True)
    _text(slide, best[0], 8.55, 2.05, 3.7, 0.45, 24, INK, bold=True)
    _text(slide, f"{best[1]:.2f}x ROAS", 8.55, 2.55, 3.7, 0.4, 18, MID_PLUM, bold=True)
    _text(slide, "LOWEST OBSERVED RETURN", 8.55, 3.55, 3.7, 0.3, 11, APRICOT, bold=True)
    _text(slide, weakest[0], 8.55, 4.05, 3.7, 0.45, 24, INK, bold=True)
    _text(slide, f"{weakest[1]:.2f}x ROAS", 8.55, 4.55, 3.7, 0.4, 18, MID_PLUM, bold=True)
    _footer(slide, "Efficiency does not independently establish incremental impact.")


def _actions_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = _blank_slide(deck, "Prioritize controlled learning before reallocating budget", 5)
    for index, recommendation in enumerate(content.recommendations, start=1):
        y = 1.35 + (index - 1) * 1.55
        _text(slide, str(index), 0.78, y, 0.45, 0.45, 22, APRICOT, bold=True)
        _text(slide, recommendation, 1.45, y - 0.02, 10.65, 0.82, 19, INK, bold=index == 1)
    _footer(slide, "Recommended sequence: diagnose, test, then scale.")


def _method_slide(deck: Presentation, content: DeliveryContent) -> None:
    slide = _blank_slide(deck, "Interpret the findings within their measurement limits", 6)
    _text(slide, "IMPORTANT CONTEXT", 0.75, 1.32, 4.9, 0.3, 12, APRICOT, bold=True)
    for index, caveat in enumerate(content.caveats):
        _text(slide, f"- {caveat}", 0.78, 1.85 + index * 0.85, 5.35, 0.65, 17, INK)
    _text(slide, "PLAIN-LANGUAGE GLOSSARY", 6.75, 1.32, 5.2, 0.3, 12, APRICOT, bold=True)
    for index, (term, definition) in enumerate(list(TERMINOLOGY.items())[:5]):
        _text(slide, term, 6.75, 1.8 + index * 0.83, 1.35, 0.35, 15, INK, bold=True)
        _text(slide, definition, 8.2, 1.8 + index * 0.83, 4.15, 0.6, 14, MUTED)
    _footer(slide, f"Source: supplied campaign data | Reporting period: {content.reporting_period}")


def _text(slide, text, x, y, width, height, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = str(text)
    paragraph.alignment = align
    paragraph.font.name = "Aptos"
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = color
    return box


def _footer(slide, text: str) -> None:
    _text(slide, text, 0.72, 6.85, 11.9, 0.25, 10, MUTED)


def render_pdf(content: DeliveryContent) -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    width, height = letter
    canvas.setFillColor(HexColor("#2D1B3D"))
    canvas.rect(0, height - 110, width, 110, fill=1, stroke=0)
    canvas.setFillColor(HexColor("#E76F51"))
    canvas.rect(0, height - 114, width, 4, fill=1, stroke=0)
    canvas.setFillColor(HexColor("#FFFFFF"))
    canvas.setFont("Helvetica-Bold", 18)
    canvas.drawString(48, height - 54, content.title)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(
        48,
        height - 78,
        f"{content.organization} | {content.reporting_period} | {content.trend_granularity} trend",
    )
    y = height - 145
    sections = [
        ("Executive summary", [content.executive_summary]),
        ("What happened", content.observations),
        ("Recommended actions", content.recommendations),
        ("Important context", content.caveats),
        ("Plain-language glossary", tuple(f"{key}: {value}" for key, value in TERMINOLOGY.items())),
    ]
    for heading, items in sections:
        if heading == "What happened":
            if y < 235:
                canvas.showPage()
                y = height - 60
            y = _draw_pdf_trend(canvas, content, y)
        if y < 130:
            canvas.showPage()
            y = height - 60
        canvas.setFillColor(HexColor("#2D1B3D"))
        canvas.setFont("Helvetica-Bold", 12)
        canvas.drawString(48, y, heading)
        y -= 18
        canvas.setFillColor(HexColor("#2A1F33"))
        canvas.setFont("Helvetica", 9)
        for item in items:
            for line in _wrap(str(item), 92):
                canvas.drawString(58, y, line)
                y -= 12
            y -= 5
    canvas.save()
    return output.getvalue()


def _draw_pdf_trend(canvas: Canvas, content: DeliveryContent, y: float) -> float:
    rows = content.trend_rows
    canvas.setFillColor(HexColor("#2D1B3D"))
    canvas.setFont("Helvetica-Bold", 12)
    canvas.drawString(48, y, f"ROAS trend ({content.trend_granularity.lower()})")

    chart_left, chart_bottom = 62, y - 158
    chart_width, chart_height = 492, 118
    values = [value for _, value in rows]
    minimum, maximum = min(values), max(values)
    spread = maximum - minimum
    padding = spread * 0.12 if spread else max(maximum * 0.08, 0.1)
    lower, upper = minimum - padding, maximum + padding

    canvas.setStrokeColor(HexColor("#E4DCE7"))
    canvas.setLineWidth(0.6)
    for index in range(4):
        grid_y = chart_bottom + index * chart_height / 3
        canvas.line(chart_left, grid_y, chart_left + chart_width, grid_y)

    def point(index: int, value: float) -> tuple[float, float]:
        x = chart_left if len(rows) == 1 else chart_left + index * chart_width / (len(rows) - 1)
        scaled = (value - lower) / (upper - lower) if upper != lower else 0.5
        return x, chart_bottom + scaled * chart_height

    path = canvas.beginPath()
    for index, (_, value) in enumerate(rows):
        x, point_y = point(index, value)
        path.moveTo(x, point_y) if index == 0 else path.lineTo(x, point_y)
    canvas.setStrokeColor(HexColor("#6D3F72"))
    canvas.setLineWidth(2)
    canvas.drawPath(path, stroke=1, fill=0)

    canvas.setFillColor(HexColor("#E76F51"))
    for index, (_, value) in enumerate(rows):
        x, point_y = point(index, value)
        canvas.circle(x, point_y, 2.4, stroke=0, fill=1)

    label_step = max(1, ceil(len(rows) / 6))
    canvas.setFillColor(HexColor("#766B7A"))
    canvas.setFont("Helvetica", 7)
    for index, (label, _) in enumerate(rows):
        if index % label_step == 0 or index == len(rows) - 1:
            x, _ = point(index, values[index])
            canvas.drawCentredString(x, chart_bottom - 12, label)

    canvas.setFont("Helvetica", 7)
    canvas.drawRightString(chart_left - 5, chart_bottom - 1, f"{lower:.2f}x")
    canvas.drawRightString(chart_left - 5, chart_bottom + chart_height - 2, f"{upper:.2f}x")
    return chart_bottom - 30


def _wrap(text: str, length: int) -> list[str]:
    words = text.split()
    lines, current = [], []
    for word in words:
        if current and len(" ".join([*current, word])) > length:
            lines.append(" ".join(current))
            current = []
        current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines
