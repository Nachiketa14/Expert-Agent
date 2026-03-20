# Expert Agent System Specification

## Objective

Build a stateful, multi-session product discovery system that captures knowledge from subject matter experts, synthesizes it into a structured knowledge model, and generates product artifacts such as PRDs, briefs, and epics.

This system is not a simple chatbot. It must support ongoing discovery across multiple users, sessions, and inputs, with persistent context and controlled output generation.

## Core System Model

### Project

A project represents a discovery effort such as Cage, Game Studio, or a platform initiative. It contains:

- discovery template
- target outputs
- shared knowledge sources
- SMEs
- sessions
- a unified knowledge model
- generated artifacts

The discovery template should define the structured sections the system is expected to fill over time, such as workflows, rules, constraints, assumptions, dependencies, and objectives.

### Project Types

The system supports more than one project type within the same discovery model. This is not a separate system or a separate workflow engine. It is a configuration of the existing discovery system using the same session model, conversational agent, knowledge model, and output patterns.

#### Full Discovery Project

This is the existing discovery model already described in this specification. It is used for broader product, platform, or business discovery efforts where the goal is to build a fuller understanding of objectives, workflows, rules, dependencies, constraints, and outputs over time.

#### Change Request Discovery Project

A Change Request Discovery Project is a narrowly scoped project used to clarify and structure a customer change request. It is designed for faster intake, tighter questioning, and more standardized output generation when the incoming request is smaller, under-specified, or missing important business context.

Required inputs:

- customer change request as raw input
- PM narrative or current understanding
- clarification questions or hypotheses
- supporting documents or notes

Optional input:

- target Jira issue ID when an existing issue should be updated

Behavior:

- uses the same session model, including async SME interaction, PM-facilitated sessions, and transcript ingestion
- uses the same conversational agent
- applies a more structured questioning approach focused on completeness and clarity
- emphasizes business intent, scope, constraints, dependencies, and acceptance criteria

Output:

- structured change request content suitable for a Jira description
- includes business need, requested change, rationale, constraints, dependencies, and acceptance criteria

This project type should be treated as a lighter-weight configuration of the existing discovery system. It uses the same knowledge model, session engine, and interaction patterns, but narrows the scope so smaller requests can be clarified and prepared for downstream product and development intake more efficiently.

### Subject Matter Expert

Each SME is a contextual contributor with:

- name
- role
- title
- organization
- contact methods
- pasted context such as LinkedIn, resume, or notes
- defined scope describing what they should focus on

The SME profile must influence how the agent asks questions.

### Session

A session is a unit of interaction with an SME.

Requirements:

- sessions are stateful and persistent
- an SME can start a session
- an SME can pause and save
- an SME can resume later
- an SME can explicitly submit when complete
- multiple sessions per SME must be supported
- sessions may be async, live, or transcript-based

Sessions are not artifacts. They are evidence-gathering units that contribute to the shared project knowledge model.

### Shared Knowledge Sources

Projects must support uploading and storing:

- documents
- transcripts
- notes
- other discovery source materials

These sources are used to inform questioning and synthesis.

### Knowledge Model

The knowledge model is the core system output. All inputs must be synthesized into a structured representation including:

- business objectives
- workflows
- business rules
- constraints
- dependencies
- assumptions
- glossary terms

This model must persist and evolve across sessions.

### Outputs

Artifacts are generated from the knowledge model.

Requirements:

- generation is triggered by the PM, not automatic
- after a facilitated session, the system should prompt:
  - `Do you want to update project artifacts?`
- outputs include:
  - product brief
  - PRD draft
  - SOW-style output when relevant
  - epics and stories
  - engineering and QE handoff outputs

## Interaction Model

## Experience and Interaction Model

The system must support a structured but flexible user experience that enables both product managers and subject matter experts to participate in an ongoing discovery process. The interface should prioritize clarity, continuity, and ease of interaction over rigid workflows.

### PM Workspace

The primary interface for product managers is a split-view workspace.

Structure:

- left panel for navigation and project elements
- main panel for the active content area

The left panel must include:

- project overview
- SMEs
- sessions
- knowledge model
- outputs
- source materials

The main panel displays the selected content and supports drill-in to detailed views.

The workspace must allow the PM to:

- move easily between SMEs, sessions, and outputs
- monitor discovery progress across contributors
- access both conversational data and structured knowledge

### SME Interaction Experience

The SME experience must be a hybrid between conversational chat and guided interview.

Requirements:

- interaction should feel like a natural conversation with a knowledgeable domain peer
- the agent asks one question at a time
- follow-up questions adapt based on responses
- the system guides the SME through topics without enforcing rigid forms

Session capabilities:

- start session
- pause session
- resume session later
- explicitly submit session when complete

The SME should always feel:

- guided, but not constrained
- conversational, but purposeful

### Session Visibility and Management

The system must support visibility into all sessions for each SME.

The PM should be able to:

- view all sessions associated with an SME
- see session status such as in progress, paused, or submitted
- identify the interaction mode such as async, facilitated, or transcript

Session history must be persistent and accessible.

### Knowledge Representation

The system must present both conversational and structured views of discovery.

The PM must be able to:

- view raw conversations and transcripts
- view structured knowledge derived from those inputs

Structured knowledge should include:

- workflows
- business rules
- constraints
- dependencies
- assumptions
- glossary terms

The structured view should update as new information is captured across sessions.

### Output Interaction

Outputs must be accessible within the workspace and linked to the knowledge model.

