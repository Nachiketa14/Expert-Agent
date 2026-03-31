# Codex Agent Getting-Started Playbook

## Purpose

This playbook is for colleagues who want to start building their own agents in Codex without getting lost in prompt experimentation or overly broad AI ideas.

The goal is not to "build an AI agent" in the abstract. The goal is to turn one repeated team workflow into a grounded, testable, and useful assistant.

## Start With a Narrow Use Case

The best first agents solve one concrete problem for one user type.

Good examples:

- discovery interviewer for a PM
- Jira change-request clarifier
- Confluence draft generator
- QE test-package generator
- support triage summarizer
- documentation ingestion helper

Avoid starting with:

- a general-purpose company assistant
- an agent that tries to know the whole product suite immediately
- a workflow that publishes to several systems before the source-grounding is proven

## First Build Pattern

Use this sequence for every first agent:

1. define the user and repeated task
2. define the evidence sources the agent is allowed to use
3. define the exact output shape
4. define what the agent must not do
5. create a small eval set before expanding scope

If those five things are not clear, the agent is not ready to build.

## What Every Agent Should Have

Every serious Codex agent should have these components:

- a clear mission
- a source-ingestion model
- an interview or reasoning model if the task has gaps
- an output contract
- a regression test path
- a publish or action layer only after the above are stable

## Recommended Team Workflow

### Step 1: Pick a Real Workflow

Each colleague should start with one workflow they already do repeatedly.

Ask:

- what do I do more than once a week?
- what inputs do I always gather?
- what output do I always produce?
- what part of that work is repetitive but still structured?

That becomes the initial agent scope.

### Step 2: Define Allowed Sources

Agents should be grounded in evidence, not vibes.

Common source types:

- uploaded documents
- Jira issues
- Confluence pages
- spreadsheets
- transcripts
- meeting notes
- SOPs
- screenshots or annotated UI references

Best practice:

- treat source materials as evidence
- synthesize from them
- do not dump them raw into outputs

### Step 3: Define the Output Contract

Do not let the first version "write however it wants."

Every artifact should have:

- exact headings
- exact section order
- known placeholders like `TBD` or `Open question`
- forbidden output patterns if needed

This makes the agent:

- easier to review
- easier to test
- easier to publish downstream

### Step 4: Add Gap-Handling Rules

Most useful agents do not just summarize. They detect what is missing.

Good rule pattern:

- state what is known
- state what is missing
- ask the single highest-value next question

For interview-style agents:

- ask one question at a time
- do not repeat back the user's answer
- use domain language instead of PM jargon

### Step 5: Add Evals Early

Do not wait until the agent feels "done" to add tests.

At minimum, create:

- 3-5 representative cases
- required headings
- forbidden patterns
- one or two quality checks

Examples of good checks:

- required sections exist
- no horizontal rules
- no raw spreadsheet noise
- no generic recap openings
- no multiple questions in one interview turn

## Recommended Build Stages

### Stage 1: Grounded Drafting

Goal:

- ingest sources
- produce one useful output

Success looks like:

- the output is coherent
- the output follows the contract
- the output clearly reflects the source material

### Stage 2: Guided Questioning

Goal:

- detect gaps
- ask useful follow-up questions

Success looks like:

- questions feel domain-aware
- questions help close requirement gaps
- the agent does not ramble or restate

### Stage 3: Persistence

Goal:

- save sessions, sources, and outputs over time

Success looks like:

- the user can stop and resume
- the agent keeps project context
- prior evidence remains reusable

### Stage 4: Downstream Publish or Action

Goal:

- push the output somewhere useful

Examples:

- publish to Confluence
- publish to Jira Product Discovery
- generate downloadable artifacts

Success looks like:

- the publish path is deterministic
- users can see where content went
- publish uses the current synthesized output, not stale content

## Team Standards to Adopt Early

To keep the team aligned, standardize these things:

- prompt structure
- source type labels
- output contract pattern
- eval dataset format
- checkpoint habit
- naming convention for agent types and artifact types

Recommended standard:

- one repo doc for core agent instructions
- one shorter in-app prompt for interview mode
- one output-contract file per artifact type
- one local eval runner for regressions

## Best First Agent Categories

These are good candidates for colleagues building their first Codex agents:

### Product

- discovery interviewer
- PRD drafter
- change-request clarifier

### Engineering

- architecture note synthesizer
- integration impact summarizer
- delivery risk extractor

### QE

- test-scenario generator
- acceptance-criteria checker
- traceability package generator

### Operations or Support

- incident-summary helper
- root-cause interview helper
- SOP-to-checklist converter

## What to Avoid Early

Do not start by:

- wiring several external systems at once
- assuming the agent should know the entire product suite without source grounding
- letting outputs be free-form
- skipping evals
- trying to automate final decisions before the draft quality is proven

## Review Checklist for New Agents

Before an agent is shared more broadly, review:

- is the mission narrow and clear?
- are the allowed sources defined?
- is the output contract explicit?
- does the agent handle missing information well?
- does it avoid copying raw source text?
- do we have at least a small eval pack?
- can we explain where the output came from?

## Suggested Rollout for Colleagues

Use a lightweight internal rollout:

1. show one working example agent
2. give each person a starter template
3. ask each person to pick one repeated workflow
4. review scope before they build
5. require a small eval set before the first demo
6. share results and reusable patterns after each agent lands

## Practical Starter Template

When someone begins a new agent, have them fill in:

- User:
- Repeated workflow:
- Inputs:
- Allowed source types:
- Desired output:
- Required headings:
- Must not do:
- First 3 eval cases:
- Success measure:

If they cannot fill this out in 10 minutes, the scope is probably too broad.

## Bottom Line

The best way to help colleagues succeed in Codex is to teach them to build agents like product features:

- narrow scope
- grounded evidence
- explicit outputs
- evals early
- automation later

That approach makes agents easier to trust, easier to improve, and much easier to share across the team.
