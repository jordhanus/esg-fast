"""Score the baseline on both sets and compare with the accepted run.

`python -m vsdraft.evaluate` fails on a drop; add `--accept` to record a new run.
"""

import json
import sys
from pathlib import Path

from vsdraft import baseline
from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, load_companies
from vsdraft.reader import read_documents
from vsdraft.score import score, summarise

EVAL = Path(__file__).resolve().parents[2] / "eval"
ACCEPTED = EVAL / "accepted.json"
REPORT = EVAL / "reports" / "baseline.md"
LIMITS = (
    "All companies are invented and their documents are far cleaner than real ones. One author "
    "wrote the facts, all layouts and the rules, so the held-out score is not independent. "
    "The rules were written while looking at the development documents, traps included. With "
    "three and two companies, a single datapoint moves a figure by about one point."
)


def evaluate(predict=baseline.predict) -> dict:
    scores = {}
    for name in SETS:
        results = []
        for company in load_companies([name]):
            documents = read_documents(company.path / "documents")
            results += score(company.answers, predict(documents), documents, company.facts.traps)
        disclosures = {}
        for disclosure in dict.fromkeys(p.disclosure for p in load_catalogue().values()):
            subset = [r for r in results if load_catalogue()[r.datapoint].disclosure == disclosure]
            disclosures[disclosure] = summarise(subset)
        scores[name] = {"overall": summarise(results), "disclosures": disclosures}
    return scores


def regressions(new: dict, accepted: dict) -> list[str]:
    problems = []
    for name, old_set in accepted.items():
        now, old = new[name]["overall"], old_set["overall"]
        if (now["present"], now["absent"]) != (old["present"], old["absent"]):
            problems.append(f"{name}: the test data changed; accept a new run and say why")
        if now["correct"] < old["correct"]:
            problems.append(f"{name}: correct fell from {old['correct']} to {now['correct']}")
        for field in ("invented", "unsupported"):
            if now[field] > old[field]:
                problems.append(f"{name}: {field} rose from {old[field]} to {now[field]}")
        for trap, (caught, _) in old["traps"].items():
            got = now["traps"].get(trap, [0, 0])[0]
            if got < caught:
                problems.append(f"{name}: {trap} traps caught fell from {caught} to {got}")
    return problems


def _share(part: int, whole: int) -> str:
    return f"{part / whole:.0%} ({part} of {whole})" if whole else "n/a"


def render(scores: dict) -> str:
    sets = list(scores)
    overall = [scores[s]["overall"] for s in sets]
    lines = [
        "# Baseline: rules without a language model",
        "",
        LIMITS,
        "",
        "| Measure | " + " | ".join(sets) + " |",
        "|---|" + "---|" * len(sets),
    ]

    def row(label, cell):
        lines.append(f"| {label} | " + " | ".join(cell(o) for o in overall) + " |")

    row("Present datapoints correct", lambda o: _share(o["correct"], o["present"]))
    row("Wrong", lambda o: str(o["wrong"]))
    row("Missed", lambda o: str(o["missed"]))
    row("Invented for absent datapoints", lambda o: _share(o["invented"], o["absent"]))
    row("Claims with evidence found", lambda o: _share(o["evidence_found"], o["claimed"]))
    for trap in sorted({t for o in overall for t in o["traps"]}):
        row(f"Trap caught: {trap}", lambda o, t=trap: _share(*o["traps"].get(t, [0, 0])))
    lines += [
        "",
        "A `missing` trap counts as caught when nothing is claimed, so a method that finds "
        "nothing catches it too.",
        "",
        "## Present datapoints correct, per disclosure",
        "",
        "| Disclosure | " + " | ".join(sets) + " |",
        "|---|" + "---|" * len(sets),
    ]
    for disclosure in scores[sets[0]]["disclosures"]:
        cells = [scores[s]["disclosures"][disclosure] for s in sets]
        lines.append(
            f"| {disclosure} | "
            + " | ".join(_share(c["correct"], c["present"]) for c in cells)
            + " |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    scores = evaluate()
    report = render(scores)
    print(report)
    if "--accept" in argv:
        EVAL.mkdir(exist_ok=True)
        REPORT.parent.mkdir(exist_ok=True)
        ACCEPTED.write_text(json.dumps(scores, indent=1) + "\n", "utf-8")
        REPORT.write_text(report, "utf-8")
        print("accepted")
        return 0
    problems = regressions(scores, json.loads(ACCEPTED.read_text("utf-8")))
    for problem in problems:
        print(f"FAIL {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
