# Pilot Automation Backlog

## Purpose

This backlog turns the pilot automation plan into an execution sequence. It is organized by pilot value, not by technical subsystem, so the team can prioritize the automation work that most directly reduces pilot risk.

## Track 1: Must-have before pilot

These items should be completed before running the pilot if possible.

### BA-001 Seeded end-to-end regression scenario

- Goal: Prove that one realistic project can move through the core workflow without manual backend setup.
- Scope:
  - create a project
  - assign SMEs
  - create sessions in multiple modes
  - ingest at least one source document or transcript
  - generate knowledge entries
  - generate artifacts
  - generate decomposition outputs
  - generate testing outputs
- Recommended implementation:
  - backend integration test with seeded fixtures
  - fixed expected artifact assertions
- Why this matters:
  - this is the strongest single proof that the product still works end to end

### BA-002 Full Discovery Project regression tests

- Goal: Lock down the primary project workflow.
- Scope:
  - project creation
  - project type persistence
  - workspace loading
  - project-scoped entity retrieval
- Recommended implementation:
  - API and persistence tests
- Why this matters:
  - the pilot depends on this model being stable

### BA-003 Change Request Discovery Project regression tests

- Goal: Lock down the smaller change request intake workflow.
- Scope:
  - `change_request_discovery` project creation
  - `target_issue_id` persistence
  - structured change request output generation
  - readiness for Jira-oriented downstream use
- Recommended implementation:
  - API and artifact-generation tests
- Why this matters:
  - this is one of the new strategic use cases and should not remain lightly tested

### BA-004 Project and SME relationship tests

- Goal: Prove that SMEs are project-associated and reusable across projects.
- Scope:
  - create SME
  - assign SME to project A
  - assign same SME to project B
  - confirm correct project scoping in workspace responses
- Recommended implementation:
  - persistence and API tests
- Why this matters:
  - this is a core architectural rule

### BA-005 Session lifecycle regression

- Goal: Prove that the canonical session model works across states and modes.
- Scope:
  - async session
  - facilitated session
  - transcript-based session or transcript-linked evidence flow
  - `in_progress`
  - `paused`
  - `submitted`
- Recommended implementation:
  - repository and API tests
- Why this matters:
  - session continuity is central to the pilot experience

### BA-006 Knowledge provenance regression

- Goal: Prove that knowledge entries remain traceable.
- Scope:
  - source session
  - source document
  - source SME
  - review status
- Recommended implementation:
  - repository and API tests
- Why this matters:
  - downstream trust depends on traceability

### BA-007 Artifact generation regression

- Goal: Prove that PM-controlled artifact updates remain stable.
- Scope:
  - brief generation
  - PRD generation
  - artifact refresh
  - review status updates
- Recommended implementation:
  - service and API tests
- Why this matters:
  - artifacts are one of the pilot’s main proof points

### BA-008 Decomposition regression

- Goal: Prove that the writing and decomposition layer remains usable.
- Scope:
  - epics
  - stories
  - acceptance criteria
  - quality flags
- Recommended implementation:
  - service and artifact assertion tests
- Why this matters:
  - these outputs are needed before testing outputs can be trusted

### BA-009 Testing package regression

- Goal: Prove that QE-facing outputs are generated consistently.
- Scope:
  - test scenarios
  - test cases
  - traceability matrix
  - test gaps
- Recommended implementation:
  - service and artifact assertion tests
- Why this matters:
  - this directly supports the pilot’s QE-readiness goal

### BA-010 Confluence structural fixture tests

- Goal: Validate Confluence-related workflows without requiring live production integration.
- Scope:
  - storing a Confluence page URL as a named source
  - using that source in project context
  - validating PRD or brief structure against a Confluence-ready heading pattern
  - validating source-to-output traceability
- Recommended implementation:
  - fixture-based tests with sample Confluence URLs and expected section structure
- Why this matters:
  - this is the safest way to validate Confluence support before production integration

### BA-011 Jira structural fixture tests

