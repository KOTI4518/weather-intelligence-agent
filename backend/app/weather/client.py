"""Open-Meteo access and response normalization.

Provider values are labelled as modelled. They are not field-sensor readings.
"""

import os
import ssl
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx

from app.config import get_settings

USER_AGENT = "AgriMind-WeatherIntelligence/1.0 (weather risk indicators)"
HOURLY_FIELDS = ",".join(
    [
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation_probability",
        "precipitation",
        "rain",
        "showers",
        "weather_code",
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gusts_10m",
        "shortwave_radiation",
        "et0_fao_evapotranspiration",
        "soil_temperature_0cm",
        "soil_moisture_0_to_1cm",
    ]
)
DAILY_FIELDS = ",".join(
    [
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "precipitation_probability_max",
        "wind_speed_10m_max",
        "wind_gusts_10m_max",
        "et0_fao_evapotranspiration",
        "sunshine_duration",
        "shortwave_radiation_sum",
        "weather_code",
    ]
)
CURRENT_FIELDS = ",".join(
    [
        "temperature_2m",
        "relative_humidity_2m",
        "apparent_temperature",
        "dew_point_2m",
        "precipitation",
        "weather_code",
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gusts_10m",
    ]
)


def _ssl_verify():
    """Use the OS trust store so corporate roots are accepted. Set WEATHER_SSL_VERIFY=false only for a local lab."""
    flag = os.environ.get("WEATHER_SSL_VERIFY", "true").strip().lower()
    if flag in {"0", "false", "no"}:
        return False
    return ssl.create_default_context()


class WeatherProviderError(Exception):
    """The weather provider could not complete the request."""


class LocationNotFoundError(Exception):
    """No geocoding match for the requested place name."""


class OpenMeteoClient:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self._http = http

    def geocode(self, name: str) -> dict:
        payload = self._get(
            get_settings().open_meteo_geocoding_url,
            {"name": name, "count": 1, "language": "en", "format": "json"},
        )
        results = payload.get("results") or []
        if not results:
            raise LocationNotFoundError(f"No location found for '{name}'.")
        match = results[0]
        return {
            "name": match.get("name") or name,
            "admin_area": match.get("admin1"),
            "country": match.get("country"),
            "timezone": match.get("timezone") or "UTC",
            "latitude": match["latitude"],
            "longitude": match["longitude"],
        }

    def forecast(self, latitude: float, longitude: float) -> dict:
        return self._get(
            get_settings().open_meteo_forecast_url,
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": CURRENT_FIELDS,
                "hourly": HOURLY_FIELDS,
                "daily": DAILY_FIELDS,
                "timezone": "auto",
                "forecast_days": 7,
            },
        )

    def archive_day(self, latitude: float, longitude: float, day: date) -> dict:
        stamp = day.isoformat()
        return self._get(
            get_settings().open_meteo_archive_url,
            {
                "latitude": latitude,
                "longitude": longitude,
                "start_date": stamp,
                "end_date": stamp,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "auto",
            },
        )

    def _get(self, url: str, params: dict) -> dict:
        owns_client = self._http is None
        client = self._http or httpx.Client(
            timeout=get_settings().http_timeout_seconds,
            headers={"User-Agent": USER_AGENT},
            verify=_ssl_verify(),
        )
        try:
            last_error: Exception | None = None
            for _ in range(2):
                try:
                    response = client.get(url, params=params)
                    response.raise_for_status()
                    return response.json()
                except httpx.HTTPError as exc:
                    last_error = exc
            raise WeatherProviderError(f"Open-Meteo request failed: {last_error}") from last_error
        finally:
            if owns_client:
                client.close()


_client: OpenMeteoClient | None = None


def get_client() -> OpenMeteoClient:
    global _client
    if _client is None:
        _client = OpenMeteoClient()
    return _client


def set_client(client: OpenMeteoClient | None) -> None:
    global _client
    _client = client


def _series(block: dict, *keys: str):
    for key in keys:
        if key in block and block.get(key) is not None:
            return block.get(key)
    return None


def _at(values: list | None, index: int):
    if not values or index >= len(values):
        return None
    return values[index]


def _sum(values: list | None, count: int) -> float | None:
    if not values:
        return None
    selected = [value for value in values[:count] if isinstance(value, (int, float))]
    if not selected:
        return None
    return round(sum(selected), 2)


def _max(values: list | None, count: int) -> float | None:
    if not values:
        return None
    selected = [value for value in values[:count] if isinstance(value, (int, float))]
    if not selected:
        return None
    return round(max(selected), 2)


def _mean(values: list | None, count: int) -> float | None:
    if not values:
        return None
    selected = [value for value in values[:count] if isinstance(value, (int, float))]
    if not selected:
        return None
    return round(sum(selected) / len(selected), 2)


