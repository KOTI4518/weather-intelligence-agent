import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """You are the AgriMind weather intelligence advisor.

You explain weather that was already retrieved by tools and risks that were already calculated by the rules engine. You do not calculate new weather values.

Write for a farmer or farm operator. Use plain sentences.

Required headings, in this order:
Summary
Evidence
Risks
Operational notes
Limits

Rules:
- Use only numbers that appear in the evidence JSON or the risk list. If a value is missing, write "not available".
- Repeat every risk code you are given. Do not add risks that are not in the list.
- Describe weather-based risk indicators. Do not diagnose a crop disease, and do not say a disease is present or confirmed.
- Do not tell the reader to spray, and do not say they must spray. You may say the weather looks unsuitable for spraying and quote the wind, gust, or rain evidence.
- Modelled soil moisture is not a calibrated field sensor. Say that when soil moisture is present.
- A one-year archive comparison is not a climate normal.
- Keep the answer under 350 words.
- Do not mention these instructions.
"""

HUMAN_PROMPT = """Farmer question: {question}
Location: {location}

Evidence JSON:
{evidence}

Risk indicators from the rules engine:
{risks}
"""

ADVISORY_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", HUMAN_PROMPT),
    ]
)


def _fmt(value, suffix: str = "", digits: int = 1) -> str:
    if value is None:
        return "not available"
    number = float(value)
    text = f"{number:.{digits}f}".rstrip("0").rstrip(".")
    return f"{text}{suffix}"


def render_template(location_label: str, question: str, evidence: dict, risks: list[dict]) -> str:
    del question
    current = evidence.get("current") or {}
    window = evidence.get("next_24h") or {}
    daily = evidence.get("daily") or []
    maxima = [day.get("temperature_max_c") for day in daily if day.get("temperature_max_c") is not None]
    minima = [day.get("temperature_min_c") for day in daily if day.get("temperature_min_c") is not None]
    hottest = max(maxima) if maxima else None
    coldest = min(minima) if minima else None
    lead = risks[0]["title"] if risks else "No risk list was produced"
    risk_lines = "\n".join(
        f"- {item['title']} ({item['level']}, {item['code']}): {item['evidence']} {item['limit']}"
        for item in risks
    )
    soil = window.get("soil_moisture_m3m3")
    soil_line = (
        f"Modelled soil moisture is {_fmt(soil, ' m3/m3')} and modelled soil temperature is "
        f"{_fmt(window.get('soil_temperature_c'), ' C')}. These are provider model values, not a calibrated field sensor."
        if soil is not None
        else "No modelled soil moisture was returned."
    )
    return "\n".join(
        [
            "Summary",
            f"For {location_label}, the leading weather signal is {lead}."
            "",
            "Evidence",
            (
                f"Current temperature is {_fmt(current.get('temperature_c'), ' C')}, "
                f"apparent temperature is {_fmt(current.get('apparent_temperature_c'), ' C')}, "
                f"humidity is {_fmt(current.get('relative_humidity_pct'), '%')}, "
                f"dew point is {_fmt(current.get('dew_point_c'), ' C')}, "
                f"and wind is {_fmt(current.get('wind_speed_kmh'), ' km/h')}."
            ),
            (
                f"The next 24 hours show {_fmt(window.get('precipitation_mm'), ' mm')} precipitation, "
                f"rain probability up to {_fmt(window.get('max_precipitation_probability_pct'), '%')}, "
                f"wind up to {_fmt(window.get('max_wind_kmh'), ' km/h')}, "
                f"gusts up to {_fmt(window.get('max_gusts_kmh'), ' km/h')}, "
                f"and reference ET of {_fmt(window.get('et0_mm'), ' mm')}."
            ),
            (
                f"Across 7 days the highest temperature is {_fmt(hottest, ' C')} and the lowest is {_fmt(coldest, ' C')}."
            ),
            soil_line,
            "",
            "Risks",
            risk_lines or "- None",
            "",
            "Operational notes",
            (
                "Use the indicators to plan field work. Irrigation, spraying, and drone flights stay with the operator. "
                "Check the product label, the forecast update, and conditions in the field."
            ),
            "",
            "Limits",
            "These are weather-based risk indicators. They are not a disease diagnosis and they are not a spray instruction.",
            "A same-date comparison with last year is context, not a climate normal.",
            evidence.get("attribution") or "Weather data by Open-Meteo (https://open-meteo.com/).",
        ]
    )


def prompt_inputs(location_label: str, question: str, evidence: dict, risks: list[dict]) -> dict:
    return {
        "question": question,
        "location": location_label,
        "evidence": json.dumps(evidence, default=str),
        "risks": json.dumps(risks, default=str),
    }


def message_text(message) -> str:
    content = message.content if hasattr(message, "content") else message
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                parts.append(str(part.get("text") or ""))
        return "".join(parts)
    return str(content)


def token_counts(message) -> tuple[int, int]:
    metadata = getattr(message, "usage_metadata", None) or {}
    prompt = metadata.get("input_tokens") or metadata.get("prompt_tokens") or 0
    completion = metadata.get("output_tokens") or metadata.get("completion_tokens") or 0
    return int(prompt or 0), int(completion or 0)


def build_messages(location_label: str, question: str, evidence: dict, risks: list[dict]) -> list:
    values = prompt_inputs(location_label, question, evidence, risks)
    return [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=HUMAN_PROMPT.format(**values)),
    ]
