"""TEST-9 and TEST-10: baseline and evaluation gate (REQ-8, REQ-9)."""

import copy
import json
import socket

from vsdraft import baseline
from vsdraft.companies import SETS, load_companies
from vsdraft.evaluate import (
    ACCEPTED,
    LIMITS,
    MODEL_ACCEPTED,
    MODEL_REPORT,
    REPORT,
    evaluate,
    main,
    model_run,
    regressions,
    render,
)
from vsdraft.reader import read_documents


def test_baseline_runs_offline_and_reads_no_answers(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("network used")

    monkeypatch.setattr(socket, "socket", refuse)
    for company in load_companies(SETS):
        assert baseline.predict(read_documents(company.path / "documents"))


def test_report_states_the_limits():
    report = render(evaluate())
    assert LIMITS in report
    assert "dev" in report and "heldout" in report


def test_gate_flags_each_kind_of_drop():
    scores = evaluate()
    assert regressions(scores, scores) == []
    for field, change in (
        ("correct", -1),
        ("wrong", 1),
        ("invented", 1),
        ("unsupported", 1),
        ("evidence_found", -1),
        ("present", 1),
    ):
        worse = copy.deepcopy(scores)
        worse["dev"]["overall"][field] += change
        assert regressions(worse, scores), field
    worse = copy.deepcopy(scores)
    trap = next(iter(worse["dev"]["overall"]["traps"]))
    worse["dev"]["overall"]["traps"][trap][0] -= 1
    assert regressions(worse, scores)


def test_gate_flags_changed_test_data():
    scores = evaluate()
    changed = copy.deepcopy(scores)
    changed["dev"]["data"] = "something else"
    assert regressions(changed, scores)


def test_accepted_scores_and_report_are_committed_and_current():
    assert ACCEPTED.exists()
    assert REPORT.read_text("utf-8") == render(evaluate())


def test_model_scores_replay_offline_and_match_the_committed_report():
    scores, report = model_run()  # a changed prompt or document has no recording and fails
    assert report == MODEL_REPORT.read_text("utf-8")
    assert regressions(scores, json.loads(MODEL_ACCEPTED.read_text("utf-8"))) == []


def test_a_lowered_model_score_fails_the_gate(monkeypatch, tmp_path):
    accepted = json.loads(MODEL_ACCEPTED.read_text("utf-8"))
    accepted["heldout"]["overall"]["correct"] += 1
    higher = tmp_path / "accepted_model.json"
    higher.write_text(json.dumps(accepted), "utf-8")
    monkeypatch.setattr("vsdraft.evaluate.MODEL_ACCEPTED", higher)
    monkeypatch.setattr("vsdraft.evaluate.write_report", lambda *args: None)
    assert main([]) == 1
