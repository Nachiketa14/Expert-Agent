# Pilot Test Cases

## How to use this document

These test cases are intended for pilot execution with real project data. Replace placeholder values with the actual pilot inputs before execution.

Each test case includes:

- objective
- exact input or source being used
- execution steps
- expected result
- evidence to capture

## Environment and reference data

Use these fields before running the test set:

- Full Discovery Project name: `[enter project name]`
- Change Request Discovery Project name: `[enter project name]`
- SME 1: `[name / role]`
- SME 2: `[name / role]`
- Transcript source: `[file path or title]`
- Source document: `[file path or title]`
- Confluence ingestion page URL: `[insert Confluence page URL]`
- Confluence output target: `[insert Confluence page URL or space link]`
- Jira project key: `[insert Jira project key]`
- Jira target issue ID: `[insert issue ID, for example ABC-123]`

## Core workflow tests

### TC-001 Full Discovery Project setup

- Objective: Confirm that a PM can create a Full Discovery Project with the expected metadata.
- Input used: Full Discovery Project name, discovery template, target outputs.
- Steps:
  1. Create a new project.
  2. Select `Full Discovery Project`.
  3. Enter project name and target outputs.
  4. Save the project.
- Expected result:
  - The project is saved and displayed in the workspace.
  - The project type is stored as `full_discovery`.
  - Project overview is available in the left navigation.
- Evidence to capture:
  - Screenshot of project overview.
  - Saved project metadata.

### TC-002 Change Request Discovery Project setup

- Objective: Confirm that a PM can create a Change Request Discovery Project for narrower intake work.
- Input used: Change Request Discovery Project name, raw customer request summary, Jira target issue ID.
- Steps:
  1. Create a new project.
  2. Select `Change Request Discovery Project`.
  3. Enter the project name.
  4. Enter the current understanding of the change request.
  5. Enter the target Jira issue ID if one exists.
  6. Save the project.
- Expected result:
  - The project is saved and displayed in the workspace.
  - The project type is stored as `change_request_discovery`.
  - The Jira target issue ID is preserved.
- Evidence to capture:
  - Screenshot of project settings.
  - Stored target issue ID value.

### TC-003 SME creation and assignment

- Objective: Confirm that an SME can be created once and associated with a project.
- Input used: SME name, role, title, notes, WhatsApp number if applicable.
- Steps:
  1. Create an SME profile.
  2. Assign the SME to the Full Discovery Project.
  3. Save changes.
- Expected result:
  - The SME appears in the project SME list.
  - The SME remains reusable for other projects.
- Evidence to capture:
  - SME profile record.
  - Project SME roster view.

### TC-004 SME reuse across projects

- Objective: Confirm that one SME can participate in more than one project.
- Input used: Same SME profile from TC-003.
- Steps:
  1. Open the Change Request Discovery Project.
  2. Associate the same SME to that project.
  3. Save changes.
- Expected result:
  - The same SME appears in both project rosters.
  - Project association does not remove the SME from the first project.
- Evidence to capture:
  - Both project SME lists.

### TC-005 Async web session lifecycle

- Objective: Confirm that an SME can start, pause, resume, and submit an async session.
- Input used: Assigned SME and Full Discovery Project.
- Steps:
  1. Create an async session.
  2. Begin answering questions.
  3. Pause or save the session.
  4. Reopen the session later.
  5. Resume and submit it.
- Expected result:
  - Session status changes appropriately across `in_progress`, `paused`, and `submitted`.
  - Prior messages remain available after resume.
- Evidence to capture:
  - Session detail view with status history.
  - Saved message history.

### TC-006 PM-facilitated session

- Objective: Confirm that a PM can run a live facilitated session within the same project.
- Input used: Assigned SME and Full Discovery Project.
- Steps:
  1. Create a facilitated session.
  2. Conduct the session with the SME.
  3. End the session.
  4. Observe the post-session prompt to update project artifacts.
- Expected result:
  - Session is stored with `facilitated` mode.
  - The session is visible in project history.
  - The PM is prompted to update artifacts.
- Evidence to capture:
  - Session detail view.
  - Prompt or artifact update action.

### TC-007 Transcript ingestion

- Objective: Confirm that transcript input can be used as part of discovery.
- Input used: Transcript source file.
- Steps:
  1. Upload the transcript to the project.
  2. Associate it with the relevant project.
  3. Review project knowledge and session context afterward.
- Expected result:
  - The transcript is stored as source material.
  - Relevant knowledge can be tied back to the transcript.
- Evidence to capture:
  - Uploaded source listing.
  - Knowledge entries with transcript provenance.

### TC-008 Document ingestion

- Objective: Confirm that a project can ingest a supporting document such as an SOP or report sample.
- Input used: Source document file.
- Steps:
  1. Upload the document.
  2. Extract or store the content.
  3. Use it during discovery or review.
