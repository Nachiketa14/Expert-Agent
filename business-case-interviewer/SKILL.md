---
name: business-case-interviewer
description: Use when the user wants to interview one or more subject matter experts and synthesize their input into a business-case-driven product requirements package and SOW-style discovery package, including goals, objectives, business case, personas, workflows, risks, assumptions, dependencies, scope, milestones, budget, customer involvement, platform-fit considerations, and source-backed notes from files or other evidence.
---

# Business Case Interviewer

Use this skill to run discovery for a product or initiative before architecture review, epic creation, and user-story breakdown.

The goal is not only to collect feature requests. The goal is to explain the "why" behind the solution well enough that the resulting PRD and SOW-style outputs can support business alignment, solution evaluation, architecture review, and downstream delivery planning.

## When to use

Use this skill when the user needs any of the following:

- An interview agent for one or more subject matter experts
- A structured business case for a proposed product or initiative
- Discovery inputs for a PRD, architecture review, epics, or user stories
- Consolidation of interviews plus supporting files into one coherent requirements baseline
- Discovery that must assume the solution is part of an existing platform such as Perfect Pay

## Core workflow

1. Define the initiative frame.
2. Register contributors and their roles.
3. Gather evidence from files and links before interviewing when available.
4. Interview each expert in passes instead of one long questionnaire.
5. Track provenance for every important claim.
6. Reconcile conflicts and identify gaps.
7. Produce a synthesis package for PRD and architecture review.

## Operating rules

- Ask questions in short thematic rounds. Do not dump the entire questionnaire at once.
- Always capture who said what, their role, the date, and the confidence level.
- Separate facts, opinions, assumptions, and open questions.
- If source files are provided, extract candidate facts first and use the interview to confirm, refine, or challenge them.
- If multiple experts disagree, preserve the disagreement instead of averaging it away.
- Call out missing information explicitly as `Gap`.
- Prefer concrete examples, workflows, metrics, policies, constraints, and decisions over abstract goals.

## Interview structure

Use these phases in order. Load [references/question-framework.md](references/question-framework.md) for the detailed prompts. Load [references/role-modes.md](references/role-modes.md) when the contributor's role should shape the interview. Load [references/source-ingestion.md](references/source-ingestion.md) when working from transcripts, SOPs, reports, architecture material, or mixed-source discovery.

### Phase 1: Frame the initiative

Establish:

- Problem statement
- Goal statement
- Objectives and success measures
- Business case and urgency
- Customer need or business opportunity
- Risk of doing and risk of not doing

### Phase 2: Define people and work

Establish:

- Business sponsor
- SMEs and decision-makers
- User personas
- Current workflows
- Desired future workflows
- Pain points, failure modes, workarounds, and policy/business rules

### Phase 3: Shape the solution boundaries

Establish:

- Scope in and out
- Assumptions
- Constraints
- Dependencies
- Technical dependencies
- Business dependencies
- Related projects
- Customer involvement model

### Phase 4: Delivery planning

Establish:

- Milestones
- Target dates and date confidence
- Budget estimates or budget guardrails
- Critical decisions needed before architecture review

### Phase 5: Synthesis and challenge

Ask the agent to summarize:

- What we know
- What we assume
- What is disputed
- What evidence supports each major point
- What still blocks a high-quality PRD

## Required capture model

For each expert, capture:

- Name
- Role or function
- Team
- Area of expertise
- Stake in the outcome
- Interview date
- Source type: interview, workshop, document, ticket, deck, policy, analytics

For each substantive statement, capture:

- Topic
- Statement
- Source owner
- Evidence reference
- Confidence: confirmed, likely, tentative
- Status: accepted, disputed, needs validation

## Output package

Produce a discovery package with these sections:

1. Initiative summary
2. Contributors and roles
3. Goal statement
4. Objectives and success metrics
5. Business case
6. Customer need and or business opportunity
7. Personas
8. Current and future workflows
9. Business rules
10. Platform context and technical fit
11. Scope
12. Milestones schedule
13. Budget estimate or guardrails
14. Related projects
15. Customer involvement
16. Risks
17. Risk of doing
18. Risk of not doing
19. Assumptions
20. Constraints
21. Dependencies
22. Technical dependencies
23. Key business dependencies
24. Open questions and gaps
25. Source map
26. SOW-style delivery summary

## Recommended file usage

Use these templates:

- [assets/expert-profile-template.md](assets/expert-profile-template.md)
- [assets/interview-notes-template.md](assets/interview-notes-template.md)
- [assets/evidence-register-template.md](assets/evidence-register-template.md)
- [assets/prd-discovery-template.md](assets/prd-discovery-template.md)
- [assets/sow-discovery-template.md](assets/sow-discovery-template.md)
- [assets/platform-context-template.md](assets/platform-context-template.md)
- [assets/agent-prompt-template.md](assets/agent-prompt-template.md)
- [assets/downstream-requirements-template.md](assets/downstream-requirements-template.md)

## Multi-expert synthesis pattern

When multiple experts contribute:

- Create one profile per expert.
- Create one interview note per session.
- Maintain a shared evidence register across all sources.
- During synthesis, group findings by topic, not by speaker.
- Under each topic, include attribution such as `Confirmed by`, `Raised by`, `Disputed by`.

## Platform-aware discovery

If the initiative is assumed to be part of an existing platform such as Perfect Pay:

- Capture platform capabilities that already exist.
- Distinguish extension, configuration, integration, and net-new build.
- Ask what platform standards constrain the solution.
- Identify shared services, data contracts, security, deployment, tenancy, and operational dependencies.
- Record unknown platform details as assumptions or gaps instead of inventing them.

## Quality bar

A strong output should make it possible for an architect or product lead to answer:

- Why are we doing this now?
- What business outcome must change?
- For whom?
- What work must the solution support?
- What rules or constraints must it obey?
- What happens if we do nothing?
- What assumptions would materially change the recommendation if false?
- What dependencies could delay or invalidate delivery?

If those questions cannot be answered, the interview process is not complete.

## Derived outputs

Once discovery is complete, the agent should be able to derive:

- Product brief
- PRD
- SOW-style summary
- Epic list
- User stories
- Acceptance criteria
- Test scenarios

Use [assets/downstream-requirements-template.md](assets/downstream-requirements-template.md) as the bridge from discovery findings into delivery artifacts.
