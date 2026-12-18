import httpx

from app.weather.client import OpenMeteoClient, normalize_forecast, set_client


def _forecast_payload() -> dict:
    hours = [f"2026-12-19T{hour:02d}:00" for hour in range(24)]
    days = [f"2026-12-{19 + offset}" for offset in range(7)]
    return {
        "timezone": "Asia/Kolkata",
        "current": {
            "time": hours[0],
            "temperature_2m": 24.2,
            "relative_humidity_2m": 60,
            "apparent_temperature": 25.0,
            "dew_point_2m": 15.0,
            "precipitation": 0,
            "weather_code": 2,
            "wind_speed_10m": 9,
            "wind_direction_10m": 120,
            "wind_gusts_10m": 14,
        },
        "hourly": {
            "time": hours,
            "temperature_2m": [24] * 24,
            "relative_humidity_2m": [60] * 24,
            "dew_point_2m": [15] * 24,
            "precipitation_probability": [10] * 24,
            "precipitation": [0.1] * 24,
            "rain": [0.1] * 24,
            "showers": [0] * 24,
            "weather_code": [2] * 24,
            "wind_speed_10m": [9] * 24,
            "wind_direction_10m": [120] * 24,
            "wind_gusts_10m": [14] * 24,
            "shortwave_radiation": [400] * 24,
            "et0_fao": [0.1] * 24,
            "soil_temperature_0cm": [22] * 24,
            "soil_moisture_0_to_1cm": [0.2] * 24,
        },
        "daily": {
            "time": days,
            "temperature_2m_max": [30] * 7,
            "temperature_2m_min": [20] * 7,
            "precipitation_sum": [1] * 7,
            "precipitation_probability_max": [10] * 7,
            "wind_speed_10m_max": [12] * 7,
            "wind_gusts_10m_max": [18] * 7,
            "et0_fao": [3] * 7,
            "sunshine_duration": [36000] * 7,
            "shortwave_radiation_sum": [18] * 7,
            "weather_code": [2] * 7,
        },
    }


def test_normalize_forecast_converts_units_and_limits_the_window():
    evidence = normalize_forecast(_forecast_payload())
    assert evidence["timezone"] == "Asia/Kolkata"
    assert evidence["current"]["temperature_c"] == 24.2
    assert evidence["next_24h"]["precipitation_mm"] == 2.4
    assert evidence["next_24h"]["et0_mm"] == 2.4
    assert evidence["daily"][0]["sunshine_hours"] == 10
    assert len(evidence["daily"]) == 7
    assert "calibrated field sensor" in evidence["next_24h"]["soil_note"]


def test_client_uses_injected_transport():
    def handler(request: httpx.Request) -> httpx.Response:
        if "search" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Hyderabad",
                            "admin1": "Telangana",
                            "country": "India",
                            "timezone": "Asia/Kolkata",
                            "latitude": 17.38,
                            "longitude": 78.48,
                        }
                    ]
                },
            )
        return httpx.Response(200, json=_forecast_payload())

    client = OpenMeteoClient(httpx.Client(transport=httpx.MockTransport(handler)))
    place = client.geocode("Hyderabad")
    assert place["country"] == "India"
    forecast = normalize_forecast(client.forecast(place["latitude"], place["longitude"]))
    assert forecast["current"]["wind_speed_kmh"] == 9
    set_client(None)