- Expected result:
  - The document appears in source materials.
  - The content is available for downstream use in knowledge and artifacts.
- Evidence to capture:
  - Source material listing.
  - Any resulting knowledge entries.

## Knowledge and artifact tests

### TC-009 Knowledge provenance

- Objective: Confirm that knowledge entries retain usable provenance.
- Input used: One completed session and one uploaded source document.
- Steps:
  1. Open the Knowledge Model view.
  2. Select entries created during the pilot.
  3. Review provenance fields.
- Expected result:
  - Each entry shows originating session, SME, or source document where applicable.
  - Review status is visible.
- Evidence to capture:
  - Screenshot of knowledge entry details.

### TC-010 Product artifact generation

- Objective: Confirm that the PM can generate product-facing artifacts from project knowledge.
- Input used: Full Discovery Project with completed discovery content.
- Steps:
  1. Generate or refresh the product brief.
  2. Generate or refresh the PRD.
  3. Review the outputs.
- Expected result:
  - Artifacts are updated from current project knowledge.
  - Artifacts move into reviewable state.
- Evidence to capture:
  - Saved artifact output.
  - Artifact status.

### TC-011 Decomposition package generation

- Objective: Confirm that the system can generate epics, user stories, acceptance criteria, and quality flags.
- Input used: Full Discovery Project with generated PRD content.
- Steps:
  1. Trigger decomposition from the Outputs workspace.
  2. Review generated epics.
  3. Review generated stories and acceptance criteria.
  4. Review quality flags.
- Expected result:
  - All decomposition artifacts are created and saved.
  - The outputs are traceable to the same project context.
- Evidence to capture:
  - Generated decomposition artifacts.
  - Quality flags list.

### TC-012 Testing package generation

- Objective: Confirm that QE-oriented outputs can be generated from the same project.
- Input used: Project with stories and acceptance criteria.
- Steps:
  1. Trigger the testing package from the Outputs workspace.
  2. Review test scenarios.
  3. Review test cases.
  4. Review traceability matrix and test gaps.
- Expected result:
  - The testing package is generated and saved as project artifacts.
  - Test gaps reflect missing or weak upstream requirements where applicable.
- Evidence to capture:
  - Generated test artifacts.
  - Any identified test-readiness gaps.

### TC-013 Artifact review rubric execution

- Objective: Confirm that artifacts can be reviewed using the rubric inside the workspace.
- Input used: At least one generated artifact.
- Steps:
  1. Open an artifact in Outputs.
  2. Enter reviewer name.
  3. Score business clarity, completeness, granularity, ambiguity, traceability, delivery usefulness, and QE automation readiness.
  4. Save review notes.
- Expected result:
  - Review feedback is stored with the artifact.
  - Scores and notes remain available for later review.
- Evidence to capture:
  - Saved review entry.

## Confluence integration tests

These cases assume Confluence is being used as either a source input, an output destination, or both.

### TC-014 Confluence page ingestion as discovery source

- Objective: Confirm that a Confluence page can be used as a defined project source.
- Input used: Confluence ingestion page URL `[insert page URL]`
- Steps:
  1. Record the Confluence page URL in the project source materials or intake notes.
  2. Use that page as the named reference source during discovery or artifact review.
  3. Verify that the page is represented in project source context.
- Expected result:
  - The Confluence page is clearly identified as a source input.
  - The project can trace relevant findings back to that source reference.
- Evidence to capture:
  - Stored Confluence page URL.
  - Knowledge or artifact references tied to that source.

### TC-015 Confluence-linked output validation for PRD

- Objective: Confirm that PRD output can be validated against an intended Confluence destination.
- Input used: Confluence output target `[insert destination page URL or space link]`
- Steps:
  1. Generate the PRD artifact.
  2. Compare its heading structure and section order against the Confluence destination expectations.
  3. Validate whether it is ready to be pasted, exported, or mapped into the destination.
- Expected result:
  - The PRD structure is clean enough for Confluence publication.
  - No major section loss or formatting ambiguity exists.
- Evidence to capture:
  - PRD output.
  - Destination link.
  - Review notes on structure fit.

### TC-016 Confluence-linked output validation for brief or SOW

- Objective: Confirm that summary-style outputs can be prepared for Confluence publication.
- Input used: Confluence output target `[insert destination page URL or space link]`
- Steps:
  1. Generate or refresh the brief or SOW-style artifact.
  2. Compare the artifact structure to the intended Confluence page format.
  3. Validate section readiness for downstream publishing.
- Expected result:
  - The artifact is usable as a Confluence-ready draft.
  - Required sections are present and readable.
- Evidence to capture:
  - Artifact output.
  - Reviewer notes on publish readiness.