- Goal: Validate Jira-oriented output readiness without requiring live production writes.
- Scope:
  - storing `target_issue_id`
  - generating change request output
  - validating presence of business need, requested change, rationale, constraints, dependencies, and acceptance criteria
  - validating decomposition output for Jira-ready planning
- Recommended implementation:
  - fixture-based tests with expected structural assertions
- Why this matters:
  - this confirms that the output is actually usable for development intake

## Track 2: Strong if time allows before pilot

These items improve confidence and reduce pilot friction, but they are not as critical as Track 1.

### BA-012 Frontend workspace smoke tests

- Goal: Confirm that core PM workflows are reachable in the UI.
- Scope:
  - workspace load
  - navigation
  - session drill-in
  - knowledge view
  - outputs actions
  - settings drawer behavior
- Recommended implementation:
  - basic browser automation or component-level smoke tests

### BA-013 Review workflow regression

- Goal: Confirm that artifact review feedback remains stable.
- Scope:
  - rubric score persistence
  - reviewer note persistence
  - repeated review saves
  - artifact review state visibility
- Recommended implementation:
  - API tests, with optional frontend confirmation

### BA-014 Artifact structure quality assertions

- Goal: Catch obvious low-information or malformed outputs automatically.
- Scope:
  - missing sections
  - empty acceptance criteria
  - missing dependency sections where expected
  - empty test gaps or traceability outputs when source inputs exist
- Recommended implementation:
  - structural assertions in service tests

### BA-015 Retrieval and context query robustness

- Goal: Improve confidence in the MCP foundation.
- Scope:
  - context manifest completeness
  - expected query matches
  - weak-match handling
  - no-match handling
- Recommended implementation:
  - API and service tests

### BA-016 Confluence-backed reference document ingestion

- Goal: Let full discovery projects ground interviews and outputs in existing application-suite documentation without manual export/upload.
- Scope:
  - import one or more Confluence user-documentation pages directly into `Source Materials`
  - preserve source URL, page title, and refresh metadata
  - support manual refresh without requiring continuous sync
  - distinguish reusable reference docs from project-local uploads
  - use imported reference docs to improve interview questions and output synthesis
- Recommended implementation:
  - Confluence content ingestion service plus project-scoped source-material flows
  - follow-on prompt and retrieval tuning to treat imported docs as canonical evidence
- Why this matters:
  - this is the clearest path to making Expert Agent feel informed about the existing application suite instead of acting only on manually uploaded project files

### BA-017 Baseline product context via MCP or reusable reference packs

- Goal: Let Expert Agent start from standard product context and focus interviews on the project delta.
- Scope:
  - support reusable module-level baseline context for areas like Table Dashboard, Cage, Reporting, Audit / Compliance, Configuration, UI patterns, and Game behavior
  - allow future linkage to an existing MCP-backed company knowledge source when available
  - classify discovery areas as unchanged, extended, replaced, or unknown
  - reduce repetitive questioning on stable product patterns
- Recommended implementation:
  - module reference-pack selection in projects
  - baseline-plus-delta prompt behavior
  - future MCP attachment flow for company-standard Confluence/Jira context
- Why this matters:
  - this is the cleanest way to make Expert Agent feel informed about the current application suite without forcing each project to re-upload or re-explain stable product behavior

### BA-018 Source-type-aware Jira publish handling

- Goal: Handle project source materials differently during Jira publish based on the source type instead of treating everything like a file attachment.
- Scope:
  - preserve native file formats for uploaded documents, images, and PDFs
  - route hyperlinks, websites, and similar reference-only sources into richer Jira fields where appropriate
  - support writing selected reference links into an `Insights` field instead of attaching them as files
  - distinguish between evidence that should be attached, evidence that should be linked, and evidence that should be summarized
  - avoid low-value `.txt` attachment fallbacks for source types that do not translate well to attachments
- Recommended implementation:
  - add source-type-aware Jira publish rules
  - map publish behavior by source category
  - support configurable field routing for link-based evidence such as `Insights`
