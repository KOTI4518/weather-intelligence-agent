import httpx

from app.weather.client import OpenMeteoClient, set_client


FORECAST_DAYS = [f"2026-12-{19 + offset}" for offset in range(7)]


def _install(handler) -> None:
    set_client(OpenMeteoClient(httpx.Client(transport=httpx.MockTransport(handler))))


def _quiet_forecast(weather_code: int = 2, wind: float = 9) -> dict:
    hours = [f"2026-12-19T{hour:02d}:00" for hour in range(24)]
    return {
        "timezone": "Asia/Kolkata",
        "current": {
            "time": hours[0],
            "temperature_2m": 26,
            "relative_humidity_2m": 50,
            "apparent_temperature": 27,
            "dew_point_2m": 14,
            "precipitation": 0,
            "weather_code": weather_code,
            "wind_speed_10m": wind,
            "wind_direction_10m": 90,
            "wind_gusts_10m": 12,
        },
        "hourly": {
            "time": hours,
            "temperature_2m": [26] * 24,
            "relative_humidity_2m": [50] * 24,
            "dew_point_2m": [14] * 24,
            "precipitation_probability": [5] * 24,
            "precipitation": [0.2] * 24,
            "rain": [0.2] * 24,
            "showers": [0] * 24,
            "weather_code": [weather_code] * 24,
            "wind_speed_10m": [wind] * 24,
            "wind_direction_10m": [90] * 24,
            "wind_gusts_10m": [12] * 24,
            "shortwave_radiation": [300] * 24,
            "et0_fao": [0.05] * 24,
            "soil_temperature_0cm": [24] * 24,
            "soil_moisture_0_to_1cm": [0.21] * 24,
        },
        "daily": {
            "time": FORECAST_DAYS,
            "temperature_2m_max": [31] * 7,
            "temperature_2m_min": [21] * 7,
            "precipitation_sum": [2] * 7,
            "precipitation_probability_max": [5] * 7,
            "wind_speed_10m_max": [wind] * 7,
            "wind_gusts_10m_max": [12] * 7,
            "et0_fao": [2] * 7,
            "sunshine_duration": [28800] * 7,
            "shortwave_radiation_sum": [16] * 7,
            "weather_code": [weather_code] * 7,
        },
    }


def test_report_persists_run_and_metrics(client):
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
                            "latitude": 17.385,
                            "longitude": 78.4867,
                        }
                    ]
                },
            )
        if "archive-api" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "daily": {
                        "time": ["2025-12-19"],
                        "temperature_2m_max": [30],
                        "temperature_2m_min": [18],
                        "precipitation_sum": [0],
                    }
                },
            )
        return httpx.Response(200, json=_quiet_forecast())

    _install(handler)
    response = client.post(
        "/api/v1/weather/report",
        json={"location": "Hyderabad", "question": "Is the week quiet enough for field work?"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["location"]["name"] == "Hyderabad"
    assert body["model_name"] == "rules-template"
    assert "geocode_location" in body["tools_used"]
    assert "weather_risk_analysis" in body["tools_used"]
    assert "agriculture_advisory" in body["tools_used"]
    names = {item["name"] for item in body["evaluation"]}
    assert {"groundedness", "served_constraint_adherence", "section_completeness", "latency_ms"} <= names
    assert body["prompt_tokens"] == 0
    assert "not a disease diagnosis" in body["advisory"].lower() or "not a spray instruction" in body["advisory"].lower()

    runs = client.get("/api/v1/runs")
    assert runs.status_code == 200
    assert runs.json()[0]["id"] == body["id"]
    set_client(None)


def test_unknown_location_is_404(client):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"results": []})

    _install(handler)
    response = client.post("/api/v1/weather/report", json={"location": "Nowhereville"})
    assert response.status_code == 404
    set_client(None)


def test_provider_failure_is_502(client):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": True})

    _install(handler)
    response = client.post("/api/v1/weather/report", json={"location": "Hyderabad"})
    assert response.status_code == 502
    set_client(None)


def test_health(client):
    assert client.get("/api/v1/health").json()["status"] == "ok"
