from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agent import ExpertAgent
from app.artifacts import build_artifact_content


CASES_PATH = ROOT / "evals" / "agent_cases" / "artifact_contracts.jsonl"


@dataclass
class EvalResult:
    name: str
    status: str
    details: list[str]


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        cases.append(json.loads(line))
    return cases


def build_workspace(case: dict[str, Any]) -> dict[str, Any]:
    project = case["project"]
    return {
        "project": {
            "name": project.get("name", ""),
            "project_type": project.get("project_type", "full_discovery"),
            "description": project.get("description", ""),
            "organizations": project.get("organizations", []),
            "verticals": project.get("verticals", []),
            "platform_context": project.get("platform_context", ""),
        },
        "sessions": case.get("sessions", []),
        "knowledge": case.get("knowledge", []),
        "documents": case.get("documents", []),
        "artifacts": [],
    }


def synthesize_case(case: dict[str, Any], *, live: bool, api_key: str | None) -> tuple[str | None, str | None]:
    workspace = build_workspace(case)
    artifact_type = str(case["artifact_type"])
    if live:
        if not api_key:
            return None, "Live mode requested but OPENAI_API_KEY is not set."
        agent = ExpertAgent(model="gpt-4.1")
        try:
            content = agent.synthesize_artifact(
                api_key=api_key,
                artifact_type=artifact_type,
                workspace=workspace,
            )
        except Exception as exc:
            return None, f"Live synthesis failed: {exc}"
        return content, None

    return build_artifact_content(workspace, artifact_type), None


def evaluate_output(case: dict[str, Any], output: str) -> list[str]:
    failures: list[str] = []
    for heading in case.get("required_headings", []):
        if heading not in output:
            failures.append(f"Missing heading: {heading}")
    for pattern in case.get("forbidden_patterns", []):
        if pattern in output:
            failures.append(f"Forbidden pattern found: {pattern}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Expert Agent artifact evals.")
    parser.add_argument("--cases", default=str(CASES_PATH), help="Path to JSONL eval cases.")
    parser.add_argument("--live", action="store_true", help="Use live model synthesis with OPENAI_API_KEY.")
    parser.add_argument("--fail-on-skip", action="store_true", help="Return non-zero if a required live case is skipped.")
    args = parser.parse_args()

    cases = load_cases(Path(args.cases))
    api_key = os.getenv("OPENAI_API_KEY", "").strip() or None

    results: list[EvalResult] = []
    for case in cases:
        requires_live = bool(case.get("requires_live"))
        if requires_live and not args.live:
            results.append(EvalResult(case["name"], "SKIP", ["Case requires --live."]))
            continue

        output, error = synthesize_case(case, live=args.live, api_key=api_key)
        if error:
            status = "SKIP" if "OPENAI_API_KEY" in error else "FAIL"
            results.append(EvalResult(case["name"], status, [error]))
            continue

        failures = evaluate_output(case, output or "")
        status = "PASS" if not failures else "FAIL"
        results.append(EvalResult(case["name"], status, failures))

    print("Expert Agent Eval Results")
    print("=========================")
    exit_code = 0
    for result in results:
        print(f"{result.status:>4}  {result.name}")
        for detail in result.details:
            print(f"      - {detail}")
        if result.status == "FAIL":
            exit_code = 1
        if result.status == "SKIP" and args.fail_on_skip:
            exit_code = 1

    totals = {
        "PASS": sum(1 for result in results if result.status == "PASS"),
        "FAIL": sum(1 for result in results if result.status == "FAIL"),
        "SKIP": sum(1 for result in results if result.status == "SKIP"),
    }
    print("\nSummary")
    print("-------")
    print(f"PASS: {totals['PASS']}")
    print(f"FAIL: {totals['FAIL']}")
    print(f"SKIP: {totals['SKIP']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
