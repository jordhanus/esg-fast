"""TEST-2, TEST-3 and TEST-9: model interface, replay and spend (REQ-2, REQ-3, REQ-9)."""

import pytest

from vsdraft.llm import Model, Reply, Settings, SpendLimit, load_settings

SETTINGS = Settings(model="fake/one:free")


def fake(reply="hello", cost=0.0):
    calls = []

    def send(settings, system, user, schema):
        calls.append(settings.model)
        return Reply(text=reply, prompt_tokens=3, completion_tokens=2, cost_usd=cost, seconds=0.5)

    return send, calls


def test_replay_needs_no_provider_and_a_missing_recording_fails(tmp_path):
    send, calls = fake()
    assert Model(SETTINGS, tmp_path, send=send).ask("s", "u", {}).text == "hello"
    assert Model(SETTINGS, tmp_path).ask("s", "u", {}).text == "hello"
    assert calls == ["fake/one:free"]
    with pytest.raises(LookupError):
        Model(SETTINGS, tmp_path).ask("s", "changed prompt", {})


def test_another_model_is_configuration_only_and_has_its_own_recordings(tmp_path):
    send, calls = fake()
    Model(SETTINGS, tmp_path, send=send).ask("s", "u", {})
    Model(Settings(model="fake/two:free"), tmp_path, send=send).ask("s", "u", {})
    assert calls == ["fake/one:free", "fake/two:free"]
    assert load_settings().model.endswith(":free")


def test_log_and_spend_limit(tmp_path):
    send, calls = fake(cost=1.5)
    model = Model(SETTINGS, tmp_path, send=send)
    model.ask("s", "one", {})
    model.ask("s", "two", {})
    assert model.totals() == {
        "calls": 2,
        "prompt_tokens": 6,
        "completion_tokens": 4,
        "cost_usd": 3.0,
        "seconds": 1.0,
    }
    with pytest.raises(SpendLimit):
        Model(SETTINGS, tmp_path, send=send).ask("s", "three", {})
    assert len(calls) == 2


def test_paid_models_are_refused(tmp_path):
    send, calls = fake()
    with pytest.raises(SpendLimit):
        Model(Settings(model="fake/paid"), tmp_path, send=send).ask("s", "u", {})
    assert not calls
