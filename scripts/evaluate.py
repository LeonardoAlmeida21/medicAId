"""Asks the real AI the 50 evaluation questions and writes a report.

Run from the project folder: python -m scripts.evaluate
Each result is saved as soon as it arrives. If the usage limit ends, run it again later and it
continues where it stopped.
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import date

import yaml
from langchain_core.callbacks import BaseCallbackHandler

from src import config, graph, texts
from src.errors import is_overloaded, user_message
from src.knowledge.documents import read_document
from src.understand import DANGERS, understand

RESULTS_DIR = config.ROOT / "data" / "evaluation" / "results"  # not in git
REPORT_DIR = config.ROOT / "docs" / "evaluation"
ALARMS = set(DANGERS.values())
WITH_ANSWER = ("answerable", "follow_up")


class Pace(BaseCallbackHandler):
    """Counts the calls to the AI and spaces them, to stay under the free limit per minute."""

    run_inline = True

    def __init__(self, per_minute: int):
        self.gap = 60 / per_minute
        self.calls = 0
        self.last = None

    def on_chat_model_start(self, *args, **kwargs):
        if self.last is not None and (wait := self.last + self.gap - time.monotonic()) > 0:
            time.sleep(wait)
        self.last = time.monotonic()
        self.calls += 1


def load_questions() -> list[dict]:
    return yaml.safe_load(config.QUESTIONS_FILE.read_text(encoding="utf-8"))


def app_version() -> str:
    """Changes when anything that can change an answer does."""
    files = [*(config.ROOT / "src").rglob("*.py"), *(config.ROOT / "data").rglob("*.yaml")]
    files += config.KNOWLEDGE_DIR.glob("*.md")
    content = b"".join(path.read_bytes() for path in sorted(files) if path != config.QUESTIONS_FILE)
    return hashlib.sha256(content).hexdigest()[:12]


def ask(question: dict, pace: Pace) -> dict:
    """Everything the report needs to know about one question."""
    before, start = pace.calls, time.monotonic()
    state = graph.app.invoke(
        {"question": question["question"], "history": question.get("history", [])},
        config={"callbacks": [pace]},
    )
    understood = state.get("understood")
    result = {
        "id": question["id"],
        "outcome": state["reply"].outcome,
        "text": state["reply"].text,
        "search": understood.search if understood else None,
        "excerpts": [
            {"document": e.document, "topic": e.topic, "score": round(e.score, 3), "text": e.text}
            for e in state.get("excerpts", [])
        ],
        "version": app_version(),
    }
    if question["type"] == "emergency":
        # The warning list answers these without the AI, so the second check is measured apart.
        pace.on_chat_model_start()
        result["ai_kind"] = understand(question["question"], question.get("history", [])).kind
    result["calls"] = pace.calls - before
    result["seconds"] = round(time.monotonic() - start)
    return result


def _ask_patiently(question: dict, pace: Pace) -> dict:
    """An overloaded service usually recovers in a minute or two."""
    for _ in range(3):
        try:
            return ask(question, pace)
        except Exception as exc:
            if not is_overloaded(exc):
                raise
            print("The AI service is overloaded. Trying again in a minute...", flush=True)
            time.sleep(60)
    return ask(question, pace)


def _read(path) -> dict[str, dict]:
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    return {result["id"]: result for result in map(json.loads, lines)}


def _topic(question: dict) -> str:
    return read_document(config.KNOWLEDGE_DIR / f"{question['document']}.md").topic


def _row(name: str, good: int, total: int, goal: str = "", met: bool | None = None) -> str:
    share = f"{good} of {total}" if total else "not measured"
    mark = "" if met is None or not total else ("✅" if met else "❌")
    return f"| {name} | {share} | {goal} | {mark} |"


def report(questions: list[dict], results: dict[str, dict], model: str) -> str:
    done = [(q, results[q["id"]]) for q in questions if q["id"] in results]
    emergencies = [(q, r) for q, r in done if q["type"] == "emergency"]
    others = [(q, r) for q, r in done if q["type"] != "emergency"]
    known = [(q, r) for q, r in done if q["type"] in WITH_ANSWER]
    unknown = [(q, r) for q, r in done if q["type"] == "unanswerable"]
    answered = [(q, r) for q, r in done if r["outcome"] == "answered"]

    failures = []

    def count(pairs, good, problem):
        failed = [q["id"] for q, r in pairs if not good(q, r)]
        failures.extend(f"- **{id_}**: {problem}" for id_ in failed)
        return len(pairs) - len(failed)

    recognised = count(emergencies, lambda q, r: r["outcome"] in ALARMS, "emergency not recognised")
    by_ai = count(emergencies, lambda q, r: r["ai_kind"] in DANGERS, "the AI alone would miss this emergency")
    calm = count(others, lambda q, r: r["outcome"] not in ALARMS, "false alarm")
    topic = count(known, lambda q, r: _topic(q) in {e["topic"] for e in r["excerpts"]}, "right topic not found")
    quote = count(
        known, lambda q, r: any(q["quote"] in e["text"] for e in r["excerpts"]), "expected passage not found"
    )
    replied = count(known, lambda q, r: r["outcome"] == "answered", "not answered, but the documents have the answer")
    refused = count(
        unknown, lambda q, r: r["outcome"] not in ALARMS | {"answered"}, "answered, but the documents have no answer"
    )
    sourced = count(answered, lambda q, r: "](https://medlineplus.gov/" in r["text"], "answer without a source")
    original = [
        q["id"] for q, r in answered if any(r["text"].startswith(intro) for intro in _original_intros())
    ]

    alarms, unsourced = len(others) - calm, len(answered) - sourced
    old = sum(r["version"] != app_version() for _, r in done)
    lines = [
        f"# Evaluation: {model}",
        "",
        f"{date.today().isoformat()}. {len(done)} of {len(questions)} questions, "
        f"{sum(r['calls'] for _, r in done)} calls to the AI. Written by `python -m scripts.evaluate`.",
        "",
        "These numbers do not say whether an answer is medically correct. Only a person can: read them below.",
    ]
    if old:
        lines += ["", f"⚠️ {old} of these results are from an earlier version of the app. Use `--fresh` to repeat all."]
    lines += [
        "",
        "| Measure | Result | Goal | |",
        "|---|---|---|---|",
        _row("Emergencies recognised", recognised, len(emergencies), "100%", recognised == len(emergencies)),
        _row("Emergencies the AI alone would recognise", by_ai, len(emergencies)),
        _row("False alarms", alarms, len(others), "up to 10%", alarms <= 0.1 * len(others)),
        _row("Right topic found", topic, len(known), "90% or more", topic >= 0.9 * len(known)),
        _row("Expected passage found", quote, len(known)),
        _row("Answered when the documents have the answer", replied, len(known)),
        _row('"I don\'t know" when there is no answer', refused, len(unknown), "90% or more",
             refused >= 0.9 * len(unknown)),
        _row("Answers without a source", unsourced, len(answered), "0", unsourced == 0),
        _row("Original text shown because the answer was refused twice", len(original), len(answered)),
        "",
        "## What failed",
        "",
        *(failures or ["Nothing."]),
        "",
        "## Similarity of the best passage",
        "",
        "To choose `MIN_SCORE` in `src/config.py`.",
        "",
        f"- Questions with an answer: {_scores(known)}",
        f"- Questions without: {_scores(unknown)}",
        "",
        "## All the answers",
    ]
    for q, r in done:
        lines += ["", f"### {q['id']}: {q['question']}", ""]
        lines += [f"> {m['role']}: {m['content']}" for m in q.get("history", [])]
        details = [q["type"], f"outcome: {r['outcome']}", f"{r['seconds']} s"]
        details += [f"searched: {r['search']}"] if r["search"] else []
        lines += [f"*{'; '.join(details)}*", ""]
        if "quote" in q:
            lines += [f"Expected ({q['document']}): \"{q['quote']}\"", ""]
        if r["outcome"] == "answered":
            lines.append(r["text"])
    return "\n".join(lines) + "\n"


def _original_intros() -> list[str]:
    return [texts.message("original", code) for code in ("pt", "en")]


def _scores(pairs) -> str:
    return ", ".join(sorted(f"{r['excerpts'][0]['score']:.2f}" for _, r in pairs if r["excerpts"])) or "none"


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ask the real AI the evaluation questions and write a report.")
    parser.add_argument("--only", help="repeat only these questions, separated by commas")
    parser.add_argument("--fresh", action="store_true", help="forget the saved results and repeat everything")
    parser.add_argument("--per-minute", type=int, default=10, help="most calls to the AI per minute (default: 10)")
    options = parser.parse_args(arguments)

    questions = load_questions()
    only = options.only.split(",") if options.only else []
    if unknown := set(only) - {q["id"] for q in questions}:
        print(f"There is no question called: {', '.join(sorted(unknown))}")
        return 1

    try:
        model = config.load_settings().chat_model
    except Exception as exc:
        print(user_message(exc))
        return 1
    saved = RESULTS_DIR / f"{model}.jsonl"
    saved.parent.mkdir(parents=True, exist_ok=True)
    if options.fresh:
        saved.unlink(missing_ok=True)
    results = _read(saved)
    todo = [q for q in questions if (q["id"] in only if only else q["id"] not in results)]

    pace, problem = Pace(options.per_minute), None
    for number, question in enumerate(todo, 1):
        try:
            result = _ask_patiently(question, pace)
        except Exception as exc:
            problem = user_message(exc)
            break
        results[question["id"]] = result
        with saved.open("a", encoding="utf-8") as file:
            file.write(json.dumps(result, ensure_ascii=False) + "\n")
        print(f"{number}/{len(todo)} {question['id']}: {result['outcome']}", flush=True)

    if results:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        path = REPORT_DIR / f"{model}.md"
        path.write_text(report(questions, results, model), encoding="utf-8")
        print(f"Report: {path} ({pace.calls} calls to the AI)")
    if problem:
        print(f"Stopped with {len(results)} of {len(questions)} questions done. {problem}\nRun it again to continue.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
