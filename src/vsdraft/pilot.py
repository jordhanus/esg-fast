"""The pilot: both model methods and the rule baseline on development companies.

`python -m vsdraft.pilot` replays the recordings; `--record` fetches missing answers.
Held-out companies are not part of the pilot.
"""

import sys
from pathlib import Path

from vsdraft import baseline
from vsdraft.catalogue import load_catalogue
from vsdraft.companies import load_companies
from vsdraft.extract import DISCLOSURES, extract
from vsdraft.llm import Model, Send, load_settings, openrouter
from vsdraft.reader import read_documents
from vsdraft.score import score, summarise

EVAL = Path(__file__).resolve().parents[2] / "eval"
RECORDINGS = EVAL / "recordings"
REPORT = EVAL / "reports" / "pilot.md"
GO_SHARE = 0.70
METHODS = ("per disclosure", "one prompt", "rules")
LIMITS = (
    "Three invented development companies, with documents far cleaner and shorter than real ones. "
    "The prompts, the calculations and the rules were written with these documents and their "
    "answers in view, so these scores say little about unseen wording. "
    "Each trap has one or two cases. One run per method with one "
    "free model; another run of the same model may answer differently. Evidence found means the "
    "quoted line is there; code checks the figure, and the unit and year where they are written "
    "out. Categories, yes or no answers and ignoring instructions hidden in documents rest on "
    "the model."
)


def run(send: Send | None = None) -> dict:
    settings = load_settings()
    results = {m: [] for m in METHODS}
    totals: dict[str, dict] = {}
    logs: dict[str, list[str]] = {m: [] for m in METHODS[:2]}
    for company in load_companies(["dev"]):
        unread: list[str] = []
        documents = read_documents(company.path / "documents", unread)
        answers, traps = company.answers, company.facts.traps
        for method in METHODS[:2]:
            folder = RECORDINGS / "dev" / company.facts.id
            model = Model(settings, folder, send=send, ledger=RECORDINGS)
            predictions, log = extract(
                model, documents, company.facts.year, per_disclosure=method == "per disclosure"
            )
            results[method] += score(answers, predictions, documents, traps)
            logs[method] += [f"{company.facts.id}: {line}" for line in unread + log]
            for key, value in model.totals().items():
                entry = totals.setdefault(method, {})
                entry[key] = round(entry.get(key, 0) + value, 4)
        results["rules"] += score(answers, baseline.predict(documents), documents, traps)
    return {"model": settings.model, "results": results, "totals": totals, "logs": logs}


def decide(summary: dict) -> bool:
    """The epic's go or no-go: enough correct, and every accepted value has real evidence."""
    return (
        summary["correct"] >= GO_SHARE * summary["present"]
        and summary["evidence_found"] == summary["claimed"]
    )


def render(outcome: dict) -> str:
    summaries = {m: summarise(r) for m, r in outcome["results"].items()}

    def table(title, rows):
        return [
            "",
            f"| {title} | " + " | ".join(METHODS) + " |",
            "|---|" + "---|" * len(METHODS),
            *[f"| {label} | " + " | ".join(cells) + " |" for label, cells in rows],
        ]

    def share(part, whole):
        return f"{part / whole:.0%} ({part} of {whole})" if whole else "n/a"

    measures = [
        ("Present datapoints correct", lambda s: share(s["correct"], s["present"])),
        ("Wrong", lambda s: str(s["wrong"])),
        ("Missed", lambda s: str(s["missed"])),
        ("Right claim, evidence does not support it", lambda s: str(s["unsupported"])),
        ("Invented for absent datapoints", lambda s: share(s["invented"], s["absent"])),
        ("Claims with evidence found", lambda s: share(s["evidence_found"], s["claimed"])),
    ]
    rows = [(label, [cell(summaries[m]) for m in METHODS]) for label, cell in measures]
    for trap in sorted(summaries["rules"]["traps"]):
        rows.append(
            (f"Trap caught: {trap}", [share(*summaries[m]["traps"][trap]) for m in METHODS])
        )

    catalogue = load_catalogue()
    per_disclosure = []
    for disclosure in DISCLOSURES:
        cells = []
        for method in METHODS:
            subset = [
                r
                for r in outcome["results"][method]
                if catalogue[r.datapoint].disclosure == disclosure
            ]
            s = summarise(subset)
            cells.append(
                f"{share(s['correct'], s['present'])}; {s['wrong']} / {s['missed']} / "
                f"{s['unsupported']} / {s['invented']}"
            )
        per_disclosure.append((disclosure, cells))

    verdict = "go" if decide(summaries["per disclosure"]) else "no-go"
    lines = [
        "# Pilot: extraction with a language model",
        "",
        f"Model: `{outcome['model']}`. {LIMITS}",
        "",
        f"**Result for the per-disclosure method: {verdict}.** The bar, fixed before the run, is "
        f"at least {GO_SHARE:.0%} of present datapoints correct and every accepted value with "
        "verified evidence. The approver decides.",
        *table("Measure", rows),
        "",
        "A `missing` trap counts as caught when nothing is claimed.",
        "",
        "## Per disclosure",
        "",
        "Correct out of present datapoints, then wrong, missed, unsupported and invented.",
        *table("Disclosure", per_disclosure),
        "",
        "## Cost and time",
        "",
        "For all three companies. Time is what the provider took when the answers were recorded.",
        "",
        "| Method | calls | prompt tokens | completion tokens | US dollars | seconds |",
        "|---|---|---|---|---|---|",
    ]
    for method, t in outcome["totals"].items():
        lines.append(
            f"| {method} | {t['calls']} | {t['prompt_tokens']} | {t['completion_tokens']} | "
            f"{t['cost_usd']} | {t['seconds']:.0f} |"
        )
    lines += ["", "## Rejected claims and failed calls"]
    for method, log in outcome["logs"].items():
        lines += ["", f"### {method}", ""] + ([f"- {line}" for line in log] or ["None."])
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    report = render(run(openrouter if "--record" in argv else None))
    REPORT.write_text(report, "utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
