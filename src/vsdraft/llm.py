"""The one place that talks to a language model, with record and replay."""

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from importlib import resources
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

SPEND_LIMIT_USD = 2.0
URL = "https://openrouter.ai/api/v1/chat/completions"
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model: str
    temperature: float = 0
    max_tokens: int = 32000


class Reply(BaseModel):
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0
    seconds: float = 0


class SpendLimit(RuntimeError):
    pass


Send = Callable[[Settings, str, str, dict], Reply]


def load_settings() -> Settings:
    text = resources.files("vsdraft").joinpath("model.yaml").read_text("utf-8")
    return Settings(**yaml.safe_load(text))


def _api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text("utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OPENROUTER_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        raise RuntimeError("recording needs OPENROUTER_API_KEY in the environment or .env")
    return key


def openrouter(settings: Settings, system: str, user: str, schema: dict) -> Reply:
    body = {
        **settings.model_dump(),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "claims", "strict": True, "schema": schema},
        },
        "provider": {"require_parameters": True},
        "usage": {"include": True},
    }
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {_api_key()}", "Content-Type": "application/json"},
    )
    started = time.monotonic()
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == 4:
                raise RuntimeError(f"HTTP {error.code}: {error.read()[:500]!r}") from error
        else:
            if "choices" in payload:
                break
            if attempt == 4:
                raise RuntimeError(f"no answer: {str(payload)[:500]}")
        time.sleep(15 * (attempt + 1))
    usage = payload.get("usage") or {}
    return Reply(
        text=payload["choices"][0]["message"].get("content") or "",
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        cost_usd=usage.get("cost", 0) or 0,
        seconds=round(time.monotonic() - started, 1),
    )


class Model:
    """Answers from recordings. Only with `send` may a missing answer be fetched."""

    def __init__(self, settings: Settings, folder: Path, send: Send | None = None, ledger=None):
        self.settings, self.folder, self.send = settings, folder, send
        self.ledger = ledger or folder  # where all recorded spend is counted
        self.replies: list[Reply] = []

    def _path(self, system: str, user: str, schema: dict) -> Path:
        request = [self.settings.model_dump(), system, user, schema]
        key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:24]
        return self.folder / f"{key}.json"

    def ask(self, system: str, user: str, schema: dict) -> Reply:
        path = self._path(system, user, schema)
        if path.exists():
            reply = Reply.model_validate_json(path.read_text("utf-8"))
        elif self.send is None:
            raise LookupError(f"no recording {path.name} for {self.settings.model}; record it")
        else:
            self._check_spend()
            reply = self.send(self.settings, system, user, schema)
            self.folder.mkdir(parents=True, exist_ok=True)
            path.write_text(reply.model_dump_json(indent=1) + "\n", "utf-8")
        self.replies.append(reply)
        return reply

    def _check_spend(self) -> None:
        if not self.settings.model.endswith(":free"):
            raise SpendLimit(f"{self.settings.model} is not a free model")
        spent = sum(
            json.loads(p.read_text("utf-8"))["cost_usd"] for p in self.ledger.rglob("*.json")
        )
        if spent >= SPEND_LIMIT_USD:
            raise SpendLimit(f"recorded spend is {spent:.2f} US dollars")

    def totals(self) -> dict:
        names = ("prompt_tokens", "completion_tokens", "cost_usd", "seconds")
        return {
            "calls": len(self.replies),
            **{n: round(sum(getattr(r, n) for r in self.replies), 4) for n in names},
        }
