from __future__ import annotations

TERMINOLOGY = {
    "ROAS": "Revenue generated for each dollar of advertising spend.",
    "CPA": "Average advertising cost required to generate one conversion.",
    "CTR": "The percentage of impressions that produced a click.",
    "CVR": "The percentage of clicks that produced a conversion.",
    "MMM": "An aggregate model that estimates how marketing channels contributed to business results over time.",
    "MTA": "A journey-based method that distributes conversion credit across measured customer touchpoints.",
    "Incrementality": "Results that occurred because of marketing and would not otherwise have happened.",
    "Confidence interval": "A range showing the uncertainty around an estimate.",
}

CLIENT_LANGUAGE = {
    "holdout_r2": "How well the model explained performance in a later validation period",
    "holdout_mape": "Average validation error",
    "contribution_share": "Estimated share of measured marketing contribution",
    "attributed_revenue": "Revenue credit assigned by the selected attribution method",
}


def explain(term: str) -> str:
    return TERMINOLOGY.get(term, term)


def client_label(internal_name: str) -> str:
    return CLIENT_LANGUAGE.get(internal_name, internal_name.replace("_", " ").title())
