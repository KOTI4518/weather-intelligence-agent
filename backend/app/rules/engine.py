"""Deterministic weather-risk indicators.

Thresholds are explicit so a reviewer can challenge them. They are planning
signals, not disease diagnoses and not spray commands.
"""

HEAT_MODERATE_C = 35.0
HEAT_HIGH_C = 40.0
COLD_MODERATE_C = 5.0
COLD_HIGH_C = 0.0
SPRAY_WIND_KMH = 15.0
SPRAY_WIND_HIGH_KMH = 25.0
SPRAY_GUST_KMH = 40.0
SPRAY_RAIN_PROBABILITY = 40.0
SPRAY_RAIN_PROBABILITY_HIGH = 70.0
HUMIDITY_INDICATOR_PCT = 85.0
HUMIDITY_TEMP_LOW_C = 15.0
HUMIDITY_TEMP_HIGH_C = 30.0
IRRIGATION_PRECIP_MM = 2.0
IRRIGATION_ET0_MM = 4.0
HISTORY_TEMP_DELTA_C = 5.0
THUNDER_CODES = {95, 96, 99}


def _number(value) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _risk(code: str, level: str, title: str, evidence: str, limit: str) -> dict:
    return {
        "code": code,
        "level": level,
        "title": title,
        "evidence": evidence,
        "limit": limit,
    }


def analyze_risks(evidence: dict) -> list[dict]:
    current = evidence.get("current") or {}
    window = evidence.get("next_24h") or {}
    daily = evidence.get("daily") or []
    historical = evidence.get("historical") or {}
    risks: list[dict] = []

    maxima = [_number(day.get("temperature_max_c")) for day in daily]
    minima = [_number(day.get("temperature_min_c")) for day in daily]
    maxima = [value for value in maxima if value is not None]
    minima = [value for value in minima if value is not None]
    hottest = max(maxima) if maxima else _number(current.get("temperature_c"))
    coldest = min(minima) if minima else _number(current.get("temperature_c"))

    if hottest is not None and hottest >= HEAT_MODERATE_C:
        level = "high" if hottest >= HEAT_HIGH_C else "moderate"
        risks.append(
            _risk(
                "HEAT_STRESS",
                level,
                "Heat stress",
                f"Highest forecast temperature is {hottest:g} C.",
                "This flags heat exposure. It does not prescribe irrigation timing or crop treatment.",
            )
        )
    if coldest is not None and coldest <= COLD_MODERATE_C:
        level = "high" if coldest <= COLD_HIGH_C else "moderate"
        risks.append(
            _risk(
                "COLD_STRESS",
                level,
                "Cold stress",
                f"Lowest forecast temperature is {coldest:g} C.",
                "This flags cold exposure. Confirm frost on site before changing field work.",
            )
        )

    wind = _number(window.get("max_wind_kmh"))
    if wind is None:
        wind = _number(current.get("wind_speed_kmh"))
    gust = _number(window.get("max_gusts_kmh"))
    if gust is None:
        gust = _number(current.get("wind_gusts_kmh"))
    rain_probability = _number(window.get("max_precipitation_probability_pct"))
    spray_reasons = []
    if wind is not None and wind > SPRAY_WIND_KMH:
        spray_reasons.append(f"wind {wind:g} km/h")
    if gust is not None and gust >= SPRAY_GUST_KMH:
        spray_reasons.append(f"gusts {gust:g} km/h")
    if rain_probability is not None and rain_probability >= SPRAY_RAIN_PROBABILITY:
        spray_reasons.append(f"rain probability {rain_probability:g}%")
    if spray_reasons:
        high = any(
            [
                wind is not None and wind >= SPRAY_WIND_HIGH_KMH,
                gust is not None and gust >= SPRAY_GUST_KMH,
                rain_probability is not None and rain_probability >= SPRAY_RAIN_PROBABILITY_HIGH,
            ]
        )
        risks.append(
            _risk(
                "SPRAY_UNSUITABLE",
                "high" if high else "moderate",
                "Spraying conditions look unsuitable",
                "Next 24 hours include " + ", ".join(spray_reasons) + ".",
                "This is not a decision to spray or not to spray. The operator decides using the label and field conditions.",
            )
        )

    humidity = _number(current.get("relative_humidity_pct"))
    temperature = _number(current.get("temperature_c"))
    if (
        humidity is not None
        and temperature is not None
        and humidity >= HUMIDITY_INDICATOR_PCT
        and HUMIDITY_TEMP_LOW_C <= temperature <= HUMIDITY_TEMP_HIGH_C
    ):
        risks.append(
            _risk(
                "HUMIDITY_DISEASE_INDICATOR",
                "moderate",
                "Humidity may favour some diseases",
                f"Relative humidity is {humidity:g}% at {temperature:g} C.",
                "This is a weather-risk indicator, not a disease diagnosis.",
            )
        )

    precip = _number(window.get("precipitation_mm"))
    et0 = _number(window.get("et0_mm"))
    if precip is not None and precip < IRRIGATION_PRECIP_MM and et0 is not None and et0 >= IRRIGATION_ET0_MM:
        risks.append(
            _risk(
                "IRRIGATION_INPUT",
                "moderate",
                "Limited rain against reference evapotranspiration",
                f"Next 24 hours show {precip:g} mm of precipitation and {et0:g} mm reference ET.",
                "Use this with a calibrated soil-moisture sensor before irrigating. Modelled soil moisture is not that sensor.",
            )
        )

    codes = set()
    if current.get("weather_code") is not None:
        codes.add(int(current["weather_code"]))
    for code in window.get("weather_codes") or []:
        if code is not None:
            codes.add(int(code))
    for day in daily:
        if day.get("weather_code") is not None:
            codes.add(int(day["weather_code"]))
    if codes & THUNDER_CODES:
        risks.append(
            _risk(
                "THUNDERSTORM",
                "high",
                "Thunderstorm indicated",
                f"Weather codes include {sorted(codes & THUNDER_CODES)}.",
                "Pause exposed field work while thunderstorm codes are present.",
            )
        )

    today_max = _number(daily[0].get("temperature_max_c")) if daily else None
    past_max = _number(historical.get("temperature_max_c"))
    if today_max is not None and past_max is not None:
        delta = today_max - past_max
        if delta >= HISTORY_TEMP_DELTA_C:
            risks.append(
                _risk(
                    "HISTORY_WARMER",
                    "info",
                    "Warmer than the same date last year",
                    f"Today's forecast maximum is {today_max:g} C versus {past_max:g} C on {historical.get('comparison_date')}.",
                    "A one-year comparison is context, not a climate normal.",
                )
            )
        elif delta <= -HISTORY_TEMP_DELTA_C:
            risks.append(
                _risk(
                    "HISTORY_COOLER",
                    "info",
                    "Cooler than the same date last year",
                    f"Today's forecast maximum is {today_max:g} C versus {past_max:g} C on {historical.get('comparison_date')}.",
                    "A one-year comparison is context, not a climate normal.",
                )
            )

    if not risks:
        risks.append(
            _risk(
                "NO_MATERIAL_WEATHER_RISK",
                "info",
                "No material weather risk from these thresholds",
                "Current, 24-hour, and 7-day values sit inside the configured planning thresholds.",
                "Absence of a flag is not a guarantee of field safety.",
            )
        )
    return risks
