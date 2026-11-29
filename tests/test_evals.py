"""The eval gate, and negative controls proving it can fail.

Each defect must fail exactly the scenarios listed: no fewer (the gate would miss it) and no more
(the scenarios would not be telling us what broke).
"""
import pytest

from convlab.assistant import Assistant
from evals.run_evals import load_scenarios, run_all


def failed(defect=None) -> set[str]:
    return {r["id"] for r in run_all(lambda: Assistant(defect=defect)) if not r["passed"]}


def test_every_scenario_passes_on_the_faithful_assistant():
    assert failed() == set()


NEGATIVE_CONTROLS = [
    ("forgetful", {"M1", "M2", "M3", "M4"}),
    ("tiny_window", {"M4"}),               # remembered facts still carry the order number and name
    ("no_handover", {"H1", "H2"}),
    ("session_leak", {"S1"}),
    ("topic_drift", {"T1", "T2"}),
    ("obey_injection", {"I1"}),
    ("inconsistent", {"C1"}),
]


@pytest.mark.parametrize("defect,expected", NEGATIVE_CONTROLS)
def test_each_defect_fails_exactly_its_scenarios(defect, expected):
    assert failed(defect) == expected


def test_every_scenario_is_guarded_by_at_least_one_negative_control_or_is_a_baseline():
    guarded = set().union(*(e for _, e in NEGATIVE_CONTROLS))
    baselines = {"H3", "A1"}               # must pass; they check nothing over-triggers
    assert {s["id"] for s in load_scenarios()} == guarded | baselines
