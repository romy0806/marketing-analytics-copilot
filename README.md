# Marketing Analytics Copilot — Community Edition

[**Launch Live Demo**](https://marketing-analytics-copilot.streamlit.app)

A production-style marketing measurement application for analyzing campaign performance, marketing mix, multi-touch attribution, experiments, and budget scenarios using synthetic data or validated CSV uploads.

The objective is to help marketers compare channel performance, evaluate measurement evidence, identify opportunities, and convert analysis into client-ready PDF and PowerPoint reports.

## Key capabilities

* Campaign KPIs with dynamic date and channel filters
* Marketing mix modeling with adstock, saturation, seasonality, and holdout validation
* Seven multi-touch attribution methods, including Markov and Shapley
* Statistical control-versus-variant experiment evaluation
* Deterministic budget simulations and decision support
* Adaptive daily, weekly, and monthly trend reporting
* Branded PDF and PowerPoint exports
* Validated CSV ingestion and automated testing

## Data inputs

The application keeps three analytical inputs separate so every result has a traceable source:

* **Campaign performance:** `date`, `channel`, `campaign`, `impressions`, `clicks`, `spend`, `conversions`, `revenue`
* **Customer journeys:** `journey_id`, `path`, `converted`, `revenue`
* **Experiment results:** `experiment`, `control_users`, `control_conversions`, `variant_users`, `variant_conversions`

Campaign data powers KPIs, channel analysis, marketing mix modeling, budget scenarios, and reports. Journey data enables multi-touch attribution, while experiment data enables lift and statistical-significance analysis.

Campaign data is the core input. Journey and experiment files are optional. If an input is not uploaded, the corresponding analysis is clearly labeled as synthetic demonstration data.

Each input panel includes a realistic sample CSV that serves as both a schema example and an end-to-end evaluation dataset. The same files are available in the [`samples/`](samples/) directory.

## Decision Copilot

The hosted Community Edition does not require a paid AI service. Its deterministic Python decision engine evaluates channel performance, historical efficiency, uncertainty, and diminishing returns before producing a structured recommendation.

Example questions include:

* `Where should I invest an additional $10K?`
* `Which channel is most efficient?`
* `Which channel should I investigate?`
* `What if Paid Search spend increases by 20%?`

Recommendations include supporting evidence, assumptions, risks, and a suggested validation step.

These scenarios provide directional decision support rather than causal forecasts. Material budget changes should be validated using holdouts, geo experiments, or randomized tests.

## Optional local AI explanation

The public Streamlit application does not contain an OpenAI API key and does not make paid AI calls on behalf of users.

People running the project locally may optionally supply their own OpenAI API key. The Python decision engine performs the calculations first; the language model is used only to explain the supplied evidence in natural language.

```text
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
```

API usage is billed to the key owner. Never commit a `.env` file or real API key. The repository includes only `.env.example` with an empty placeholder.

## Editions

This repository contains the public Community Edition, designed for portfolio demonstration, learning, and non-commercial evaluation.

A separate private edition may be developed for consulting engagements, including client-specific data integrations, governed workspaces, scheduled reporting, and delivery workflows.

## Measurement limitations

Marketing mix and attribution results are observational estimates and should not be interpreted as proof of causality.

Marketing mix modeling also requires sufficient historical coverage for model training and holdout validation. When the selected dataset does not meet the minimum requirement, the application keeps campaign analysis available and clearly explains why the model cannot be fitted.

## Application limits

Uploads support:

* Up to five campaign CSV files
* Up to 25 MB per file
* Up to 250,000 combined campaign rows
* Daily `date × channel × campaign` data

Larger or event-level datasets should be aggregated before upload.

## Technology

* Python
* Streamlit
* Pandas
* NumPy
* SciPy
* Plotly
* SQLAlchemy
* ReportLab
* python-pptx
* Pytest
* Ruff
* GitHub Actions

## Run locally

Python 3.11 or later is required.

Create a virtual environment:

```bash
python -m venv .venv
```

Install the project:

```bash
pip install -e .
```

Run the application:

```bash
streamlit run app/streamlit_app.py
```

On Windows, the application can also be run without activating the virtual environment:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
```

## Quality checks

Run code-quality checks:

```bash
ruff check .
```

Run the automated test suite:

```bash
pytest -q
```

GitHub Actions runs these checks automatically when repository updates are pushed.
