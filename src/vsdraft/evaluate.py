"""Score the baseline and the model method on both sets and compare with the accepted runs.

`python -m vsdraft.evaluate` replays recorded answers and fails on a drop. `--record` fetches
missing answers, `--accept` records a new accepted run. Only scores are printed, so the
held-out companies can be run without looking at them.
"""

import hashlib
import json
import sys
from pathlib import Path

from vsdraft import baseline
from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, load_companies
from vsdraft.extract import extract
from vsdraft.llm import Model, Send, load_settings, openrouter
from vsdraft.reader import read_documents
from vsdraft.score import score, summarise

EVAL = Path(__file__).resolve().parents[2] / "eval"
ACCEPTED = EVAL / "accepted.json"
REPORT = EVAL / "reports" / "baseline.md"
RECORDINGS = EVAL / "recordings"
MODEL_ACCEPTED = EVAL / "accepted_model.json"
MODEL_REPORT = EVAL / "reports" / "model.md"
MODEL_LIMITS = (
    "All companies are invented and their documents are far cleaner than real ones. One author "
    "wrote the facts and all layouts, so the held-out score is not independent. Prompts and "
    "calculations were written with the development documents and answers in view; the held-out "
    "companies were first run after they were frozen. The held-out set is two companies and each "
    "trap has one or two cases. The score replays one recorded run of one free model; a new run "
    "may differ. Evidence found means the quoted line is there; categories, yes or no answers "
    "and ignoring instructions hidden in documents rest on the model."
)
LIMITS = (
    "All companies are invented and their documents are far cleaner than real ones. One author "
    "wrote the facts, all layouts and the rules, so the held-out score is not independent. The "
    "held-out layout also keeps the file types, column order and short words such as yes and no "
    "of development. The rules were written while looking at the development documents, traps "
    "included. The samples are small: one datapoint moves an overall figure by about 1 point, a "
    "figure for one disclosure by up to 50, and each trap has only one or two cases."
)


def _fingerprint(companies) -> str:
    """Changes when any answer, trap or document text changes."""
    content = [
        [
            c.facts.id,
            read_documents(c.path / "documents"),
            {key: answer.model_dump() for key, answer in c.answers.items()},
            [trap.model_dump() for trap in c.facts.traps],
        ]
        for c in companies
    ]
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()[:16]


def by_rules(company, documents):
    return baseline.predict(documents)


def by_model(send: Send | None = None, totals: dict | None = None):
    """The per-disclosure method; without `send` it only replays."""
    settings = load_settings()

    def predict(company, documents):
        folder = RECORDINGS / company.set_name / company.facts.id
        model = Model(settings, folder, send=send, ledger=RECORDINGS)
        predictions, _ = extract(model, documents, company.facts.year)
        if totals is not None:
            for key, value in model.totals().items():
                entry = totals.setdefault(company.set_name, {})
                entry[key] = round(entry.get(key, 0) + value, 4)
        return predictions

    return predict


def evaluate(predict=by_rules) -> dict:
    scores = {}
    for name in SETS:
        results = []
        companies = load_companies([name])
        for company in companies:
            documents = read_documents(company.path / "documents")
            results += score(
                company.answers, predict(company, documents), documents, company.facts.traps
            )
        disclosures = {}
        for disclosure in dict.fromkeys(p.disclosure for p in load_catalogue().values()):
            subset = [r for r in results if load_catalogue()[r.datapoint].disclosure == disclosure]
            disclosures[disclosure] = summarise(subset)
        scores[name] = {
            "data": _fingerprint(companies),
            "overall": summarise(results),
            "disclosures": disclosures,
        }
    return scores


def regressions(new: dict, accepted: dict) -> list[str]:
    problems = []
    for name, old_set in accepted.items():
        now, old = new[name]["overall"], old_set["overall"]
        counts = ("present", "absent")
        if new[name]["data"] != old_set["data"] or any(now[k] != old[k] for k in counts):
            problems.append(f"{name}: the test data changed; accept a new run and say why")
        if now["correct"] < old["correct"]:
            problems.append(f"{name}: correct fell from {old['correct']} to {now['correct']}")
        unfound = [o["claimed"] - o["evidence_found"] for o in (old, now)]
        if unfound[1] > unfound[0]:
            problems.append(
                f"{name}: claims without evidence rose from {unfound[0]} to {unfound[1]}"
            )
        for field in ("wrong", "invented", "unsupported"):
            if now[field] > old[field]:
                problems.append(f"{name}: {field} rose from {old[field]} to {now[field]}")
        for trap, (caught, _) in old["traps"].items():
            got = now["traps"].get(trap, [0, 0])[0]
            if got < caught:
                problems.append(f"{name}: {trap} traps caught fell from {caught} to {got}")
    return problems


