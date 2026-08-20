# Marketing Analytics Copilot — Community Edition

An upload-only portfolio application for exploring campaign performance, MMM, multi-touch attribution, experiments, and evidence-grounded decision support using synthetic data or validated CSV files.

This distribution intentionally excludes client workspaces, live marketing connectors, stored credentials, scheduled synchronization, private report approvals, and consulting operations.

Uploads support up to five CSV files, 25 MB per file, and 250,000 combined rows at the daily `date × channel × campaign` grain. Larger or event-level datasets should be aggregated before use.

## Data inputs

The application keeps three analytical inputs separate so every result has a traceable source:

- **Campaign performance:** `date`, `channel`, `campaign`, `impressions`, `clicks`, `spend`, `conversions`, `revenue`. Powers KPIs, channel analysis, MMM, Decision Copilot scenarios, and exports.
- **Customer journeys:** `journey_id`, `path`, `converted`, `revenue`. Paths use `>` between ordered channels. Powers first-touch, last-touch, linear, position-based, time-decay, Markov, and Shapley attribution.
- **Experiment results:** `experiment`, `control_users`, `control_conversions`, `variant_users`, `variant_conversions`. Powers lift and statistical-significance readouts.

Campaign data is the core input; journey and experiment files are optional. When an input is omitted, the corresponding section is explicitly labeled as synthetic demonstration data. Downloadable templates are available inside the app.

Each input panel provides one realistic sample CSV that serves as both the schema example and the end-to-end evaluation dataset. The campaign sample contains 180 days of daily channel performance, the journey sample contains 750 ordered customer paths, and the experiment sample contains aggregated control-versus-variant results.

The exact files served by the application are versioned in [`samples/`](samples/) so reviewers can inspect the schemas directly from GitHub.

PDF and PowerPoint exports use the Community Edition's plum-and-apricot reporting identity. The PowerPoint includes an executive scorecard, trend and channel charts, recommendations, and measurement limitations.

## Decision Copilot modes

The Community Edition remains useful without a paid AI service. Its local Python decision engine parses supported questions, evaluates channel performance, bootstraps historical weekly efficiency, applies a diminishing-return penalty, and returns a structured recommendation with evidence, assumptions, risks, and a testable next step.

Supported question patterns include:

- `Where should I invest an additional $10K?`
- `Which channel is most efficient?`
- `Which channel should I investigate?`
- `What if Paid Search spend increases 20%?`

These scenarios are directional decision support, not causal forecasts. Material budget changes should be validated with holdouts, geo experiments, or randomized tests.

Users running their own clone may optionally set `OPENAI_API_KEY` in a local `.env` file. In that mode, the same Python engine performs the calculations first and the language model only explains the supplied evidence. The public demonstration does not include an API key and makes no external AI calls.

```text
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
```

Never commit `.env` or a real API key. The repository includes only `.env.example` with a blank placeholder.

The private Professional Edition roadmap adds governed AI access, authenticated client workspaces, marketing-platform connectors, scheduled refreshes, report approvals, and delivery automation. Those capabilities are intentionally not represented as Community Edition features.

The Streamlit server and application validation both enforce the 25 MB per-file limit so the interface and backend behavior remain consistent.

Copyright is retained by the author. No open-source license is granted by this distribution. Consult qualified counsel before selecting a source-available or commercial license.

Run with `pip install -e .` and `streamlit run app/streamlit_app.py`.