- Why this matters:
  - this keeps Jira Product Discovery publish behavior useful and readable instead of flooding the target issue with low-signal attachments

### BA-019 WhatsApp async SME interview MVP

- Goal: Let a PM create a single-SME async session in the app, invite that SME by WhatsApp, and capture the interview transcript back into the linked project session.
- Scope:
  - PM creates the session first in the app
  - PM assigns exactly one SME with one phone number
  - PM sends a WhatsApp invite/link from the app
  - SME interacts only with the agent in WhatsApp for async sessions
  - inbound and outbound WhatsApp messages are persisted to the existing session transcript
  - PM can read the stored async transcript in the app
  - no multi-SME routing; PM creates one session per SME
- Pause and resume rules:
  - async WhatsApp sessions can be paused and resumed by the SME
  - facilitated sessions remain PM-controlled in the app
  - skip and insert-question remain PM-only controls and are not exposed in WhatsApp
- Recommended implementation:
  - add a session-to-SME WhatsApp binding model
  - add PM-side send-invite flow
  - reuse the existing session message store for WhatsApp transcript persistence
  - keep webhook and outbound messaging logic isolated from the rest of the session UI
- Why this matters:
  - this is the fastest path to proving that Expert Agent can conduct real asynchronous SME discovery outside the web app while preserving the current project/session model

## Track 3: After pilot

These items should follow pilot feedback rather than delay it.

### BA-018 Live Confluence sandbox tests

- Goal: Validate page creation or update behavior in a safe Confluence space.
- Scope:
  - safe target space
  - content mapping
  - formatting checks
  - permission failure handling

### BA-019 Live Jira sandbox tests

- Goal: Validate create and update behavior in a safe Jira project.
- Scope:
  - create issue
  - update existing issue
  - invalid issue ID handling
  - invalid project key handling
  - permission failure handling

### BA-020 WhatsApp end-to-end channel tests

- Goal: Validate the messaging channel in realistic flows.
- Scope:
  - inbound message handling
  - session resume
  - media handling
  - voice note transcription

### BA-021 Browser end-to-end workflow automation

- Goal: Validate complete PM flows through the UI.
- Scope:
  - project setup
  - SME assignment
  - session drill-in
  - artifact generation
  - artifact review
  - testing package generation

### BA-022 Output quality heuristics

- Goal: Add stronger automated checks for output quality without replacing human review.
- Scope:
  - weak acceptance criteria detection
  - missing actor/action/outcome patterns
  - likely ambiguity markers
  - missing traceability signals

### BA-023 SME persona library and persona-aware interviewing

- Goal: Let the agent use reusable SME personas to focus interviews on the right domain and avoid irrelevant questioning.
- Scope:
  - reusable SME persona templates
  - project-level SME profiles grounded in persona defaults
  - persona-aware question selection and domain scoping
  - suppression of out-of-scope questions for the wrong SME
  - recommendation to involve a different SME when a gap falls outside current expertise
- Persona parameters:
  - persona name
  - role / title
  - team
  - organization
  - vertical
  - expertise domains
  - operational scope
  - systems touched
  - workflows owned
  - controls / approvals / overrides known
  - reporting / audit responsibilities
  - permissions context
  - common pain points
  - out-of-scope areas
  - preferred terminology / vocabulary

## Suggested execution order

Implement the backlog in this order:

1. BA-001 Seeded end-to-end regression scenario
2. BA-010 Confluence structural fixture tests
3. BA-011 Jira structural fixture tests
4. BA-012 Frontend workspace smoke tests
5. BA-013 Review workflow regression
6. BA-014 Artifact structure quality assertions

## Definition of ready for pilot

The automation baseline is ready for pilot when:

- all Track 1 items are complete or intentionally waived
- automated regressions pass consistently
- Confluence and Jira structural validation is in place
- major workflow breakage would be caught before a pilot run

## Recommended owner split

Suggested ownership for implementation:

- backend and service regression: engineering
- frontend smoke tests: engineering
- artifact quality heuristics: product plus engineering plus QE input
- live integration sandbox tests: engineering with product validation
