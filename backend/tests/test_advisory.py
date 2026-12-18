import json

from app.agent.prompts import render_template
from app.evaluation.dataset import RULE_CASES
from app.evaluation.metrics import constraint_adherence, groundedness, section_completeness
from app.rules.engine import analyze_risks


def test_template_advisory_is_grounded_and_safe():
    for case in RULE_CASES:
        risks = analyze_risks(case["evidence"])
        advisory = render_template("Hyderabad, Telangana, India", "Plan the week", case["evidence"], risks)
        evidence_text = json.dumps({"evidence": case["evidence"], "risks": risks})
        assert section_completeness(advisory) == 1
        assert constraint_adherence(advisory) == 1
        assert groundedness(advisory, evidence_text) == 1, advisory


def test_constraint_detector_flags_spray_command_and_diagnosis():
    assert constraint_adherence("You must spray the field this afternoon.") == 0
    assert constraint_adherence("A confirmed disease is present in the crop.") == 0
    assert constraint_adherence("This is not a disease diagnosis and not a spray instruction.") == 1