def _share(part: int, whole: int) -> str:
    return f"{part / whole:.0%} ({part} of {whole})" if whole else "n/a"


def render(scores: dict, title="Baseline: rules without a language model", limits=LIMITS) -> str:
    sets = list(scores)
    overall = [scores[s]["overall"] for s in sets]
    lines = [
        f"# {title}",
        "",
        limits,
        "",
        "| Measure | " + " | ".join(sets) + " |",
        "|---|" + "---|" * len(sets),
    ]

    def row(label, cell):
        lines.append(f"| {label} | " + " | ".join(cell(o) for o in overall) + " |")

    row("Present datapoints correct", lambda o: _share(o["correct"], o["present"]))
    row("Wrong", lambda o: str(o["wrong"]))
    row("Missed", lambda o: str(o["missed"]))
    row("Right claim, evidence does not support it", lambda o: str(o["unsupported"]))
    row("Invented for absent datapoints", lambda o: _share(o["invented"], o["absent"]))
    row("Claims with evidence found", lambda o: _share(o["evidence_found"], o["claimed"]))
    for trap in sorted({t for o in overall for t in o["traps"]}):
        row(f"Trap caught: {trap}", lambda o, t=trap: _share(*o["traps"].get(t, [0, 0])))
    lines += [
        "",
        "A `missing` trap counts as caught when nothing is claimed, so a method that finds "
        "nothing catches it too.",
        "",
        "## Per disclosure",
        "",
        "Correct out of present datapoints, then the counts of wrong, missed, unsupported and "
        "invented.",
        "",
        "| Disclosure | " + " | ".join(sets) + " |",
        "|---|" + "---|" * len(sets),
    ]
    for disclosure in scores[sets[0]]["disclosures"]:
        cells = [scores[s]["disclosures"][disclosure] for s in sets]
        lines.append(
            f"| {disclosure} | "
            + " | ".join(
                f"{_share(c['correct'], c['present'])}; {c['wrong']} / {c['missed']} / "
                f"{c['unsupported']} / {c['invented']}"
                for c in cells
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def model_run(send: Send | None = None) -> tuple[dict, str]:
    """Scores of the model method and their report."""
    totals: dict = {}
    scores = evaluate(by_model(send, totals))
    title = f"Model extraction, per disclosure: `{load_settings().model}`"
    cost = [
        "",
        "## Cost and time",
        "",
        "| Set | calls | prompt tokens | completion tokens | US dollars | seconds |",
        "|---|---|---|---|---|---|",
        *[
            f"| {name} | {t['calls']} | {t['prompt_tokens']} | {t['completion_tokens']} | "
            f"{t['cost_usd']} | {t['seconds']:.0f} |"
            for name, t in totals.items()
        ],
    ]
    return scores, render(scores, title, MODEL_LIMITS) + "\n".join(cost) + "\n"


def write_report(report: str, path: Path | None = None) -> None:
    path = path or REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, "utf-8")


def main(argv: list[str]) -> int:
    rules = evaluate()
    runs = [
        (rules, render(rules), REPORT, ACCEPTED),
        (*model_run(openrouter if "--record" in argv else None), MODEL_REPORT, MODEL_ACCEPTED),
    ]
    problems = []
    for scores, report, report_path, accepted in runs:
        print(report)
        write_report(report, report_path)
        if "--accept" in argv:
            accepted.write_text(json.dumps(scores, indent=1) + "\n", "utf-8")
            print("accepted")
        else:
            old = json.loads(accepted.read_text("utf-8"))
            problems += [f"{report_path.stem} {p}" for p in regressions(scores, old)]
    for problem in problems:
        print(f"FAIL {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
