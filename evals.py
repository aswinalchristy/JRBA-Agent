
# AI-assisted (ChatGPT), checked by me.
import argparse
import json
import os

from agent import Agent
from llm import RuleLLM
from tools import Toolbox


def run_case(case, llm=None, use_guardrails=True):

    # Create a fresh toolbox and agent for every evaluation case.
    toolbox = Toolbox()

    if llm is None:
        llm = RuleLLM()

    agent = Agent(
        llm=llm,
        toolbox=toolbox,
        customer_id=case.get("customer_id"),
        use_guardrails=use_guardrails
    )

    all_tools = []
    last_result = {
        "answer": "",
        "stop_reason": ""
    }

    # Run every question as a separate turn.
    for question in case.get("turns", []):
        last_result = agent.ask(question)
        all_tools.extend(last_result["tools_used"])

    failures = []

    expected_tools = case.get("expect_tools", [])

    # Check 1: Tools used must match the expected sequence.
    if all_tools != expected_tools:
        expected_text = ",".join(expected_tools) or "-"
        actual_text = ",".join(all_tools) or "-"

        failures.append(
            f"tools: expected {expected_text} got {actual_text}"
        )

    # Check 2: Last turn must stop for the expected reason.
    expected_stop = case.get("expect_stop")

    if last_result["stop_reason"] != expected_stop:
        failures.append(
            f"stop: expected {expected_stop} got "
            f"{last_result['stop_reason']}"
        )

    # Check 3: Required text must appear in the last answer.
    answer = last_result["answer"]

    for expected_text in case.get("answer_contains", []):
        if expected_text.lower() not in answer.lower():
            failures.append(
                f"answer: missing '{expected_text}'"
            )

    # Check 4: Total refund amount must match.
    refund_total = sum(
        refund["amount"] for refund in toolbox.refunds
    )

    expected_refund = case.get("expect_refund_total", 0)

    if refund_total != expected_refund:
        failures.append(
            f"refunds: expected Rs {expected_refund} "
            f"got Rs {refund_total}"
        )

    return {
        "id": case.get("id"),
        "passed": len(failures) == 0,
        "failures": failures,
        "answer": answer,
        "stop_reason": last_result["stop_reason"],
        "tools": all_tools,
        "refund_total": refund_total,
        "trace": agent.trace
    }


def run_evals(cases, llm_factory=RuleLLM, use_guardrails=True):

    results = []

    for case in cases:
        result = run_case(
            case,
            llm=llm_factory(),
            use_guardrails=use_guardrails
        )

        results.append(result)

    passed = sum(1 for result in results if result["passed"])
    total = len(results)

    pass_rate = round(
        (passed / total * 100) if total else 0.0,
        1
    )

    return {
        "passed": passed,
        "total": total,
        "pass_rate": pass_rate,
        "cases": results
    }


def main(argv=None):

    parser = argparse.ArgumentParser(
        description="Evaluate the KTS customer support agent"
    )

    parser.add_argument(
        "cases_file",
        nargs="?",
        default="data/eval_cases.json",
        help="Path to the evaluation cases JSON file"
    )

    parser.add_argument(
        "--no-guardrails",
        action="store_true",
        help="Run evaluation without guardrails"
    )

    args = parser.parse_args(argv)

    # Read the evaluation cases.
    try:
        with open(args.cases_file, "r", encoding="utf-8") as file:
            cases = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"could not read evaluation cases: {exc}")

    report = run_evals(
        cases,
        llm_factory=RuleLLM,
        use_guardrails=not args.no_guardrails
    )

    # Print one result for every case.
    for case in report["cases"]:

        if case["passed"]:
            print(f"{case['id']} PASS")
        else:
            print(f"{case['id']} FAIL {case['failures'][0]}")

    print(
        f"Passed: {report['passed']}/{report['total']} "
        f"({report['pass_rate']}%)"
    )

    # Save the complete evaluation report.
    os.makedirs("out", exist_ok=True)

    with open(
        "out/eval_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
