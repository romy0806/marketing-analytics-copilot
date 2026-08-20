from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CampaignRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    date: date
    channel: str = Field(min_length=1, max_length=100)
    campaign: str = Field(min_length=1, max_length=200)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    spend: float = Field(ge=0)
    conversions: int = Field(ge=0)
    revenue: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_funnel(self):
        if self.clicks > self.impressions:
            raise ValueError("clicks cannot exceed impressions")
        if self.conversions > self.clicks:
            raise ValueError("conversions cannot exceed clicks")
        return self


class AnalysisRequest(BaseModel):
    records: list[CampaignRecord] = Field(min_length=1, max_length=100_000)


class CopilotRequest(AnalysisRequest):
    question: str = Field(min_length=3, max_length=1000)


class BudgetConstraint(BaseModel):
    channel: str
    minimum: float = Field(ge=0)
    maximum: float = Field(gt=0)

    @model_validator(mode="after")
    def bounds_are_valid(self):
        if self.minimum > self.maximum:
            raise ValueError("minimum cannot exceed maximum")
        return self


class BudgetRequest(BaseModel):
    total_budget: float = Field(gt=0)
    constraints: list[BudgetConstraint] = Field(min_length=1)


class BudgetAnalysisRequest(BudgetRequest, AnalysisRequest):
    """Single request body for budget scenarios and their measurement evidence."""
