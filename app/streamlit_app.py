from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics import (
    calculate_kpis,
    channel_performance,
    deterministic_brief,
    evaluate_experiment,
    weekly_performance,
)
from src.copilot import answer_question, copilot_mode
from src.data import (
    generate_demo_data,
    generate_demo_journeys,
    load_campaign_files,
    load_experiment_csv,
    load_journey_csv,
)
from src.deliverables import build_delivery_content, render_pdf, render_pptx
from src.measurement import compare_mta_models, fit_marketing_mix_model

st.set_page_config(
    page_title="Marketing Analytics Copilot",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(f"<style>{(ROOT / 'app' / 'styles.css').read_text()}</style>", unsafe_allow_html=True)


def section_header(kicker: str, title: str, copy: str) -> None:
    st.markdown(
        f'<div class="section-kicker">{kicker}</div><div class="section-title">{title}</div>'
        f'<div class="section-copy">{copy}</div>',
        unsafe_allow_html=True,
    )


def kpi_card(column, label: str, value: str, help_text: str) -> None:
    column.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-help">{help_text}</div></div>',
        unsafe_allow_html=True,
    )


def style_chart(figure, y_format: str | None = None):
    figure.update_layout(
        template="plotly_white",
        font=dict(family="Inter, Segoe UI, sans-serif", size=14, color="#5F5365"),
        title=dict(font=dict(size=21, color="#2A1F33"), x=0.01),
        margin=dict(l=24, r=24, t=68, b=35),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        coloraxis_colorbar=dict(title=""),
        hoverlabel=dict(bgcolor="#2D1B3D", font_color="white"),
    )
    figure.update_xaxes(showgrid=False, linecolor="#E4DCE7", title=None)
    figure.update_yaxes(gridcolor="#EEE8F0", zeroline=False, tickformat=y_format)
    return figure


