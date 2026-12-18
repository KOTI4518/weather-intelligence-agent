"""LangChain tools. The graph calls these directly so each step is traced."""

from langchain_core.tools import tool

from app.weather.client import (
    get_client,
    historical_window,
    normalize_archive,
    normalize_forecast,
)


@tool
def geocode_location(name: str) -> dict:
    """Resolve a place name to latitude, longitude, timezone, and country."""
    return get_client().geocode(name)


@tool
def current_and_forecast(latitude: float, longitude: float) -> dict:
    """Fetch current conditions, the next 24 hours, and the next 7 days."""
    return normalize_forecast(get_client().forecast(latitude, longitude))


@tool
def historical_weather(latitude: float, longitude: float, timezone_name: str) -> dict:
    """Fetch the Open-Meteo archive for the same calendar date one year ago."""
    day = historical_window(timezone_name)
    payload = get_client().archive_day(latitude, longitude, day)
    return normalize_archive(payload, day)


WEATHER_TOOLS = [geocode_location, current_and_forecast, historical_weather]
