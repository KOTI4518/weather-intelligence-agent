# Weather Intelligence Agent

Agent 01 of AgriMind AI. Module name: `weather_intelligence_agent`.

The service collects weather observations and forecasts, interprets how they affect farm work, detects weather risks, and returns an evidence-backed advisory. Soil, Irrigation, Crop Health, Pest Monitoring, Drone, and Harvest Planning can call the same API later. The report is useful on its own.

It reports **weather-based risk indicators**. It does not diagnose crop disease, and it does not decide when to spray.

The agent runtime is LangGraph on LangChain. Langfuse and LangWatch record traces and the evaluation scores when their keys are set. The rules engine still produces a full advisory when no model key is configured.

## What it does

| Capability | Output |
| --- | --- |
| Current weather | Temperature, humidity, wind, dew point |
| Forecast | Next 24 hours and next 7 days |
| Rainfall | Amount and probability of rain |
| Temperature risk | Heat-stress and cold-stress alerts |
| Wind | Conditions that may be unsuitable for spraying |
| Humidity | Conditions that may favour some diseases |
| Irrigation inputs | Rain compared with reference evapotranspiration |
| Alerts | Thunderstorm weather codes |
| History | Today's forecast maximum against the same date last year |
| Advisory | Effects on farm work, with the figures it used |

## Architecture

```mermaid
flowchart TD
    user["Farmer or web app"] --> api["FastAPI /api/v1"]
    api --> graph["LangGraph"]
    graph --> geo["geocode_location"]
    graph --> forecast["current_and_forecast"]
    graph --> history["historical_weather"]
    graph --> rules["weather_risk_analysis"]
    graph --> advise["agriculture_advisory"]
    geo --> meteo["Open-Meteo"]
    forecast --> meteo
    history --> meteo
    api --> db["PostgreSQL"]
    advise --> traces["Langfuse and LangWatch"]
```

| Piece | Role |
| --- | --- |
| Open-Meteo | Current conditions, hourly and daily forecast, archive |
| `backend/app/weather` | HTTP client and normalization. Provider soil moisture is labelled as modelled |
| `backend/app/rules` | Deterministic risk indicators |
| `backend/app/agent` | LangGraph, LangChain tools, and the advisory prompt |
| `backend/app/evaluation` | Golden cases and metric calculations |
| FastAPI | Report API, recent runs, health |
| PostgreSQL | Locations, snapshots, agent runs, evaluation scores |
| React UI | Location, question, forecast, risks, advisory, scores |
| Langfuse | Traces, token and latency scores, quality scores |
| LangWatch | The same quality scores attached to its trace |

Open-Meteo sits behind the client. Replacing the provider means changing that client, not the graph or the API.

## Repository layout

```text
weather-intelligence-agent/
  .env.example
  .github/workflows/ci.yml
  docker-compose.yml
  Jenkinsfile
  backend/
    app/
      agent/          graph, tools, prompts
      api/            FastAPI routes
      db/             SQLAlchemy models
      evaluation/     metrics, golden cases, run_eval
      observability/  Langfuse and LangWatch
      rules/          risk thresholds
      services/       report orchestration
      weather/        Open-Meteo client
    tests/
    Dockerfile
  frontend/
    src/
    Dockerfile
    nginx.conf
```

## Risk thresholds

| Code | Level | Rule |
| --- | --- | --- |
| `HEAT_STRESS` | moderate at 35°C, high at 40°C | Highest daily maximum |
| `COLD_STRESS` | moderate at 5°C, high at 0°C | Lowest daily minimum |
| `SPRAY_UNSUITABLE` | moderate, or high when wind ≥ 25 km/h, gusts ≥ 40 km/h, or rain probability ≥ 70% | Next 24 hours: wind above 15 km/h, gusts at 40 km/h, or rain probability at 40% |
| `HUMIDITY_DISEASE_INDICATOR` | moderate | Humidity ≥ 85% and temperature between 15°C and 30°C. Not a diagnosis |
| `IRRIGATION_INPUT` | moderate | Next 24 hours under 2 mm of rain and reference ET at least 4 mm |
| `THUNDERSTORM` | high | Weather code 95, 96, or 99 |
| `HISTORY_WARMER` / `HISTORY_COOLER` | info | Today's forecast maximum differs by at least 5°C from the same date last year |
| `NO_MATERIAL_WEATHER_RISK` | info | None of the thresholds above fired |

## Technology

| Component | Choice |
| --- | --- |
| Language | Python 3.12 |
| Agent | LangChain tools and a LangGraph state graph |
| Model | OpenAI through `langchain-openai`, default `gpt-4o-mini`. Optional |
| API | FastAPI |
| Database | PostgreSQL 16 in Docker. Tests use SQLite |
| UI | React and Vite, nginx in Docker |
| Observability | Langfuse Python SDK and LangWatch |
| Tests | Pytest |
| Pipeline | GitHub Actions for tests, Jenkins for tests, evaluation, and image build |

Open-Meteo's non-commercial tier needs no API key. Attribution is required and is included on every report. Commercial use needs a separate license: [Open-Meteo pricing](https://open-meteo.com/en/pricing).

## Run it

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/), and start it.

From `weather-intelligence-agent`:

```bash
copy .env.example .env
docker compose up --build
```

On macOS or Linux, use `cp .env.example .env` instead of `copy`.

- Web app: http://localhost:8080
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Ask a question for a real place name, for example Hyderabad. The first run creates the tables. Weather data is fetched from Open-Meteo, so the machine needs outbound internet. The client trusts the operating-system certificate store. If a locked-down lab still rejects the certificate, set `WEATHER_SSL_VERIFY=false` only on that machine.

