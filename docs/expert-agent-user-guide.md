# Expert Agent User Guide

See also:

- [Quick Start Guide](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/docs/expert-agent-quick-start.md)
- [Docs Index](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/docs/README.md)

## Purpose

Expert Agent is a project-based discovery and requirements workspace for product teams.

It is designed to help a PM or product lead:

- set up a discovery effort with clear business framing
- attach the right subject matter experts to the work
- capture knowledge across multiple sessions and source materials
- build a reusable knowledge model instead of relying on scattered notes
- generate structured outputs for product, engineering, and QE
- support both larger discovery efforts and smaller change-request clarification work

Expert Agent is not meant to be a generic chatbot. It is meant to be a persistent working environment for discovery, clarification, synthesis, and handoff.

## What Expert Agent Is Designed To Do

At a high level, Expert Agent is designed to do five things well:

### 1. Structure discovery work

The app helps define the project, business context, scope, organizations, vertical, and operating areas before discovery starts.

### 2. Capture knowledge from the right people

The app supports SME profiles, persona guidance, and multiple session types so discovery can be grounded in real operational and technical expertise.

### 3. Ground outputs in evidence

Sessions are only one input. The app is also built to use notes, transcripts, documents, Jira issues, websites, and linked references as source material.

### 4. Build reusable project memory

Instead of treating every conversation like a one-off interaction, Expert Agent saves sessions, sources, knowledge, and artifacts inside the project so work can continue over time.

### 5. Produce downstream-ready artifacts

The app can generate structured outputs such as briefs, PRDs, epics, stories, acceptance criteria, and QE-oriented testing artifacts. For some workflows, it can also publish current outputs to external systems such as Confluence or Jira Product Discovery.

## Core Concepts

Before using the app, it helps to understand the main objects in the workspace.

### Project

A project is the container for the whole discovery effort. It holds the business framing, SME roster, sessions, source materials, knowledge, and outputs.

### SME

An SME is a person whose knowledge helps shape the project. SMEs can be associated with personas, scoped to a project, and used in async or facilitated sessions.

### Session

A session is an interview or structured interaction used to gather information. Sessions may be async, facilitated, transcript-based, or architect-input focused.

### Source Material

A source material record is supporting evidence such as notes, transcripts, uploaded documents, Jira issues, websites, or linked Confluence pages.

### Knowledge

Knowledge is the structured layer the app builds from sessions and source materials. This is where findings such as workflows, constraints, dependencies, risks, and open questions become reusable project memory.

### Output

An output is a generated artifact such as a brief, PRD, decomposition artifact, or testing package.

## Project Types

Expert Agent supports two main project modes.

### Full Discovery Project

Use this when the team needs broader discovery across workflows, SMEs, source materials, and structured downstream artifacts.

Typical use cases:

- new features
- larger enhancements
- cross-team discovery
- product definition before engineering handoff

### Change Request Discovery Project

Use this when the team needs to clarify a smaller request and shape it into something more structured and publishable.

Typical use cases:

- under-scoped intake items
- existing Jira change requests that need clarification
- targeted problem statements that need business context, rationale, and acceptance detail

## Recommended Workflow

For most teams, the smoothest path is:

1. Create the project and capture the business framing.
2. Add the SMEs who should inform the work.
3. Add source materials that already exist.
4. Run one or more discovery sessions.
5. Review the Knowledge tab to see what has been captured and what is still missing.
6. Generate outputs.
7. Review, refine, and publish only when the content is ready.

## Workspace Navigation

The left side of the app is the PM workspace navigation area.

It is used to:

- create a new project
- search for an existing project
- filter projects by vertical
- switch between full discovery and change request projects
- select the active project you want to work in

Once a project is selected, the main workspace tabs become the working area for that project.

## Tab-By-Tab Guide

## Overview

The Overview tab is the high-level project summary screen.

Use it to review:

- project summary
- novel features
- later-phase ideas
- business context
- project type
- vertical
- organizations
- operating areas impacted
- creator and collaborators
- project activity and audit details

