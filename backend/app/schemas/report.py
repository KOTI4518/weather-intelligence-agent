from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    location: str = Field(min_length=2, max_length=160)
    question: str = Field(
        default="What weather risks should I plan for over the next 7 days?",
        max_length=1000,
    )
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class MetricScore(BaseModel):
    name: str
    score: float
    detail: str


class ReportResponse(BaseModel):
    id: str
    location: dict
    question: str
    current: dict
    next_24h: dict
    daily: list
    historical: dict
    risks: list
    advisory: str
    model_name: str
    tools_used: list[str]
    attribution: str
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int
    trace_id: str | None = None
    evaluation: list[MetricScore]


class RunSummary(BaseModel):
    id: str
    location_name: str
    question: str
    model_name: str
    latency_ms: int
    created_at: str
    metrics: list[MetricScore]