### TC-017 Confluence source-to-output traceability

- Objective: Confirm that content derived from a Confluence source can be traced into outputs.
- Input used: Confluence ingestion page URL and a generated artifact.
- Steps:
  1. Ingest or reference the Confluence source page.
  2. Generate an artifact.
  3. Review whether artifact content can be traced back to the source material through knowledge or provenance.
- Expected result:
  - At least some artifact content is traceable through the knowledge model to the Confluence source.
- Evidence to capture:
  - Source reference.
  - Related knowledge entry.
  - Related artifact excerpt or note.

## Jira integration tests

These cases focus on change request discovery and downstream intake readiness.

### TC-018 Change request intake with raw request and PM narrative

- Objective: Confirm that a Change Request Discovery Project captures the right intake inputs.
- Input used:
  - raw customer change request text
  - PM narrative or current understanding
  - clarification hypotheses
- Steps:
  1. Create a Change Request Discovery Project.
  2. Enter the raw request, PM narrative, and clarifying assumptions.
  3. Run discovery using the structured questioning flow.
- Expected result:
  - The project captures the intake material clearly.
  - Discovery focuses on business need, scope, constraints, dependencies, and acceptance criteria.
- Evidence to capture:
  - Project setup content.
  - Resulting knowledge entries.

### TC-019 Jira target issue update readiness

- Objective: Confirm that the project can be tied to an existing Jira issue for update-oriented change intake.
- Input used: Jira target issue ID `[insert issue ID, for example ABC-123]`
- Steps:
  1. Enter the target issue ID on the Change Request Discovery Project.
  2. Complete discovery.
  3. Generate the structured change request output.
  4. Compare the output to what would be needed to update the target issue.
- Expected result:
  - The target issue ID remains associated with the project.
  - The generated output is usable to update that Jira issue.
- Evidence to capture:
  - Stored target issue ID.
  - Generated change request output.

### TC-020 Jira-ready change request content quality

- Objective: Confirm that change request output is complete enough for Jira intake.
- Input used: Change Request Discovery Project output.
- Steps:
  1. Generate the structured change request artifact.
  2. Review whether it includes:
     - business need
     - requested change
     - rationale
     - constraints
     - dependencies
     - acceptance criteria
  3. Review the output with product and engineering stakeholders.
- Expected result:
  - The output is complete enough to be consumed as a Jira description or intake payload.
- Evidence to capture:
  - Generated change request artifact.
  - Stakeholder review notes.

### TC-021 New Jira issue creation readiness

- Objective: Confirm that generated output is suitable even when there is no existing target issue.
- Input used: Change Request Discovery Project without a Jira target issue ID.
- Steps:
  1. Create a change request project without entering a target issue ID.
  2. Complete discovery.
  3. Generate structured output.
  4. Review whether the content is suitable for creating a new Jira issue.
- Expected result:
  - The artifact stands on its own and can be used to create a new issue.
- Evidence to capture:
  - Generated output.
  - Reviewer notes on issue-creation readiness.

### TC-022 Jira decomposition readiness

- Objective: Confirm that downstream story and acceptance criteria outputs are suitable for Jira decomposition.
- Input used: Decomposition artifacts from a project.
- Steps:
  1. Generate epics, stories, and acceptance criteria.
  2. Review whether each item is appropriately scoped and readable for Jira entry.
  3. Review whether quality flags call out missing information before issue creation.
- Expected result:
  - Generated content can be used for Jira planning with manageable editing.
  - Known gaps are visible before work intake.
- Evidence to capture:
  - Decomposition artifacts.
  - Quality flags.

## Pilot completion tests

### TC-023 End-to-end full discovery project

- Objective: Validate the entire flow for one Full Discovery Project.
- Input used:
  - project setup
  - at least 2 SMEs
  - at least 2 sessions
  - at least 1 uploaded source
- Steps:
  1. Run the project through setup, sessions, knowledge capture, artifact generation, review, and testing package generation.
- Expected result:
  - The full project completes end to end.
- Evidence to capture:
  - Project artifact chain.
  - Review results.

### TC-024 End-to-end change request discovery project

- Objective: Validate the narrower intake flow for a change request project.
- Input used:
  - raw change request
  - PM narrative
  - optional Jira target issue ID
- Steps:
  1. Run the project through setup, clarification, structured output generation, and review.
- Expected result:
  - The change request project produces intake-ready content without requiring a separate workflow.
- Evidence to capture:
  - Final structured change request output.
  - Stakeholder review notes.

## Result tracking

Use the following execution result values for each test case:

- `Pass`
- `Pass with edits`
- `Fail`
- `Blocked`

For each failed or blocked case, capture:

- issue summary
- likely root cause
- severity
- recommended next action