What this tab is for:

- orienting yourself quickly when you open a project
- checking whether the business framing is still accurate
- confirming whether the current scope matches what discovery should focus on

Best practice:

- keep the summary focused on the problem, requested change, and business intent
- use novel features to highlight what is genuinely new or unusual
- use later-phase features to keep future ideas visible without polluting the current scope

## Project Setup / Edit

Although not a standalone tab, project setup is the form used when creating or editing a project.

Key fields include:

- Project type
- Project name
- Summary
- Novel features
- Potential Later Phase Features
- Creator
- Collaborators
- Organizations
- Vertical
- Operating areas impacted
- Primary operating area
- Business context

What to put in Summary:

- the business problem or requested change
- the workflow or user impact
- why the work matters now

What not to put there:

- a full PRD
- detailed acceptance criteria
- long transcripts or raw notes

What to put in Business context:

- platform assumptions
- known constraints
- environment details
- terminology the agent should stay grounded in

## SMEs

The SMEs tab is where you create and manage subject matter expert profiles for the project.

Use it to:

- add people who should inform discovery
- capture their role, title, organization, and contact details
- define their scope and expertise
- associate them with a persona template when helpful

Persona behavior:

- selecting a persona gives you a shared reference template
- clicking `Apply persona defaults` copies those defaults into the editable SME fields
- if you do not apply the defaults, the persona remains guidance only
- editing the SME does not edit the shared persona template

Best uses for this tab:

- define who should be interviewed
- capture enough context so the agent asks smarter questions
- distinguish business, operational, architecture, compliance, support, and QE perspectives

Best practice:

- add SMEs before running important sessions
- keep each SME’s scope specific
- use personas as a starting point, then tailor the SME record to the actual person

## Sessions

The Sessions tab is where interviews and session-based discovery happen.

It supports multiple session types and modes so the PM can decide how knowledge should be captured.

### What sessions are for

Use sessions to:

- interview SMEs
- capture structured discovery over time
- run PM-led live conversations
- ingest or organize transcript-based findings
- collect architect-focused technical handoff information

### Session workflow fields

Common fields include:

- Session title
- Workflow
- Mode
- Channel
- SME
- PRD pre-read for architect sessions
- Session date and time
- Topic
- Summary

### Session modes

#### Async

Use async when the SME can answer over time instead of in one live working session.

Async can be done in:

- Web
- WhatsApp
- Teams

#### Facilitated

Use facilitated when the PM is driving the conversation live and wants tighter control over the flow.

#### Transcript ingestion

Use transcript ingestion when the source material already exists and should be captured as a session record.

### Session channel

`Web` means the session is handled inside the Expert Agent application.

It does not mean the session is public web content. It simply means the interaction is in-app rather than linked to an external channel like WhatsApp or Teams.

### What belongs in the Session Summary field

The Summary field should be a short working brief for the session.

Good contents:

- why this session exists
- what it is trying to clarify
- what kind of result you want from it

Good example:

`Structured architecture input session grounded by the PRD pre-read and used for engineering handoff.`

Avoid using the Summary field for:

- full notes
- full transcript text
- detailed requirements lists

### Architect input sessions

Architect input sessions are especially useful when you need better engineering handoff quality.

Use them to collect:

- technical requirements
- non-functional requirements
- constraints
- dependencies
- risks
- edge cases
- success criteria

Best practice:

- run at least one architect input session before treating a PRD as handoff-ready
- pair architect input with an operational SME session so both business and technical views are captured

## Sources

The Sources tab is where you add evidence that should ground discovery and outputs.

Supported source types include:

- notes
- transcript
- uploaded document
- Confluence page
- Jira issue
- website
- video link

Use this tab to:

- add background material before sessions start
- preserve artifacts that should remain attached to the project
- import Jira issues as structured source material
- inspect the original content before relying on it

### Why this tab matters

This is the evidence base for the project.

