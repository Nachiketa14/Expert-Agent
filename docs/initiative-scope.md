# Expert Agent Initiative Scope

## Purpose

Expert Agent is a stateful product discovery and requirements-generation platform designed to help product management scale with AI-enabled delivery. It captures knowledge from subject matter experts, organizes that knowledge into a persistent project model, and generates structured outputs for product, engineering, and QE.

This is not a one-time interview bot. It is an ongoing discovery system that supports multiple projects, multiple contributors, multiple sessions, and multiple downstream artifact types.

## Scope

The initiative includes:

- project-based discovery workspaces
- project setup with type, operator organizations, verticals, and business context
- SME profiles with reusable business context and project-specific scope
- persistent multi-session discovery across async, facilitated, transcript, and messaging channels
- shared source-material ingestion including notes, transcripts, uploaded files, and Confluence references
- a structured knowledge model covering workflows, rules, constraints, dependencies, assumptions, and glossary terms
- PM-controlled artifact generation and refresh
- decomposition into epics, stories, acceptance criteria, and quality flags
- QE-oriented output generation including test scenarios, test cases, traceability, and test-readiness gaps
- a project-scoped retrieval layer that establishes the foundation for future MCP access

## Project Types

The platform supports two project types within the same system:

### Full Discovery Project

Used for broader product, platform, or operational discovery where the goal is to build a fuller view of workflows, rules, dependencies, constraints, and decision context over time.

### Change Request Discovery Project

Used for smaller, under-specified customer or operator change requests that need structured clarification before intake. This mode uses the same session model and knowledge model, but applies tighter questioning and produces more standardized downstream content.

## Core Workflow

Phase 1 workflow is:

1. A PM creates a discovery project and defines its context.
2. SMEs are associated to that project with role, expertise, scope, and contact context.
3. Discovery sessions collect information over time through one or more modes.
4. Source materials are added to strengthen context and reduce rework.
5. The system synthesizes those inputs into a persistent knowledge model.
6. The PM triggers artifact generation, review, refinement, decomposition, and testing outputs as needed.

## Primary Outputs

The system is intended to generate and maintain:

- product briefs
- PRDs
- SOW-style outputs
- discovery summaries
- change request summaries
- epics
- user stories
- acceptance criteria
- quality flags
- test scenarios
- test cases
- requirement-to-test traceability
- test-readiness gaps

## Intended Users

Primary users:

- product managers

Contributors:

- product
- operations
- table games
- cage operations
- finance
- compliance
- marketing
- player development
- analytics
- engineering
- architecture
- QE
- support
- customer success

## Value

The initiative is intended to:

- increase product throughput
- improve consistency of discovery and requirements outputs
- reduce rework caused by incomplete intake
- expand participation in discovery beyond product management
- improve downstream readiness for engineering and QE
- make discovery knowledge persistent and reusable across projects

## What Product Team Testing Should Focus On

Product team evaluation should focus on:

- whether the workflow matches how PMs actually start and manage discovery
- whether SME setup captures the right context with the right level of effort
- whether the questioning feels useful and appropriately business-oriented
- whether outputs have the right structure and granularity
- whether change request discovery feels distinct enough without becoming a separate system
- whether the decomposition and QE outputs are strong enough to support real downstream use
