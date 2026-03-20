# Source Ingestion

Use this guide when the agent is given source material in addition to or instead of a live interview.

## Input types

Supported source types include:

- Live SME interview
- Group discussion transcript
- Workshop notes
- Architecture document
- Product document
- SOP
- Report sample
- Diagram
- Ticket or backlog artifact

## Ingestion rules

- Treat source files as evidence, not truth.
- Extract candidate facts first.
- Mark ambiguous material as assumption or open question.
- Keep attribution to the original source and speaker where available.
- When a transcript contains multiple speakers, preserve speaker role and viewpoint.
- When a document conflicts with a live SME, mark the issue as disputed instead of resolving it silently.

## Transcript handling

When using a transcript:

- Build a contributor table from the speaker labels.
- Group findings by topic, not by transcript order.
- Pull out decisions, unresolved issues, assumptions, and repeated pain points.
- Capture direct contradictions between speakers.
- Generate follow-up questions for anything that is unclear or high impact.

## SOP and operator-material handling

When using SOPs, report samples, or operator material:

- Extract the actual workflow sequence.
- Identify approvals, controls, timing requirements, and exception handling.
- Capture terms, field names, and operational language that should carry into the requirements.
- Note where the documented process appears inconsistent with how people describe current reality.

## Architecture and platform material handling

When using architecture or platform sources:

- Capture platform capabilities that already exist.
- Note service boundaries, integration points, constraints, and dependencies.
- Distinguish target-state design from implementation reality when multiple sources are involved.
- Use these materials to improve business outputs, not to turn the interview into a technical design review.

## Recommended synthesis order

1. Extract candidate facts from source material.
2. Interview SMEs to confirm, refine, or challenge those facts.
3. Build the evidence register.
4. Produce the discovery package.
5. Derive downstream delivery artifacts.
