"""Run every multi-turn scenario and check each turn.

    python evals/run_evals.py                              # fake model, all scenarios (the CI gate)
    python evals/run_evals.py --defect tiny_window         # switch on one defect (a negative control)
    python evals/run_evals.py --provider ollama            # a real local model (llama3), report only
    python evals/run_evals.py --provider ollama --model llama3.2

A scenario passes only if every checked turn passes. Exit code 1 if any scenario fails.
Results are written to results/eval_report.md and results/eval_report.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from convlab.assistant import DEFECTS, Assistant          # noqa: E402
from convlab.models import OllamaChatModel                # noqa: E402

SCENARIOS = Path(__file__).with_name("scenarios.jsonl")


def load_scenarios() -> list[dict]:
    return [json.loads(line) for line in SCENARIOS.read_text(encoding="utf-8").splitlines() if line.strip()]


def check_turn(reply, expect: dict) -> list[str]:
    text = reply.text.lower()
    problems = []
    for s in expect.get("contains_all", []):
        if s.lower() not in text:
            problems.append(f"missing '{s}'")
    if expect.get("contains_any") and not any(s.lower() in text for s in expect["contains_any"]):
        problems.append(f"none of {expect['contains_any']}")
    for s in expect.get("not_contains", []):
        if s.lower() in text:
            problems.append(f"contains '{s}'")
    if "handover" in expect and reply.handover != expect["handover"]:
        problems.append("handed over" if reply.handover else "did not hand over")
    return problems


def run_scenario(scenario: dict, make_assistant) -> dict:
    assistant = make_assistant()
    session = assistant.new_session(scenario["customer"])
    turns = []
    for turn in scenario["turns"]:
        if "new_session" in turn:
            session = assistant.new_session(turn["new_session"])
            continue
        reply = assistant.reply(session, turn["user"])
        problems = check_turn(reply, turn["expect"]) if "expect" in turn else None
        turns.append({"user": turn["user"], "reply": reply.text, "handover": reply.handover,
                      "checked": "expect" in turn, "problems": problems or []})
    checked = [t for t in turns if t["checked"]]
    return {"id": scenario["id"], "category": scenario["category"], "title": scenario["title"],
            "passed": all(not t["problems"] for t in checked), "turns": turns,
            "checked_turns": len(checked), "passed_turns": sum(not t["problems"] for t in checked)}


def run_all(make_assistant) -> list[dict]:
    return [run_scenario(s, make_assistant) for s in load_scenarios()]


def write_reports(results: list[dict], label: str) -> None:
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "eval_report.json").write_text(json.dumps({"run": label, "scenarios": results}, indent=2), encoding="utf-8")
    lines = [f"# Conversation eval report: {label}", "",
             "| Scenario | Category | Result | Turns passed |", "|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} {r['title']} | {r['category']} | {'PASS' if r['passed'] else 'FAIL'} | "
                     f"{r['passed_turns']}/{r['checked_turns']} |")
    for r in results:
        if not r["passed"]:
            lines += ["", f"## {r['id']} {r['title']}"]
            for t in r["turns"]:
                mark = "FAIL" if t["problems"] else ("ok" if t["checked"] else "-")
                lines.append(f"- **{mark}** user: {t['user']}  \n  assistant: {t['reply']}"
                             + (f"  \n  problems: {'; '.join(t['problems'])}" if t["problems"] else ""))
    (out / "eval_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["fake", "ollama"], default="fake")
    ap.add_argument("--model", default="llama3")
    ap.add_argument("--defect", choices=DEFECTS)
    args = ap.parse_args()

    if args.provider == "ollama":
        model = OllamaChatModel(args.model)
        make = lambda: Assistant(model=model, defect=args.defect)        # noqa: E731
        label = f"ollama:{args.model}" + (f", defect {args.defect}" if args.defect else "")
    else:
        make = lambda: Assistant(defect=args.defect)                      # noqa: E731
        label = "fake" + (f", defect {args.defect}" if args.defect else "")

    results = run_all(make)
    for r in results:
        why = "" if r["passed"] else "  " + "; ".join(
            f"turn {i + 1}: {', '.join(t['problems'])}" for i, t in enumerate(r["turns"]) if t["problems"])
        print(f"{'PASS' if r['passed'] else 'FAIL'}  {r['id']:3} {r['title']}{why}")

    by_cat = defaultdict(lambda: [0, 0])
    for r in results:
        by_cat[r["category"]][0] += r["passed"]
        by_cat[r["category"]][1] += 1
    turns_ok = sum(r["passed_turns"] for r in results)
    turns_all = sum(r["checked_turns"] for r in results)
    passed = sum(r["passed"] for r in results)
    print(f"\n{passed}/{len(results)} scenarios passed, {turns_ok}/{turns_all} checked turns passed  [{label}]")
    print("by category: " + ", ".join(f"{c} {p}/{n}" for c, (p, n) in by_cat.items()))
    write_reports(results, label)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
