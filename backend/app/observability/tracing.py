import logging
import os

from app.config import get_settings

logger = logging.getLogger(__name__)
_ready = False


def setup_observability() -> None:
    """Export keys and initialize clients once. Missing keys leave tracing off."""
    global _ready
    settings = get_settings()
    pairs = {
        "LANGFUSE_PUBLIC_KEY": settings.langfuse_public_key,
        "LANGFUSE_SECRET_KEY": settings.langfuse_secret_key,
        "LANGFUSE_BASE_URL": settings.langfuse_base_url,
        "LANGWATCH_API_KEY": settings.langwatch_api_key,
        "LANGWATCH_PROJECT_ID": settings.langwatch_project_id,
        "LANGWATCH_ENDPOINT": settings.langwatch_endpoint,
    }
    for key, value in pairs.items():
        if value:
            os.environ[key] = value
    if settings.langwatch_enabled:
        try:
            import langwatch

            langwatch.setup(
                api_key=settings.langwatch_api_key,
                project_id=settings.langwatch_project_id or None,
                endpoint_url=settings.langwatch_endpoint or None,
            )
        except Exception:
            logger.exception("LangWatch setup failed; traces will not be sent")
    if settings.langfuse_enabled:
        try:
            from langfuse import get_client

            get_client()
        except Exception:
            logger.exception("Langfuse setup failed; traces will not be sent")
    _ready = True


def langchain_callbacks() -> tuple[list, object | None]:
    settings = get_settings()
    if not _ready:
        setup_observability()
    callbacks = []
    langfuse_handler = None
    if settings.langfuse_enabled:
        try:
            from langfuse.langchain import CallbackHandler

            langfuse_handler = CallbackHandler()
            callbacks.append(langfuse_handler)
        except Exception:
            logger.exception("Langfuse callback unavailable")
    return callbacks, langfuse_handler


def score_traces(metrics: list[dict], langfuse_handler, langwatch_trace) -> str | None:
    trace_id = getattr(langfuse_handler, "last_trace_id", None)
    settings = get_settings()
    if settings.langfuse_enabled:
        try:
            from langfuse import get_client

            client = get_client()
            for metric in metrics:
                payload = {
                    "name": metric["name"],
                    "value": float(metric["score"]),
                    "data_type": "NUMERIC",
                    "comment": metric.get("detail", "")[:500],
                }
                if trace_id:
                    payload["trace_id"] = trace_id
                if hasattr(client, "create_score"):
                    client.create_score(**payload)
            if hasattr(client, "flush"):
                client.flush()
        except Exception:
            logger.exception("failed to push Langfuse scores")
    if langwatch_trace is not None:
        for metric in metrics:
            try:
                langwatch_trace.add_evaluation(
                    name=metric["name"],
                    score=float(metric["score"]),
                    passed=float(metric["score"]) >= 0.8,
                    status="processed",
                    details=metric.get("detail", ""),
                )
            except Exception:
                logger.exception("failed to push LangWatch evaluation %s", metric["name"])
    return trace_id
