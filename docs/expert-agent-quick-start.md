# Expert Agent Quick Start

## What Expert Agent Is

Expert Agent is a project-based discovery workspace for product teams.

Use it to:

- frame a discovery effort
- collect input from SMEs
- attach source materials
- build reusable project knowledge
- generate structured product, engineering, and QE outputs

## Fastest Good Workflow

If you want the shortest path to using the app well, use this sequence:

1. Create a project and write a clear Summary.
2. Add the SMEs who should inform the work.
3. Add the best existing source materials.
4. Run one discovery session.
5. Review the Knowledge tab for gaps.
6. Generate outputs.
7. Publish only after review.

## Step 1: Create The Project

Choose the right project type:

- `Full Discovery Project` for broader feature or workflow discovery
- `Change Request Discovery Project` for smaller intake clarification and Jira Product Discovery-oriented work

In the project Summary, describe:

- the business problem or requested change
- who is affected
- why it matters now

Do not use the project Summary for a full PRD.

## Step 2: Add SMEs

Add the people whose input should shape the work.

Use personas when helpful:

- selecting a persona shows a shared template
- `Apply persona defaults` copies the template into the editable SME fields
- the shared persona template itself is not edited from this screen

Best practice:

- include business or operations SMEs early
- add architecture, compliance, support, or QE SMEs when downstream quality matters

## Step 3: Add Sources

Use the Sources tab to add evidence the agent should stay grounded in.

Good source types:

- notes
- transcripts
- uploaded files
- Jira issues
- Confluence pages
- websites

The better the source set, the less the agent has to infer.

## Step 4: Run Sessions

Use the Sessions tab to gather discovery input.

Main choices:

- `Async`: SME answers over time
- `Facilitated`: PM drives the session live
- `Transcript ingestion`: capture existing transcript material

Channel choices:

- `Web`: the session happens inside the Expert Agent app
- `WhatsApp` or `Teams`: async external-channel sessions

What belongs in Session Summary:

- a short working brief
- why the session exists
- what it should clarify

Example:

`Review current approval workflow and exception handling for cage supervisors so we can sharpen scope and risks.`

## Step 5: Review Knowledge

Do not skip the Knowledge tab.

Use it to check:

- what has already been captured
- which workflows and business rules are clear
- which constraints, dependencies, and risks exist
- what open questions or conflicts remain

If knowledge still looks thin, run another session before trusting the outputs.

## Step 6: Generate Outputs

Use the Outputs tab to refresh and review the current artifacts.

Common actions:

- `Update artifact` to regenerate from the latest project knowledge
- `Preview` to inspect current content
- `Download` to save a Markdown copy
- `Publish` when the artifact is ready for an external system

Important:

- PRD publish for full discovery projects goes to Confluence
- change request publish goes to Jira Product Discovery
- epics and stories output is useful for Jira planning, but not currently a native Jira bulk-import file

## How To Get Better Edge Cases

If you want stronger engineering and QE readiness:

1. Run a normal discovery session with an operational SME.
2. Run an architect input session.
3. Include QE or support perspective if possible.
4. Review knowledge gaps before finalizing outputs.

Ask directly about:

- exception paths
- retries
- timeouts
- duplicate requests
- approvals that cannot be bypassed
- failure and recovery behavior

## Best Habits

- keep summaries concise
- keep source materials current
- use multiple sessions instead of overloading one
- review Knowledge before sharing Outputs
- treat publish as the last step

## Read Next

- [Full User Guide](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/docs/expert-agent-user-guide.md)
- [Product Team Summary](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/docs/product-team-summary.md)
