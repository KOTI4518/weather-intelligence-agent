import logging
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agent.prompts import ADVISORY_PROMPT, message_text, prompt_inputs, render_template, token_counts
from app.agent.tools import current_and_forecast, geocode_location, historical_weather
from app.config import get_settings
from app.evaluation.metrics import constraint_adherence
from app.rules.engine import analyze_risks
from app.weather.client import LocationNotFoundError, WeatherProviderError

logger = logging.getLogger(__name__)


class WeatherState(TypedDict, total=False):
    question: str
    location_query: str
    latitude: float | None
    longitude: float | None
    location: dict
    evidence: dict
    risks: list[dict]
    advisory: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    model_constraint_adherence: float
    tools_used: Annotated[list[str], operator.add]
    error: str
    error_status: int


def _location_label(location: dict) -> str:
    parts = [location.get("name") or "Unknown"]
    if location.get("admin_area"):
        parts.append(location["admin_area"])
    if location.get("country"):
        parts.append(location["country"])
    return ", ".join(parts)


def geocode_node(state: WeatherState, config) -> dict:
    if state.get("latitude") is not None and state.get("longitude") is not None:
        location = {
            "name": state.get("location_query") or "Pinned location",
            "admin_area": None,
            "country": None,
            "timezone": "UTC",
            "latitude": state["latitude"],
            "longitude": state["longitude"],
        }
        return {"location": location, "tools_used": ["pinned_coordinates"]}
    try:
        location = geocode_location.invoke({"name": state["location_query"]}, config=config)
    except LocationNotFoundError as exc:
        return {"error": str(exc), "error_status": 404, "tools_used": ["geocode_location"]}
    except WeatherProviderError as exc:
        return {"error": str(exc), "error_status": 502, "tools_used": ["geocode_location"]}
    return {"location": location, "tools_used": ["geocode_location"]}


def forecast_node(state: WeatherState, config) -> dict:
    location = state["location"]
    try:
        forecast = current_and_forecast.invoke(
            {"latitude": location["latitude"], "longitude": location["longitude"]},
            config=config,
        )
    except WeatherProviderError as exc:
        return {"error": str(exc), "error_status": 502, "tools_used": ["current_and_forecast"]}
    evidence = {
        "location": location,
        "current": forecast["current"],
        "next_24h": forecast["next_24h"],
        "daily": forecast["daily"],
        "forecast_hours": forecast["forecast_hours"],
        "forecast_days": forecast["forecast_days"],
        "provider": forecast["provider"],
        "attribution": forecast["attribution"],
        "timezone": forecast.get("timezone") or location.get("timezone") or "UTC",
    }
    location = {**location, "timezone": evidence["timezone"]}
    return {"location": location, "evidence": evidence, "tools_used": ["current_and_forecast"]}


def history_node(state: WeatherState, config) -> dict:
    location = state["location"]
    evidence = dict(state.get("evidence") or {})
    try:
        history = historical_weather.invoke(
            {
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "timezone_name": location.get("timezone") or "UTC",
            },
            config=config,
        )
        evidence["historical"] = history
    except WeatherProviderError as exc:
        logger.warning("historical weather unavailable: %s", exc)
        evidence["historical"] = {
            "comparison_date": None,
            "temperature_max_c": None,
            "temperature_min_c": None,
            "precipitation_mm": None,
            "note": "Historical archive was unavailable for this request.",
        }
    return {"evidence": evidence, "tools_used": ["historical_weather"]}


def risk_node(state: WeatherState) -> dict:
    risks = analyze_risks(state.get("evidence") or {})
    return {"risks": risks, "tools_used": ["weather_risk_analysis"]}


def advise_node(state: WeatherState, config) -> dict:
    evidence = state.get("evidence") or {}
    risks = state.get("risks") or []
    location = _location_label(state.get("location") or {})
    question = state.get("question") or ""
    template = render_template(location, question, evidence, risks)
    settings = get_settings()
    if not settings.llm_enabled:
        return {
            "advisory": template,
            "model_name": "rules-template",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "model_constraint_adherence": 1.0,
            "tools_used": ["agriculture_advisory"],
        }
    try:
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(model=settings.openai_model, temperature=0, api_key=settings.openai_api_key)
        message = (ADVISORY_PROMPT | model).invoke(
            prompt_inputs(location, question, evidence, risks),
            config=config,
        )
        draft = message_text(message).strip()
        prompt_tokens, completion_tokens = token_counts(message)
        adherence = constraint_adherence(draft)
        if adherence < 1 or not draft:
            logger.warning("model advisory rejected by safety check")
            return {
                "advisory": template,
                "model_name": f"{settings.openai_model}-safety-fallback",
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "model_constraint_adherence": adherence,
                "tools_used": ["agriculture_advisory"],
            }
        return {
            "advisory": draft,
            "model_name": settings.openai_model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "model_constraint_adherence": adherence,
            "tools_used": ["agriculture_advisory"],
        }
    except Exception:
        logger.exception("advisory model call failed")
        return {
            "advisory": template,
            "model_name": "rules-template-llm-error",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "model_constraint_adherence": 0.0,
            "tools_used": ["agriculture_advisory"],
        }


def _route(next_node: str):
    def choose(state: WeatherState) -> str:
        if state.get("error"):
            return "end"
        return next_node

    return choose


def build_graph():
    graph = StateGraph(WeatherState)
    graph.add_node("geocode", geocode_node)
    graph.add_node("forecast", forecast_node)
    graph.add_node("history", history_node)
    graph.add_node("risks", risk_node)
    graph.add_node("advise", advise_node)
    graph.add_edge(START, "geocode")
    graph.add_conditional_edges("geocode", _route("forecast"), {"forecast": "forecast", "end": END})
    graph.add_conditional_edges("forecast", _route("history"), {"history": "history", "end": END})
    graph.add_edge("history", "risks")
    graph.add_edge("risks", "advise")
    graph.add_edge("advise", END)
    return graph.compile()


weather_graph = build_graph()