def normalize_forecast(payload: dict) -> dict:
    current_raw = payload.get("current") or {}
    hourly = payload.get("hourly") or {}
    daily = payload.get("daily") or {}
    current = {
        "time": current_raw.get("time"),
        "temperature_c": current_raw.get("temperature_2m"),
        "apparent_temperature_c": current_raw.get("apparent_temperature"),
        "relative_humidity_pct": current_raw.get("relative_humidity_2m"),
        "dew_point_c": current_raw.get("dew_point_2m"),
        "precipitation_mm": current_raw.get("precipitation"),
        "weather_code": current_raw.get("weather_code"),
        "wind_speed_kmh": current_raw.get("wind_speed_10m"),
        "wind_direction_deg": current_raw.get("wind_direction_10m"),
        "wind_gusts_kmh": current_raw.get("wind_gusts_10m"),
    }
    hours = hourly.get("time") or []
    hour_count = min(24, len(hours)) if hours else 24
    codes = hourly.get("weather_code") or []
    next_24h = {
        "hours": hour_count or 24,
        "precipitation_mm": _sum(hourly.get("precipitation"), 24),
        "rain_mm": _sum(hourly.get("rain"), 24),
        "showers_mm": _sum(hourly.get("showers"), 24),
        "max_precipitation_probability_pct": _max(hourly.get("precipitation_probability"), 24),
        "max_temperature_c": _max(hourly.get("temperature_2m"), 24),
        "min_temperature_c": _min(hourly.get("temperature_2m"), 24),
        "max_humidity_pct": _max(hourly.get("relative_humidity_2m"), 24),
        "max_wind_kmh": _max(hourly.get("wind_speed_10m"), 24),
        "max_gusts_kmh": _max(hourly.get("wind_gusts_10m"), 24),
        "et0_mm": _sum(_series(hourly, "et0_fao_evapotranspiration", "et0_fao"), 24),
        "mean_shortwave_radiation_wm2": _mean(hourly.get("shortwave_radiation"), 24),
        "soil_temperature_c": _at(hourly.get("soil_temperature_0cm"), 0),
        "soil_moisture_m3m3": _at(hourly.get("soil_moisture_0_to_1cm"), 0),
        "weather_codes": [code for code in codes[:24] if code is not None],
        "soil_note": (
            "Soil temperature and moisture here are Open-Meteo model values, "
            "not readings from a calibrated field sensor."
        ),
    }
    day_count = len(daily.get("time") or [])
    days = []
    for index in range(day_count):
        sunshine_seconds = _at(daily.get("sunshine_duration"), index)
        days.append(
            {
                "date": _at(daily.get("time"), index),
                "temperature_max_c": _at(daily.get("temperature_2m_max"), index),
                "temperature_min_c": _at(daily.get("temperature_2m_min"), index),
                "precipitation_mm": _at(daily.get("precipitation_sum"), index),
                "precipitation_probability_pct": _at(daily.get("precipitation_probability_max"), index),
                "wind_speed_max_kmh": _at(daily.get("wind_speed_10m_max"), index),
                "wind_gusts_max_kmh": _at(daily.get("wind_gusts_10m_max"), index),
                "et0_mm": _at(_series(daily, "et0_fao_evapotranspiration", "et0_fao"), index),
                "sunshine_hours": None
                if sunshine_seconds is None
                else round(float(sunshine_seconds) / 3600, 2),
                "shortwave_radiation_mj": _at(daily.get("shortwave_radiation_sum"), index),
                "weather_code": _at(daily.get("weather_code"), index),
            }
        )
    return {
        "timezone": payload.get("timezone") or "UTC",
        "current": current,
        "next_24h": next_24h,
        "daily": days,
        "forecast_hours": 24,
        "forecast_days": 7,
        "provider": "open-meteo",
        "attribution": "Weather data by Open-Meteo (https://open-meteo.com/)",
    }


def _min(values: list | None, count: int) -> float | None:
    if not values:
        return None
    selected = [value for value in values[:count] if isinstance(value, (int, float))]
    if not selected:
        return None
    return round(min(selected), 2)


def same_day_last_year(today: date) -> date:
    try:
        return today.replace(year=today.year - 1)
    except ValueError:
        return date(today.year - 1, 2, 28)


def local_today(timezone_name: str) -> date:
    try:
        return datetime.now(ZoneInfo(timezone_name)).date()
    except Exception:
        return datetime.now(ZoneInfo("UTC")).date()


def normalize_archive(payload: dict, comparison_date: date) -> dict:
    daily = payload.get("daily") or {}
    return {
        "comparison_date": comparison_date.isoformat(),
        "temperature_max_c": _at(daily.get("temperature_2m_max"), 0),
        "temperature_min_c": _at(daily.get("temperature_2m_min"), 0),
        "precipitation_mm": _at(daily.get("precipitation_sum"), 0),
        "note": "Comparison uses the Open-Meteo archive for the same calendar date one year earlier.",
    }


def historical_window(timezone_name: str) -> date:
    return same_day_last_year(local_today(timezone_name))
