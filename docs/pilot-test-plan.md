# Pilot Test Plan

## Purpose

This pilot test plan is intended to confirm that the Expert Agent can support an end-to-end discovery workflow with real business users, real source materials, and downstream-ready outputs.

The pilot is not only a product demo. It is a structured validation of:

- project setup and session management
- SME participation across multiple sessions and modes
- knowledge capture and synthesis
- artifact generation and review
- Confluence and Jira integration use cases
- downstream readiness for engineering and QE

## Pilot objectives

The pilot should confirm that the system can:

- support a PM-led discovery project from setup through outputs
- support async and facilitated SME sessions with persistent state
- ingest source materials such as documents and transcripts
- maintain a usable project knowledge model over time
- generate structured artifacts that are useful to product, engineering, and QE
- support smaller change request discovery work as well as fuller discovery projects
- move content cleanly into Confluence and Jira workflows when needed

## In scope

The pilot covers:

- Full Discovery Project workflow
- Change Request Discovery Project workflow
- PM workspace usage
- SME intake and project assignment
- async web session flow
- PM-facilitated session flow
- transcript and document ingestion
- knowledge model updates and provenance
- artifact generation, decomposition, review, and testing package generation
- Confluence-related ingestion and output preparation
- Jira-related change request intake and output preparation

## Out of scope

Unless intentionally added to the pilot, this plan does not assume:

- production rollout
- external customer-facing deployment
- cross-project knowledge sharing
- full MCP agent-to-agent integration
- live production Confluence or Jira writeback automation

## Pilot roles

Recommended pilot participants:

- Product Manager
- 2 to 4 SMEs
- Engineering reviewer
- QE reviewer
- optional support or customer success participant for change request discovery

## Required pilot inputs

Prepare the following before execution:

- one Full Discovery Project candidate
- one Change Request Discovery Project candidate
- at least 2 SME profiles with scoped expertise
- one transcript or meeting notes file
- one source document such as SOP, report sample, or product note
- one Confluence page URL to use as ingestion/reference input
- one Confluence destination location or page URL for output validation
- one Jira project key
- one target Jira issue ID for change request update testing, if applicable

## Recommended pilot data sheet

Capture these values before execution so test cases can be run consistently:

- Full Discovery Project name:
- Change Request Discovery Project name:
- SME 1 name and role:
- SME 2 name and role:
- Async session SME:
- Facilitated session SME:
- Transcript file path:
- Source document file path:
- Confluence ingestion page URL:
- Confluence output space or page URL:
- Jira project key:
- Jira target issue ID:

## Test approach

The pilot should be executed in five passes:

1. Core workflow validation
2. Knowledge and artifact quality validation
3. Confluence integration validation
4. Jira integration validation
5. Stakeholder review using the artifact rubric

## Success criteria

The pilot is successful if all of the following are true:

- at least one Full Discovery Project is completed through artifact generation
- at least one Change Request Discovery Project is completed through intake-ready output
- multiple sessions are completed across more than one interaction mode
- knowledge entries persist with visible provenance
- artifacts can be reviewed and scored in the workspace
- generated outputs are judged usable by product, engineering, and QE with documented edits
- Confluence-related inputs and outputs can be validated with no major structure loss
- Jira-oriented change request output is complete enough for development intake

## Exit criteria

Before closing the pilot, capture:

- completed test case results
- defects and workflow gaps
- artifact review notes
- QE automation-readiness observations
- recommended changes to artifact structure or granularity
- go, revise, or no-go recommendation for broader rollout

## Deliverables from the pilot

At the end of the pilot, the team should have:

- executed test results
- reviewed artifacts
- a list of defects or enhancement requests
- a prioritized tuning list for prompts, templates, and outputs
- a recommendation on whether the system is ready for a broader internal rollout
