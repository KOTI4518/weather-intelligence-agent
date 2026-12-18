import json
import logging
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import weather_graph
from app.db.models import AgentRun, EvaluationResult, Location, WeatherSnapshot
from app.evaluation.metrics import constraint_adherence, groundedness, schema_validity, section_completeness
from app.observability.tracing import langchain_callbacks, score_traces
from app.schemas.report import MetricScore, ReportRequest, ReportResponse, RunSummary
from app.weather.client import WeatherProviderError

logger = logging.getLogger(__name__)


class ReportFailure(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


def _upsert_location(db: Session, location: dict) -> Location:
    latitude = round(float(location["latitude"]), 4)
    longitude = round(float(location["longitude"]), 4)
    name = location.get("name") or "Unknown"
    existing = db.scalar(
        select(Location).where(
            Location.name == name,
            Location.latitude == latitude,
            Location.longitude == longitude,
        )
    )
    if existing:
        return existing
    row = Location(
        name=name,
        admin_area=location.get("admin_area"),
        country=location.get("country"),
        timezone=location.get("timezone") or "UTC",
        latitude=latitude,
        longitude=longitude,
    )
    db.add(row)
    db.flush()
    return row


def _metrics(report: dict, evidence: dict, risks: list, model_adherence: float) -> list[dict]:
    evidence_text = json.dumps({"evidence": evidence, "risks": risks}, default=str)
    advisory = report["advisory"]
    rows = [
        {
            "name": "groundedness",
            "score": groundedness(advisory, evidence_text),
            "detail": "Share of numbers in the advisory that also appear in the tool evidence.",
        },
        {
            "name": "served_constraint_adherence",
            "score": constraint_adherence(advisory),
            "detail": "Served text avoids spray commands and disease-diagnosis claims.",
        },
        {
            "name": "model_constraint_adherence",
            "score": model_adherence,
            "detail": "Score of the raw model draft before the safety fallback. 1 when the template was used.",
        },
        {
            "name": "section_completeness",
            "score": section_completeness(advisory),
            "detail": "Required sections: Summary, Evidence, Risks, Operational notes, Limits.",
        },
        {
            "name": "schema_validity",
            "score": schema_validity(report),
            "detail": "Report contains location, current conditions, 24-hour window, daily forecast, risks, advisory, and attribution.",
        },
        {
            "name": "latency_ms",
            "score": float(report["latency_ms"]),
            "detail": "End-to-end milliseconds for the agent run.",
        },
        {
            "name": "prompt_tokens",
            "score": float(report["prompt_tokens"]),
            "detail": "Prompt tokens reported by the model provider. Zero when the rules template is used.",
        },
        {
            "name": "completion_tokens",
            "score": float(report["completion_tokens"]),
            "detail": "Completion tokens reported by the model provider. Zero when the rules template is used.",
        },
    ]
    return rows


def run_weather_report(
    db: Session,
    request: ReportRequest,
    *,
    langwatch_trace=None,
) -> ReportResponse:
    callbacks, langfuse_handler = langchain_callbacks()
    if langwatch_trace is not None:
        try:
            callbacks.append(langwatch_trace.get_langchain_callback())
        except Exception:
            logger.exception("LangWatch callback unavailable")
    started = time.perf_counter()
    state = weather_graph.invoke(
        {
            "question": request.question,
            "location_query": request.location,
            "latitude": request.latitude,
            "longitude": request.longitude,
            "tools_used": [],
        },
        config={
            "callbacks": callbacks,
            "metadata": {
                "langfuse_tags": ["weather-intelligence", "agrimind"],
            },
        },
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    if state.get("error"):
        raise ReportFailure(state["error"], int(state.get("error_status") or 502))

    evidence = state["evidence"]
    risks = state["risks"]
    location = _upsert_location(db, state["location"])
    for kind in ("current", "next_24h", "daily"):
        db.add(WeatherSnapshot(location_id=location.id, kind=kind, payload=evidence.get(kind) or {}))
    if evidence.get("historical"):
        db.add(WeatherSnapshot(location_id=location.id, kind="historical", payload=evidence["historical"]))

    report_body = {
        "location": {
            "name": location.name,
            "admin_area": location.admin_area,
            "country": location.country,
            "timezone": location.timezone,
            "latitude": location.latitude,
            "longitude": location.longitude,
        },
        "question": request.question,
        "current": evidence.get("current") or {},
        "next_24h": evidence.get("next_24h") or {},
        "daily": evidence.get("daily") or [],
        "historical": evidence.get("historical") or {},
        "risks": risks,
        "advisory": state.get("advisory") or "",
        "model_name": state.get("model_name") or "rules-template",
        "tools_used": state.get("tools_used") or [],
        "attribution": evidence.get("attribution") or "Weather data by Open-Meteo (https://open-meteo.com/)",
        "latency_ms": latency_ms,
        "prompt_tokens": int(state.get("prompt_tokens") or 0),
        "completion_tokens": int(state.get("completion_tokens") or 0),
    }
    metric_rows = _metrics(
        report_body,
        evidence,
        risks,
        float(state.get("model_constraint_adherence") if state.get("model_constraint_adherence") is not None else 1.0),
    )
    trace_id = score_traces(metric_rows, langfuse_handler, langwatch_trace)
    run = AgentRun(
        location_id=location.id,
        question=request.question,
        report=report_body,
        advisory=report_body["advisory"],
        model_name=report_body["model_name"],
        latency_ms=latency_ms,
        prompt_tokens=report_body["prompt_tokens"],
        completion_tokens=report_body["completion_tokens"],
        trace_id=trace_id,
    )
    db.add(run)
    db.flush()
    for metric in metric_rows:
        db.add(
            EvaluationResult(
                run_id=run.id,
                metric=metric["name"],
                score=float(metric["score"]),
                detail=metric["detail"],
            )
        )
    db.commit()
    return ReportResponse(
        id=run.id,
        trace_id=trace_id,
        evaluation=[MetricScore(**metric) for metric in metric_rows],
        **report_body,
    )


def list_runs(db: Session, limit: int = 10) -> list[RunSummary]:
    rows = db.scalars(select(AgentRun).order_by(AgentRun.created_at.desc()).limit(limit)).all()
    summaries = []
    for row in rows:
        metrics = [
            MetricScore(name=item.metric, score=item.score, detail=item.detail) for item in row.evaluations
        ]
        summaries.append(
            RunSummary(
                id=row.id,
                location_name=row.location.name if row.location else "",
                question=row.question,
                model_name=row.model_name,
                latency_ms=row.latency_ms,
                created_at=row.created_at.isoformat(),
                metrics=metrics,
            )
        )
    return summaries


def provider_error(exc: Exception) -> ReportFailure:
    if isinstance(exc, ReportFailure):
        return exc
    if isinstance(exc, WeatherProviderError):
        return ReportFailure(str(exc), 502)
    logger.exception("weather report failed")
    return ReportFailure("Weather report failed.", 500)
