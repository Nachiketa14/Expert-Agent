# Agent Evals

This directory stores versioned eval cases for Expert Agent.

## Purpose

Use these cases to regression-test the agent whenever prompt logic, synthesis logic, or source-ingestion behavior changes.

## Files

- `agent_cases/artifact_contracts.jsonl`
  - contract-oriented artifact eval cases
- `scripts/run_agent_evals.py`
  - local runner for artifact eval cases

## Recommended Workflow

Run these after any change to:

- `app/agent.py`
- `app/artifacts.py`
- `business-case-interviewer/assets/*`
- source-ingestion logic
- artifact formatting logic

## Commands

Deterministic fallback mode:

```bash
python3 scripts/run_agent_evals.py
```

Live model mode:

```bash
OPENAI_API_KEY="..." python3 scripts/run_agent_evals.py --live
```

Fail the run if any live-required case is skipped:

```bash
OPENAI_API_KEY="..." python3 scripts/run_agent_evals.py --live --fail-on-skip
```

## Current Design

- Exact markdown headings are checked against the artifact output contracts.
- Forbidden patterns catch drift such as horizontal rules, markdown tables, or raw formatting noise.
- Cases can require live synthesis when the deterministic fallback is not expected to match the final artifact contract.
