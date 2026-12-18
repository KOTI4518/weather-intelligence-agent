from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import database_ready, get_db
from app.schemas.report import ReportRequest, ReportResponse, RunSummary
from app.services.report_service import list_runs, provider_error, run_weather_report

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    try:
        database_ready(db)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ok", "service": "weather-intelligence-agent"}


@router.post("/weather/report", response_model=ReportResponse)
def create_report(body: ReportRequest, db: Session = Depends(get_db)) -> ReportResponse:
    try:
        settings_trace = _langwatch_trace(body)
        if settings_trace is None:
            return run_weather_report(db, body)
        with settings_trace as trace:
            trace.update(input={"location": body.location, "question": body.question})
            report = run_weather_report(db, body, langwatch_trace=trace)
            trace.update(output={"advisory": report.advisory, "risks": [item["code"] for item in report.risks]})
            return report
    except Exception as exc:
        failure = provider_error(exc)
        raise HTTPException(status_code=failure.status_code, detail=str(failure)) from exc


@router.get("/runs", response_model=list[RunSummary])
def recent_runs(limit: int = 8, db: Session = Depends(get_db)) -> list[RunSummary]:
    bounded = min(max(limit, 1), 50)
    return list_runs(db, bounded)


def _langwatch_trace(body: ReportRequest):
    from app.config import get_settings

    if not get_settings().langwatch_enabled:
        return None
    try:
        import langwatch

        return langwatch.trace(
            name="weather-intelligence-report",
            metadata={"location": body.location, "agent": "weather_intelligence_agent"},
        )
    except Exception:
        return None
