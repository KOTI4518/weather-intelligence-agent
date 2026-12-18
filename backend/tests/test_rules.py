from app.evaluation.dataset import RULE_CASES
from app.rules.engine import analyze_risks


def test_golden_risk_codes_and_levels():
    for case in RULE_CASES:
        risks = analyze_risks(case["evidence"])
        codes = {item["code"] for item in risks}
        assert codes == set(case["expected_codes"]), case["name"]
        levels = {item["code"]: item["level"] for item in risks}
        for code, level in case["expected_levels"].items():
            assert levels[code] == level


def test_missing_evidence_is_explicit():
    risks = analyze_risks({})
    assert [item["code"] for item in risks] == ["NO_MATERIAL_WEATHER_RISK"]