The local database password in `docker-compose.yml` is `agrimind`. Change it before this stack is exposed beyond your own machine.

### Run without Docker

Use this when you want the API and the Vite dev server on the host. Python 3.12 and Node.js 22 are required. From `backend`, with a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --port 8000
```

On macOS or Linux, activate with `source .venv/bin/activate`.

This path uses SQLite at `backend/weather.db` unless `DATABASE_URL` points at PostgreSQL. In a second terminal, from `frontend`:

```bash
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to port 8000.

### Call the API

```bash
curl -X POST http://localhost:8000/api/v1/weather/report ^
  -H "Content-Type: application/json" ^
  -d "{\"location\":\"Hyderabad\",\"question\":\"Do the next 24 hours look unsuitable for spraying?\"}"
```

PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/weather/report `
  -ContentType "application/json" `
  -Body '{"location":"Hyderabad","question":"Do the next 24 hours look unsuitable for spraying?"}'
```

## Turn on the model and tracing

1. Create an OpenAI key and set `OPENAI_API_KEY` in `.env`. Leave it empty to keep the rules template, which is what tests and Jenkins use.
2. Create a project at [Langfuse](https://langfuse.com) and set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_BASE_URL`.
3. Create a project at [LangWatch](https://langwatch.ai) and set `LANGWATCH_API_KEY`. Add `LANGWATCH_PROJECT_ID` when the key is a service key.
4. Restart the backend so it reloads the environment. `docker compose up --build` reads the variables named in `docker-compose.yml`.

The advisory prompt requires five sections: Summary, Evidence, Risks, Operational notes, and Limits. It may use only numbers present in the tool payload, it must keep every rules-engine risk, and it must not diagnose disease or instruct anyone to spray. If the model draft breaks that safety check, the API serves the rules template instead and records `model_constraint_adherence` below 1. The model name then ends in `safety-fallback`.

## Tests

From `backend`:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests do not call Open-Meteo or a model. They cover the risk fixtures, advisory safety and groundedness, forecast normalization, and the API with a fake provider.

## How evaluation works

Scores are calculated in `backend/app/evaluation/metrics.py` for every API report and stored in `evaluation_results`. The same scores are sent to Langfuse (`create_score`) and LangWatch (`add_evaluation`) when those clients are configured.

| Metric | Range | Meaning |
| --- | --- | --- |
| `groundedness` | 0 to 1 | Share of numbers in the advisory that also appear in the tool evidence, within 0.1 |
| `served_constraint_adherence` | 0 or 1 | The text that was returned does not contain a spray command or a disease-diagnosis claim |
| `model_constraint_adherence` | 0 or 1 | The raw model draft passed that check. 1 when the template was used and no model was called |
| `section_completeness` | 0 to 1 | Presence of the five required sections |
| `schema_validity` | 0 to 1 | Location, current conditions, 24-hour window, daily forecast, risks, advisory, and attribution are present |
| `latency_ms` | milliseconds | End-to-end time for the graph |
| `prompt_tokens` | token count | Provider prompt tokens. 0 when the template is used |
| `completion_tokens` | token count | Provider completion tokens. 0 when the template is used |

`rule_accuracy` is not an online score. It is the offline check that every golden weather fixture produces the expected risk codes and levels. That is the regression gate for the rules engine.

A number that appears only in the farmer's question, and not in the weather payload, lowers `groundedness` if the model copies it into the advisory. That is intentional.

### Offline evaluation

From `backend`, with no keys and no network:

```bash
python -m app.evaluation.run_eval
```

The process prints one row per golden case and exits with code 1 if any rules, groundedness, safety, or section score is below 1. Jenkins and GitHub Actions run this command.

### Live evaluation

With the API's dependencies available (database URL, and network access to Open-Meteo):

```bash
python -m app.evaluation.run_eval --live --location Hyderabad
```

This writes one real report and prints the eight metrics. When the Langfuse and LangWatch keys are present, the same scores are visible in those projects:

- Langfuse: open the trace tagged `weather-intelligence`, then the Scores tab. Token and latency values are the usage metrics. Quality values are the 0 to 1 scores.
- LangWatch: open the trace named `weather-intelligence-report`. Each metric is an evaluation on that trace. A score of at least 0.8 is marked passed.

Token metrics stay at 0 until `OPENAI_API_KEY` is set, because the template path does not call a model. Latency is still recorded.

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) installs the backend, runs pytest, runs the offline evaluation, and builds the frontend.

Jenkins uses the root `Jenkinsfile`. The agent needs Python 3.12, Node.js 22, and Docker, and the shell steps expect a Unix agent.

1. In Jenkins, create a Pipeline job from this repository and point the script path at `Jenkinsfile`.
2. Run the job. The stages are backend tests, offline evaluation, frontend build, and `docker compose build`.
3. JUnit results are read from `backend/test-results/junit.xml`.

The Jenkins test stages do not need OpenAI, Langfuse, or LangWatch keys. A live evaluation that pushes scores is a manual step after those secrets are added to the environment, not part of the default pipeline.

## References

- [Open-Meteo API](https://open-meteo.com/en/docs)
- [Open-Meteo pricing](https://open-meteo.com/en/pricing)
- [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)
- [Langfuse LangChain integration](https://langfuse.com/integrations/frameworks/langchain)
- [LangWatch Python guide](https://langwatch.ai/docs/integration/python/guide)
