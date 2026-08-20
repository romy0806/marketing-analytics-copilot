from __future__ import annotations

import os

import pandas as pd
from dotenv import load_dotenv

from src.decision_engine import analyze_question

load_dotenv()

SYSTEM_PROMPT = """You are a senior marketing analytics copilot. Use only the supplied metrics.
Separate observations from recommendations, state assumptions, never invent causality, and keep the
answer concise. Do not claim attribution proves incrementality."""


def answer_question(question: str, frame: pd.DataFrame) -> str:
    """Calculate evidence locally, then optionally use an LLM to explain it."""
    if not question.strip():
        return "Ask a question about channel efficiency, campaign performance, or budget allocation."
    analysis = analyze_question(question, frame)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return analysis.to_markdown()
    from openai import OpenAI

    response = OpenAI(api_key=api_key).responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        instructions=SYSTEM_PROMPT,
        input=(
            f"Question: {question}\n"
            f"Calculated decision evidence: {analysis.to_dict()}\n"
            "Explain this evidence without changing the calculations."
        ),
    )
    return response.output_text


def copilot_mode() -> str:
    return "AI-enhanced mode" if os.getenv("OPENAI_API_KEY") else "Community mode"
