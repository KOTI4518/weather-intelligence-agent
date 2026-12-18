import re

REQUIRED_SECTIONS = ("Summary", "Evidence", "Risks", "Operational notes", "Limits")
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
SPRAY_COMMAND_RE = re.compile(r"\byou (should|must) spray\b|\bmust spray\b|\bspray immediately\b|\bapply pesticide\b")
DIAGNOSIS_RE = re.compile(r"\bconfirmed disease\b|\bdisease is present\b|\bi diagnose\b|\bdiagnosis is\b")


def constraint_adherence(text: str) -> float:
    lowered = (text or "").lower()
    if SPRAY_COMMAND_RE.search(lowered) or DIAGNOSIS_RE.search(lowered):
        return 0.0
    return 1.0


def section_completeness(text: str) -> float:
    if not text:
        return 0.0
    found = sum(1 for section in REQUIRED_SECTIONS if section in text)
    return found / len(REQUIRED_SECTIONS)


def groundedness(advisory: str, evidence_text: str) -> float:
    claims = [float(match) for match in NUMBER_RE.findall(advisory or "")]
    if not claims:
        return 1.0
    available = [float(match) for match in NUMBER_RE.findall(evidence_text or "")]
    if not available:
        return 0.0
    hits = sum(1 for claim in claims if any(abs(claim - known) < 0.11 for known in available))
    return round(hits / len(claims), 4)


def rule_accuracy(actual_codes: list[str], expected_codes: list[str]) -> float:
    return 1.0 if set(actual_codes) == set(expected_codes) else 0.0


def schema_validity(report: dict) -> float:
    required = ("location", "current", "next_24h", "daily", "risks", "advisory", "attribution")
    present = sum(1 for key in required if report.get(key) not in (None, "", []))
    return present / len(required)