st.markdown(
    """
    <div class="hero">
      <div class="hero-eyebrow">Marketing Measurement Workspace</div>
      <h1>Marketing Analytics Copilot</h1>
      <p>Turn campaign performance, attribution, and experiments into defensible decisions and client-ready reporting.</p>
      <div class="hero-meta">
        <span class="hero-pill">Synthetic demo ready</span>
        <span class="hero-pill">No API key required</span>
        <span class="hero-pill">Privacy-conscious uploads</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## Workspace controls")
    st.caption("Set the analysis view first, then add data only when you need to replace the demo.")
    filter_panel = st.container(border=True)
    st.markdown("### Data sources")
    st.caption("Optional uploads replace the synthetic demonstration datasets.")
    with st.expander("1 · Campaign performance"):
        st.caption("Required for KPIs, channel analysis, MMM, Decision Copilot, and reports.")
        campaign_uploads = st.file_uploader(
            "Campaign CSV files",
            type=["csv"],
            accept_multiple_files=True,
            key="campaign_uploads",
        )
        st.download_button(
            "Download sample CSV",
            (ROOT / "samples" / "campaign-performance-sample.csv").read_bytes(),
            file_name="campaign-performance-sample.csv",
            mime="text/csv",
            key="campaign_sample",
        )
    with st.expander("2 · Customer journeys"):
        st.caption("Optional. Required for user-level multi-touch attribution.")
        journey_upload = st.file_uploader(
            "Journey CSV",
            type=["csv"],
            key="journey_upload",
        )
        st.download_button(
            "Download sample CSV",
            (ROOT / "samples" / "customer-journey-sample.csv").read_bytes(),
            file_name="customer-journey-sample.csv",
            mime="text/csv",
            key="journey_sample",
        )
    with st.expander("3 · Experiment results"):
        st.caption("Optional. Required for control-versus-variant evaluation.")
        experiment_upload = st.file_uploader(
            "Experiment CSV",
            type=["csv"],
            key="experiment_upload",
        )
        st.download_button(
            "Download sample CSV",
            (ROOT / "samples" / "experiment-results-sample.csv").read_bytes(),
            file_name="experiment-results-sample.csv",
            mime="text/csv",
            key="experiment_sample",
        )
    st.caption("Limits: 25 MB per file and 250,000 combined campaign rows.")

demo_campaigns, demo_experiments = generate_demo_data()
demo_journeys = generate_demo_journeys()
try:
    campaigns = load_campaign_files(campaign_uploads) if campaign_uploads else demo_campaigns
    journeys = load_journey_csv(journey_upload) if journey_upload else demo_journeys
    experiments = load_experiment_csv(experiment_upload) if experiment_upload else demo_experiments
except ValueError as exc:
    st.error(str(exc))
    st.stop()

campaign_source = "Uploaded data" if campaign_uploads else "Synthetic demo"
journey_source = "Uploaded data" if journey_upload else "Synthetic demo"
experiment_source = "Uploaded data" if experiment_upload else "Synthetic demo"

min_date, max_date = campaigns.date.min().date(), campaigns.date.max().date()
with filter_panel:
    st.markdown("### Analysis view")
    st.caption(f"Campaign source: {campaign_source}")
    date_range = st.date_input(
        "Reporting period",
        (min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    channels = st.multiselect(
        "Channels",
        sorted(campaigns.channel.unique()),
        default=sorted(campaigns.channel.unique()),
    )
    st.caption("These filters update every KPI, chart, model, and report.")

st.markdown(
    '<div class="source-strip">'
    f"<span>Campaigns: <strong>{campaign_source}</strong></span>"
    f"<span>Journeys: <strong>{journey_source}</strong></span>"
    f"<span>Experiments: <strong>{experiment_source}</strong></span>"
    "</div>",
    unsafe_allow_html=True,
)

if len(date_range) == 2:
    campaigns = campaigns[campaigns.date.dt.date.between(date_range[0], date_range[1])]
campaigns = campaigns[campaigns.channel.isin(channels)]
if campaigns.empty:
    st.warning("No rows match the selected filters.")
    st.stop()

kpis = calculate_kpis(campaigns)
cards = [
    ("Media spend", f"${kpis['spend']:,.0f}", "Investment in selected channels"),
    ("Measured revenue", f"${kpis['revenue']:,.0f}", "Revenue linked to selected activity"),
    ("ROAS", f"{kpis['roas']:.2f}x", "Revenue per advertising dollar"),
    ("CPA", f"${kpis['cpa']:,.2f}", "Average cost per conversion"),
    ("CTR", f"{kpis['ctr']:.2%}", "Clicks as a share of impressions"),
    ("CVR", f"{kpis['cvr']:.2%}", "Conversions as a share of clicks"),
]
cards_html = "".join(
    '<div class="kpi-card">'
    f'<div class="kpi-label">{label}</div>'
    f'<div class="kpi-value">{value}</div>'
    f'<div class="kpi-help">{help_text}</div>'
    "</div>"
    for label, value, help_text in cards
)
st.markdown(f'<div class="kpi-grid">{cards_html}</div>', unsafe_allow_html=True)

st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

overview, channel_tab, measurement_tab, experiment_tab, copilot_tab, report_tab = st.tabs(
    [
        "Executive Overview",
        "Channel Performance",
        "MMM & Attribution",
        "Experiments",
        "Decision Copilot",
        "Download Report",
    ]
)
with overview:
    section_header(
        "Executive pulse",
        "Performance over time",
        "A consolidated view of efficiency and the most decision-relevant signal in the selected period.",
    )
    weekly = weekly_performance(campaigns)
    trend = px.line(weekly, x="week", y="roas", markers=True, title="Weekly return on ad spend")
    trend.update_traces(line=dict(color="#7C4D9E", width=3), marker=dict(size=7, color="#F28C68"))
    st.plotly_chart(style_chart(trend, ".2f"), width="stretch")
    st.markdown(
        f'<div class="insight-panel"><strong>Decision brief</strong><br>{deterministic_brief(campaigns)}</div>',
        unsafe_allow_html=True,
    )
with channel_tab:
    section_header(
        "Portfolio view",
        "Channel efficiency",
        "Compare observed return and scale before investigating campaign-level drivers.",
    )
    performance = channel_performance(campaigns)
    left, right = st.columns(2)
    roas_chart = px.bar(
        performance,
        x="channel",
        y="roas",
        color="roas",
        color_continuous_scale=["#FCE4D6", "#C8557D"],
        title="Observed ROAS by channel",
    )
    scale_chart = px.scatter(
        performance,
        x="spend",
        y="revenue",
        size="conversions",
        color="channel",
        color_discrete_sequence=["#7C4D9E", "#F28C68", "#C8557D", "#E9B44C", "#64748B"],
        title="Investment scale and measured revenue",
    )
    left.plotly_chart(style_chart(roas_chart, ".2f"), width="stretch")
    right.plotly_chart(style_chart(scale_chart, "$,.0f"), width="stretch")
    st.dataframe(
        performance.style.format(
            {"spend": "${:,.0f}", "revenue": "${:,.0f}", "roas": "{:.2f}x", "cpa": "${:,.2f}"}
        ),
        width="stretch",
    )
with measurement_tab:
    section_header(
        "Measurement lab",
        "Marketing mix and journey attribution",
        "Triangulate aggregate contribution and measured customer journeys without confusing attribution with causality.",
    )
    st.markdown("#### Marketing mix model")
    st.caption(
        "Regularized MMM with adstock, saturation, trend, seasonality, uncertainty intervals, and a 28-day holdout."
    )
    observed_days = campaigns["date"].dt.normalize().nunique()
    if observed_days < 85:
        st.info(
            f"MMM is unavailable for this upload: {observed_days} daily observations were "
            "provided, and at least 85 are required for model training and validation. "
            "Campaign KPIs and channel analysis remain available."
        )
    else:
        mmm = fit_marketing_mix_model(campaigns)
        a, b = st.columns(2)
        kpi_card(
            a, "Validation fit", f"{mmm['holdout_r2']:.2f}", "Later-period performance explained"
        )
        kpi_card(
            b,
            "Validation error",
            f"{mmm['holdout_mape']:.1%}",
            "Average error in the holdout period",
        )
        contribution_chart = px.bar(
            mmm["contributions"],
            x="channel",
            y="contribution_share",
            color="estimated_roas",
            color_continuous_scale=["#FCE4D6", "#C8557D"],
            title="Estimated channel contribution",
        )
        st.plotly_chart(style_chart(contribution_chart, ".0%"), width="stretch")
    st.markdown("#### Multi-touch attribution comparison")
    st.caption(f"Data source: {journey_source}")
    st.caption(
        "Compare heuristic and algorithmic journey attribution. Model disagreement is a diagnostic—not a reason to choose the most favorable answer."
    )
    mta = compare_mta_models(journeys)
    selected_model = st.selectbox("Attribution model", sorted(mta.model.unique()))
    selected = mta[mta.model == selected_model]
    attribution_chart = px.bar(
        selected,
        x="channel",
        y="credit_share",
        color="channel",
        color_discrete_sequence=["#7C4D9E", "#F28C68", "#C8557D", "#E9B44C", "#64748B"],
        title=f"{selected_model.replace('_', ' ').title()} credit share",
    )
    st.plotly_chart(style_chart(attribution_chart, ".0%"), width="stretch")
    with st.expander("Compare every model"):
        st.dataframe(
            mta.pivot(index="channel", columns="model", values="credit_share").style.format(
                "{:.1%}"
            ),
            width="stretch",
        )
    st.warning(
        "MMM and MTA estimate contribution from observational data. Use geo tests, holdouts, or randomized experiments to validate incrementality before major budget changes."
    )
with experiment_tab:
    section_header(
        "Learning agenda",
        "Experiment readout",
        "Separate directional movement from statistically reliable evidence before recommending scale.",
    )
    st.caption(f"Data source: {experiment_source}")
    for _, row in experiments.iterrows():
        result = evaluate_experiment(row)
        st.markdown(
            f"**{row.experiment}** — {result['relative_lift']:.1%} lift, p={result['p_value']:.3f}, "
            + ("statistically significant" if result["significant"] else "not yet significant")
        )
    st.caption(
        "Two-sided pooled-proportion z-test at α=0.05. Statistical significance is not the same as business significance."
    )
with copilot_tab:
    section_header(
        "Decision support",
        "Decision Copilot",
        "Run local statistical analysis and scenario simulation against the filtered portfolio.",
    )
    mode = copilot_mode()
    st.caption(
        f"{mode} - "
        + (
            "Grounded LLM interpretation is enabled."
            if mode == "AI-enhanced mode"
            else "No external API calls or API key required."
        )
    )
    st.caption(
        "Try: Where should I invest an additional $10K? · Which channel should I investigate? · What if Paid Search spend increases 20%?"
    )
    question = st.text_input(
        "Question", placeholder="Which channel should I investigate before reallocating budget?"
    )
    if st.button("Analyze", type="primary"):
        with st.spinner("Analyzing..."):
            st.markdown(answer_question(question, campaigns))
with report_tab:
    section_header(
        "Client delivery",
        "Create a plain-language report",
        "Package approved observations and actions without exposing model internals or implementation details.",
    )
    organization = st.text_input("Organization name", value="Marketing Performance Demo")
    trend_granularity = st.radio(
        "Trend granularity",
        ["Auto", "Daily", "Weekly", "Monthly"],
        horizontal=True,
        help="Auto uses daily detail for up to 31 days, weekly for 32–120 days, and monthly for longer periods.",
    )
    content = build_delivery_content(campaigns, organization, trend_granularity)
    selected_days = (campaigns.date.max().date() - campaigns.date.min().date()).days + 1
    st.caption(
        f"The report covers all {selected_days} selected days. "
        f"Trend charts use {content.trend_granularity.lower()} points."
    )
    st.markdown(f"**Preview:** {content.executive_summary}")
    left, right = st.columns(2)
    left.download_button(
        "Download PDF",
        render_pdf(content),
        file_name="marketing-performance-report.pdf",
        mime="application/pdf",
    )
    right.download_button(
        "Download PowerPoint",
        render_pptx(content),
        file_name="marketing-performance-report.pptx",
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
