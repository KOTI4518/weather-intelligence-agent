# Weather Intelligence Agent

Agent 01 of AgriMind AI. Module name: `weather_intelligence_agent`.

This module collects weather observations and forecasts, interprets how they affect farm work, detects weather risks, and returns evidence-backed recommendations. It is a standalone service. Soil, Irrigation, Crop Health, Pest Monitoring, Drone, and Harvest Planning will later use its outputs, but the weather agent is useful before those agents exist.

It reports **weather-based risk indicators**. It does not diagnose crop disease, and it does not decide when to spray.

## What it does

| Capability | Output |
| --- | --- |
| Current weather | Temperature, humidity, and wind at the location now |
| Forecast | Conditions for the next 24 hours and the next 7 days |
| Rainfall | Expected rainfall and probability of rain |
| Temperature risk | Heat-stress and cold-stress alerts |
| Wind | Conditions that may be unsuitable for spraying |
| Humidity | Conditions that may raise certain disease risks |
| Irrigation inputs | Weather context for irrigation planning |
| Alerts | Unusual or potentially hazardous conditions |
| History | Today’s weather compared with past observations |
| Advisory | Possible effects on crops and farm operations, with the weather evidence behind each point |

## Architecture

Google ADK handles the question and chooses tools. Python validates and normalizes provider data, stores history, and applies agricultural rules. FastAPI exposes the result to farmers, applications, and other agents. PostgreSQL holds the weather history.

```mermaid
flowchart TD
    user["Farmer or application"] --> api["FastAPI"]
    api --> agent["Weather Intelligence Agent"]

    agent --> current["Current weather"]
    agent --> forecast["Forecast"]
    agent --> history["Historical weather"]
    agent --> risk["Weather risk analysis"]
    agent --> advisory["Agriculture advisory"]

    current --> normalize["Validate and normalize"]
    forecast --> normalize
    history --> normalize

    normalize --> provider["Weather API provider"]
    normalize --> db["PostgreSQL"]

    risk --> rules["Python weather rules"]
    advisory --> rules

    normalize --> report["Structured weather report"]
    rules --> report
```

| Layer | Responsibility |
| --- | --- |
| Weather API provider | Supplies observations and forecasts |
| Python service | Validates, normalizes, and stores weather data |
| Rules engine | Calculates weather-related agricultural risks from normalized data |
| ADK agent | Understands the question, selects tools, and explains the result |
| FastAPI | Exposes the same functionality to other agents and applications |

The provider is behind the Python service. Replacing Open-Meteo later does not require rewriting the agent, the rules, or the API contract.

## Technology

First version:

| Component | Choice | Role |
| --- | --- | --- |
| Weather provider | [Open-Meteo](https://open-meteo.com/) | Current conditions, hourly and daily forecast, historical weather |
| Language | Python 3.12 | Ingestion, normalization, and rules |
| Agent framework | [Google ADK](https://google.github.io/adk-docs/) | Reasoning and tool calling |
| API | FastAPI | REST surface for apps and other agents |
| Database | PostgreSQL | Persisted observations and forecasts |
| Models | Pydantic | Validate provider responses and API contracts |
| HTTP | HTTPX | Calls to the weather provider |
| Dashboards | Grafana | Weather visualization |
| Tests | Pytest | Unit and integration tests |

Open-Meteo is the starting provider because one API covers current conditions, hourly and daily forecasts, and history. The non-commercial tier needs no API key. Open-Meteo documents a limit of 10,000 calls per day for that tier, and attribution is required. Commercial deployment needs a separate license review: [Open-Meteo pricing](https://open-meteo.com/en/pricing).

Build in this order:

1. Provider client, response validation, and PostgreSQL storage for current conditions.
2. Hourly and daily forecast retrieval, using the same normalization path.
3. Risk rules and the advisory that cites those rules.
4. Google ADK tools and the FastAPI surface over the same service.

## Weather variables

| Category | Parameters | Farm use |
| --- | --- | --- |
| Temperature | Current, minimum, maximum, apparent | Heat and cold stress |
| Humidity | Relative humidity, dew point | Disease-risk indicators |
| Rainfall | Rain, showers, precipitation probability | Irrigation planning |
| Wind | Speed, direction, gusts | Spraying and drone suitability |
| Solar | Shortwave radiation, sunshine duration | Crop growth and evapotranspiration estimates |
| Evapotranspiration | Reference ET (ET₀) | Crop water planning |
| Soil | Modelled soil temperature and moisture | Extra environmental context |
| Alerts | Thunderstorm and other hazards when the provider supplies them | Operational safety |

Field sensor readings stay separate from modelled provider values. Modelled soil moisture is context for this agent. It is not a substitute for a calibrated soil-moisture sensor, and a humidity risk indicator is not a disease diagnosis.

## References

- [Open-Meteo API documentation](https://open-meteo.com/en/docs)
- [Open-Meteo pricing and commercial use](https://open-meteo.com/en/pricing)
- [Google ADK tools](https://google.github.io/adk-docs/tools/)