Requirements:

- outputs are generated on demand by the PM
- outputs can be revisited and regenerated as knowledge evolves
- outputs should reflect the current state of the knowledge model

### Navigation and Flow

The system must support multiple valid entry points depending on user intent.

A PM may:

- start or continue discovery sessions
- review SME activity
- generate or refine outputs
- explore the knowledge model

No single workflow path should be enforced. The system must allow flexible navigation based on the stage of discovery.

### Design Principles

- prioritize continuity across sessions and interactions
- support both conversational and structured understanding
- allow flexible entry points and workflows
- guide users without over-constraining them
- maintain alignment with business-level thinking and avoid unnecessary technical depth

### Interview Modes

The system must support:

1. Async SME interaction
2. PM-facilitated discovery session
3. Transcript ingestion

#### Async SME Interaction

- SME accesses the system independently through a web link with access control
- the agent conducts the interview over time
- the SME can pause, resume, and submit
- session state persists across visits
- this is a primary operating mode

#### PM-Facilitated Discovery Session

- PM and SME interact with the agent together
- PM may guide the conversation live
- session can end with a prompt to update project artifacts

#### Transcript Ingestion

- uploaded transcripts are processed into structured knowledge
- transcript-derived knowledge should be attributed and folded into the same project model

### Messaging Integration

The system must support a lightweight messaging-based interaction mode such as WhatsApp.

Requirements:

- SMEs can receive and respond to questions via messaging
- messages are treated as inputs into the session engine
- session state is maintained outside the messaging channel
- messaging is a thin communication layer, not a separate workflow engine

### Interview Behavior

The agent must:

- ask one question at a time
- adapt follow-up questions based on responses
- respect SME scope
- use the project template to guide questioning
- incorporate knowledge from uploaded materials
- stay at business and operational level by default

### Control Model

- async SME sessions run autonomously
- PM does not need to approve every question
- PM can review and intervene if needed as a later enhancement

## Conflict Handling

When conflicting inputs are detected:

- capture both perspectives
- flag the conflict for PM visibility
- attempt resolution through later follow-up sessions when appropriate

## MCP Foundation

The system must establish the foundation for a Model Context Protocol layer by structuring all captured knowledge into a queryable format.

Requirements:

- knowledge must be stored in a structured, retrievable form
- support basic retrieval within a project, such as querying workflows, rules, or constraints
- the architecture must allow future expansion into cross-project and agent-to-agent context sharing

Out of scope for Phase 1:

- full MCP implementation
- cross-project knowledge graph
- external agent integrations

## Guiding Principle

The system must behave as an ongoing discovery process, not a one-time interaction. It should accumulate knowledge across sessions and contributors, improving the completeness and quality of outputs over time.

## Phase 1 Scope

Phase 1 must support the full core discovery workflow across both PM and SME interactions.

### Required Journeys

#### 1. PM Discovery Project Setup

- create and configure a discovery project
- define the discovery template
- define target outputs
- add SMEs with scoped context
- upload supporting documents and source materials

#### 2. Async SME Discovery Session

- PM sends the SME a web link with access control
- SME can access the agent independently
- SME can start, stop, save, resume, and submit the session
- session state persists across visits
- this is a primary Phase 1 mode

#### 3. PM-Facilitated Discovery Session

- PM and SME interact with the agent together
- PM may guide the conversation live
- session can end with a prompt to update project artifacts

### Phase 1 Requirements

- support multiple sessions per SME
- preserve session state across sessions
- capture knowledge into a shared project knowledge model
- generate artifacts only when triggered by the PM
- support transcript ingestion as source material
- keep interaction natural and business-oriented

## Current Build Gap Analysis

This section compares the current implementation in the repository to the target system described above.

### Implemented or Mostly Implemented

- conversational interview framework with role-aware behavior
- business-oriented questioning with casino-specific tuning
- document and transcript-style ingestion support
- audio transcription support
- WhatsApp webhook integration as a messaging channel
- Docker packaging
- persistent storage for SME profiles, sessions, projects, and project documents
- reusable artifact templates for PRD, SOW, and downstream requirements

### Partially Implemented

- project model
  - projects and project documents exist in storage
  - project setup is not yet fully exposed and completed in the UI
- session model
  - sessions are stored and reused
  - explicit start, pause, resume, submit lifecycle is not yet fully implemented
- knowledge model
  - knowledge is being accumulated in storage and prompts
  - there is not yet a formal persisted knowledge-model schema
- PM-controlled artifact generation
  - output templates exist
  - explicit PM-triggered artifact update workflow is not yet fully built
- conflict handling
  - conflicting information can be preserved conceptually
  - explicit conflict detection and follow-up scheduling are not yet fully implemented
- MCP foundation
  - the architecture direction is documented
  - no working MCP interface exists yet

### Not Yet Implemented

- glossary generation and glossary persistence
- formal project discovery template editor
- explicit access-controlled SME session links
- full async session lifecycle management
- explicit PM-facilitated session workflow with artifact update prompt
- formal knowledge retrieval layer within a project
- cross-session conflict resolution workflow
- OneDrive and additional enterprise source connectors
- full MCP layer and agent-to-agent querying

## Recommended Next Build Priorities

1. Formalize the project and session lifecycle in the UI and backend
2. Define and persist the knowledge model as a first-class structure
3. Add PM-triggered artifact update flow
4. Add glossary capture
5. Add within-project retrieval and query support as the first step toward MCP
