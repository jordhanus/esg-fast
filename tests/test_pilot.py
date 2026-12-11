"""TEST-8: the recorded pilot replays and is scored, without key or network (REQ-3, REQ-8)."""

from vsdraft.pilot import decide, render, run
from vsdraft.score import summarise


def test_recorded_pilot_replays_and_still_matches_the_prompts():
    outcome = run()  # a changed prompt, document or schema has no recording and fails here
    scores = {method: summarise(results) for method, results in outcome["results"].items()}
    assert decide(scores["per disclosure"])
    assert outcome["totals"]["per disclosure"]["calls"] == 27
    assert outcome["totals"]["one prompt"]["calls"] == 3
    assert "Result for the per-disclosure method: go" in render(outcome)