The stronger the source set, the less the agent has to infer or guess.

### Best practice

- add the best existing artifacts early
- use Jira and Confluence links when existing context already lives there
- use titles that make the source easy to find later
- review previews when the original file or page matters

## Knowledge

The Knowledge tab is the project memory and structured synthesis layer.

This is where discovery turns into reusable project understanding.

You may see entries such as:

- workflows
- business rules
- constraints
- dependencies
- assumptions
- open questions
- conflicts

Use this tab to:

- inspect what has already been captured
- spot gaps before generating outputs
- run context retrieval queries against the project

Why this tab matters:

- it helps you verify whether discovery has enough depth
- it reveals whether key information is missing or conflicting
- it provides the structured material used to refresh downstream artifacts

Best practice:

- review this tab before generating important outputs
- treat open questions and conflicts as signals that more discovery is still needed
- do not assume a polished output means the knowledge underneath is complete

## Outputs

The Outputs tab is where structured artifacts are generated, reviewed, downloaded, and sometimes published.

Depending on project type, outputs may include:

- brief
- PRD
- epics
- epics + stories + acceptance criteria
- testing artifacts
- change-request summary content

### What this tab is for

Use Outputs to:

- refresh artifacts from the latest project knowledge
- preview the current artifact content
- download artifacts
- publish eligible artifacts to external systems

### Update artifact

`Update artifact` refreshes the artifact inside the app using the current state of the project knowledge model.

This is the right action when:

- sessions have been added
- sources have changed
- knowledge has been refined
- you want the latest draft before review

### Preview

Use Preview to inspect the current content before sharing or publishing it.

### Download

Use Download when you want a local Markdown copy of the current artifact.

### Publish behavior

Publish means pushing the current artifact into an external destination.

Typical behavior:

- for full discovery projects, PRD publish goes to Confluence
- for change request projects, publish sends current change request content to the target Jira Product Discovery PLAN item

Important note on Jira readiness:

The decomposition outputs are currently useful for Jira planning, but they are not the same thing as a native Jira bulk-upload file for epics and stories. They should be treated as structured planning content unless a specific Jira import/export workflow is added.

## How To Surface Better Edge Cases

If the goal is stronger engineering and QE readiness, use the app intentionally to surface edge cases rather than hoping they appear automatically.

Best approach:

1. Run a normal discovery session with the primary business or operations SME.
2. Add source materials that describe current process, exceptions, and constraints.
3. Run an architect input session focused on failure modes, dependencies, non-functional requirements, and exception paths.
4. Include QE or support perspective when possible.
5. Review the Knowledge tab for open questions, constraints, and conflicts.
6. Generate decomposition and testing outputs, then inspect the test-readiness gaps.

Questions that usually improve edge-case coverage:

- What happens when the normal workflow fails?
- What cannot be bypassed?
- What creates operational risk, audit risk, or support pain?
- What should happen on timeout, duplicate input, retry, partial completion, or conflicting state?
- What should be tested, not just described?

## Practical Tips For PMs

- Start with a clean project summary before you start collecting discovery.
- Add SMEs early so session prompts are better grounded.
- Bring in existing source material before asking the agent to generate outputs.
- Use multiple sessions rather than trying to capture everything in one pass.
- Review Knowledge before trusting Outputs.
- Treat publishing as the final step, not the first step.

## A Good Working Pattern

For a typical feature or discovery effort, a strong working pattern is:

1. Create the project.
2. Add 2-4 relevant SMEs.
3. Add current-state source material.
4. Run one operational session and one architect session.
5. Review knowledge gaps.
6. Generate PRD and decomposition outputs.
7. Generate testing outputs if QE readiness matters.
8. Publish only after review.

## Closing Thought

Expert Agent works best when it is used as a structured product workspace, not as a one-shot prompt box.

The more clearly the project is framed, the better the SMEs are defined, and the better the evidence base is maintained, the stronger the outputs will be for product, engineering, and QE.
