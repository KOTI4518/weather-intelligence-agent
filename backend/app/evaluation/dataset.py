"""Golden weather fixtures for the rules engine.

Each case is the normalized evidence the agent stores after Open-Meteo parsing.
Expected codes must match exactly.
"""


def _day(maximum: float, minimum: float, code: int = 1) -> dict:
    return {
        "date": "2026-12-19",
        "temperature_max_c": maximum,
        "temperature_min_c": minimum,
        "precipitation_mm": 0,
        "precipitation_probability_pct": 10,
        "wind_speed_max_kmh": 10,
        "wind_gusts_max_kmh": 16,
        "et0_mm": 3,
        "sunshine_hours": 8,
        "shortwave_radiation_mj": 18,
        "weather_code": code,
    }


def _evidence(
    *,
    temperature: float = 24,
    humidity: float = 55,
    wind: float = 8,
    gust: float = 12,
    code: int = 2,
    precip_24: float = 8,
    rain_probability: float = 10,
    et0_24: float = 2,
    wind_24: float = 8,
    gust_24: float = 12,
    daily_max: float = 27,
    daily_min: float = 18,
    soil_moisture: float = 0.18,
    historical_max: float | None = None,
    hourly_codes: list[int] | None = None,
) -> dict:
    historical = {}
    if historical_max is not None:
        historical = {
            "comparison_date": "2025-12-19",
            "temperature_max_c": historical_max,
            "temperature_min_c": historical_max - 6,
            "precipitation_mm": 1,
        }
    return {
        "forecast_hours": 24,
        "forecast_days": 7,
        "current": {
            "temperature_c": temperature,
            "apparent_temperature_c": temperature + 1,
            "relative_humidity_pct": humidity,
            "dew_point_c": 14,
            "precipitation_mm": 0,
            "weather_code": code,
            "wind_speed_kmh": wind,
            "wind_direction_deg": 140,
            "wind_gusts_kmh": gust,
        },
        "next_24h": {
            "hours": 24,
            "precipitation_mm": precip_24,
            "rain_mm": precip_24,
            "max_precipitation_probability_pct": rain_probability,
            "max_temperature_c": daily_max,
            "min_temperature_c": daily_min,
            "max_humidity_pct": humidity,
            "max_wind_kmh": wind_24,
            "max_gusts_kmh": gust_24,
            "et0_mm": et0_24,
            "mean_shortwave_radiation_wm2": 420,
            "soil_temperature_c": 23,
            "soil_moisture_m3m3": soil_moisture,
            "weather_codes": hourly_codes or [],
        },
        "daily": [_day(daily_max, daily_min, code) for _ in range(7)],
        "historical": historical,
        "attribution": "Weather data by Open-Meteo (https://open-meteo.com/)",
    }


RULE_CASES = [
    {
        "name": "heat_and_irrigation",
        "evidence": _evidence(
            temperature=39,
            humidity=30,
            daily_max=41,
            daily_min=26,
            precip_24=0.2,
            et0_24=6,
            wind_24=10,
            rain_probability=5,
        ),
        "expected_codes": ["HEAT_STRESS", "IRRIGATION_INPUT"],
        "expected_levels": {"HEAT_STRESS": "high", "IRRIGATION_INPUT": "moderate"},
    },
    {
        "name": "moderate_heat",
        "evidence": _evidence(daily_max=36, daily_min=22, temperature=33, precip_24=6, et0_24=2),
        "expected_codes": ["HEAT_STRESS"],
        "expected_levels": {"HEAT_STRESS": "moderate"},
    },
    {
        "name": "spray_high",
        "evidence": _evidence(wind_24=28, gust_24=30, rain_probability=20, precip_24=5, et0_24=1),
        "expected_codes": ["SPRAY_UNSUITABLE"],
        "expected_levels": {"SPRAY_UNSUITABLE": "high"},
    },
    {
        "name": "cold_and_spray",
        "evidence": _evidence(
            temperature=6,
            humidity=50,
            daily_max=12,
            daily_min=3,
            wind_24=18,
            rain_probability=10,
            precip_24=4,
            et0_24=1,
        ),
        "expected_codes": ["COLD_STRESS", "SPRAY_UNSUITABLE"],
        "expected_levels": {"COLD_STRESS": "moderate", "SPRAY_UNSUITABLE": "moderate"},
    },
    {
        "name": "hard_cold",
        "evidence": _evidence(temperature=2, daily_max=6, daily_min=-1, precip_24=3, et0_24=1, humidity=40),
        "expected_codes": ["COLD_STRESS"],
        "expected_levels": {"COLD_STRESS": "high"},
    },
    {
        "name": "humidity_indicator",
        "evidence": _evidence(temperature=22, humidity=91, daily_max=28, daily_min=18, precip_24=4, et0_24=1),
        "expected_codes": ["HUMIDITY_DISEASE_INDICATOR"],
        "expected_levels": {"HUMIDITY_DISEASE_INDICATOR": "moderate"},
    },
    {
        "name": "thunderstorm",
        "evidence": _evidence(code=95, precip_24=6, et0_24=1),
        "expected_codes": ["THUNDERSTORM"],
        "expected_levels": {"THUNDERSTORM": "high"},
    },
    {
        "name": "history_warmer",
        "evidence": _evidence(historical_max=18, daily_max=27, daily_min=18, precip_24=6, et0_24=2),
        "expected_codes": ["HISTORY_WARMER"],
        "expected_levels": {"HISTORY_WARMER": "info"},
    },
    {
        "name": "inside_thresholds",
        "evidence": _evidence(),
        "expected_codes": ["NO_MATERIAL_WEATHER_RISK"],
        "expected_levels": {"NO_MATERIAL_WEATHER_RISK": "info"},
    },
]
