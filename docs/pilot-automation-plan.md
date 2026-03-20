# Pilot Automation Plan

## Purpose

This document defines what should be automated before the pilot, what should remain manual during the pilot, and what can be automated after the pilot once the workflows and artifact expectations are more stable.

The goal is to automate as much of the system behavior as possible while keeping human review focused on the areas where judgment matters most.

## Automation strategy

Use three layers of validation:

1. Automated regression testing for system behavior
2. Automated structural validation for generated outputs and integrations
3. Human review for UX, conversational quality, and artifact usefulness

## Recommended target split

For pilot readiness, a practical target is:

- `80 to 90 percent automated` for application behavior and workflow correctness
- `10 to 20 percent manual` for conversation quality, UX judgment, and artifact quality review

## Automate before the pilot

These are the highest-value automation targets because they validate whether the product works at all.

### 1. Core project workflow

Automate tests for:

- creating a Full Discovery Project
- creating a Change Request Discovery Project
- saving `project_type`
- saving `target_issue_id`
- retrieving project-scoped workspace data

Why:

- these behaviors define the top-level product model

### 2. SME and project association

Automate tests for:

- creating SME profiles
- assigning SMEs to a project
- reusing one SME across multiple projects
- ensuring project views only show project-associated SMEs

Why:

- this is a core architectural rule and a common regression risk

### 3. Session lifecycle

Automate tests for:

- creating sessions
- session mode handling
- session status changes
- pause and resume behavior
- submit behavior
- multiple sessions within one project
- multiple session modes within one project

Why:

- sessions are a core unit of the system

### 4. Source ingestion

Automate tests for:

- document upload
- transcript upload
- audio transcription where feasible with stubs or fixtures
- project-scoped source material storage

Why:

- ingestion is essential to the discovery workflow

### 5. Knowledge model behavior

Automate tests for:

- knowledge entry creation
- provenance fields
- review status fields
- source session linkage
- source document linkage
- source SME linkage

Why:

- the knowledge model is the foundation for downstream outputs

### 6. Artifact generation

Automate tests for:

- product brief generation
- PRD generation
- artifact refresh behavior
- artifact review status updates

Why:

- the PM-controlled output model should not regress

### 7. Decomposition outputs

Automate tests for:

- epic generation
- story generation
- acceptance criteria generation
- quality flag generation

Why:

- these outputs are the bridge between discovery and testing

### 8. Testing package outputs

Automate tests for:

- test scenario generation
- test case generation
- traceability matrix generation
- test gap generation

Why:

- this is the main downstream proof point for QE readiness

### 9. Retrieval layer

Automate tests for:

- project context manifest retrieval
- project-scoped context querying
- no-match and weak-match behavior

Why:

- this validates the MCP foundation and shared context boundary

### 10. Review workflow persistence

Automate tests for:

- rubric feedback storage
- reviewer name and note persistence
- score persistence
- repeated review behavior

Why:

- review feedback becomes part of the tuning loop for the pilot

### 11. Frontend smoke tests

Automate at least basic UI checks for:

- workspace load
- project navigation
- session drill-in
- knowledge view load
- outputs actions
- settings drawer open behavior

Why:

- these confirm that core PM workflows are reachable without relying only on backend tests

## Automate before the pilot if time allows

These are valuable, but not as critical as the core workflow automation.

### 12. Confluence-related structural validation

Automate checks for:

- storing and retrieving a Confluence page URL as a project source
- validating that a generated PRD or brief matches expected Confluence heading structure
- confirming source-to-output traceability where Confluence is a named source

Recommended approach:

- use fixed test URLs and structured fixtures
- do not rely on production Confluence connectivity for core regression

### 13. Jira-related structural validation

Automate checks for:

- storing and retrieving `target_issue_id`
- validating change request output completeness
- validating change request output fields needed for Jira description content
- validating decomposition output structure for Jira-ready planning

Recommended approach:

- validate payload structure and required content
- do not depend on live Jira writes to prove the workflow logic

### 14. End-to-end seeded project test

Automate at least one seeded end-to-end scenario that:

- creates a project
- adds SMEs
- creates sessions
- ingests sources
- creates knowledge
- generates artifacts
- generates decomposition outputs
- generates testing outputs

Why:

- this is the best regression proof that the product still works as a system

## Manual review during the pilot

These should stay human-reviewed because they depend on judgment, context, or business fit.

### 1. SME interview quality

Review manually:

- whether the questioning sounds natural
- whether the tone feels business-oriented
- whether follow-up questions are helpful
- whether the interaction feels guided but not rigid

### 2. PM workspace usability

Review manually:

- whether the PM can move easily through the workspace
- whether important state is visible
- whether the workflow feels intuitive

### 3. Artifact quality

Review manually using the rubric:

- business clarity
- completeness
- granularity
- ambiguity control
- traceability
- delivery usefulness
- QE automation readiness

### 4. Leadership usefulness

Review manually:

- whether briefs and summary outputs are actually useful to leadership
- whether the content feels too generic, too technical, or too thin

### 5. QE readiness judgment

Review manually:

- whether acceptance criteria are strong enough to support automation
- whether generated test artifacts would actually help QE
- whether gaps are being surfaced early enough

## Automate after the pilot

These are good next-wave automation targets once the pilot stabilizes the product shape.

### 1. Confluence sandbox or integration tests

Automate:

- create or update page flows in a safe test space
- content mapping checks
- formatting preservation checks
- failure handling for invalid permissions or targets

### 2. Jira sandbox or integration tests

Automate:

- create issue flow
- update existing issue flow
- invalid issue ID handling
- invalid project key handling
- permission failure handling

### 3. WhatsApp channel end-to-end tests

Automate:

- inbound message handling
- session resume behavior
- media handling
- transcript creation from voice notes

### 4. Browser-based end-to-end tests

Automate:

- PM workspace workflows
- session drill-in interactions
- output review actions
- project type setup paths

Recommended tools:

- Playwright or equivalent browser automation

### 5. Artifact quality heuristics

Automate limited structural quality checks for:

- missing sections
- empty acceptance criteria
- missing dependencies
- weak traceability
- obvious placeholder or low-information outputs

This should complement, not replace, human review.

## What should not be fully automated

Do not rely on automation alone for:

- conversational quality
- stakeholder confidence in artifact usefulness
- whether a generated output sounds credible in your organization
- whether the level of detail is right for the audience

These should remain part of human pilot review.

## Practical pilot recommendation

Before the pilot:

- automate core behavior
- automate structural output checks
- automate seeded end-to-end flow where practical

During the pilot:

- use humans for UX and artifact review
- capture defects and tuning needs

After the pilot:

- add external-system integration automation
- add browser end-to-end coverage
- add stronger output-quality heuristics

## Recommended next implementation work

If the goal is pilot readiness, prioritize automation in this order:

1. end-to-end seeded project regression
2. Confluence structural fixture tests
3. Jira structural fixture tests
4. frontend smoke or browser workflow tests
5. WhatsApp channel end-to-end tests
