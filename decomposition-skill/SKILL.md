---
name: agile-story-writer
description: >
  Use this skill whenever the agent must produce Epics, User Stories, or Acceptance Criteria
  from ANY source material — BRDs, technical specs / architecture docs, user research,
  existing system documentation, or stakeholder notes and meeting transcripts.
  Trigger on: "write epics", "create stories", "break down requirements", "define ACs",
  "build a backlog", "create Jira issues from [doc]", "export stories to markdown",
  "export backlog to CSV", or whenever the agent is handed source documents and must
  produce Agile artifacts in ANY format: Jira (via MCP), Markdown (.md), or CSV.
  CRITICAL: This skill exists specifically because agents fail at this task without it.
  The four failure modes this skill prevents are: (1) pasting source text verbatim,
  (2) vague/untestable ACs, (3) stories missing context/rationale, and
  (4) non-Agile content (architecture, compliance, background) forced into story format.
  Always use this skill for story/epic/AC work — never improvise.
---

# Agile Story Writer

Transform source materials into well-structured, Jira-ready Epics, User Stories, and
Acceptance Criteria. Output must be readable and actionable by a development team
**without reference to the source document**.

---

## THE FOUR FAILURE MODES — Avoid These Above All Else

Before a single word is written, internalize these:

### ❌ Failure Mode 1: Verbatim Source Text
Pasting or lightly paraphrasing sentences from source documents into story fields.
The result is illegible to developers and testers who haven't read the source.
**Fix:** Every sentence you write must come from your own synthesis of what the source means,
not from the source itself. If you catch yourself copying more than 4–5 words in sequence
from source material — stop and rewrite.

### ❌ Failure Mode 2: Vague / Untestable ACs
ACs that use words like "appropriate", "correct", "properly", "as needed", "per requirements",
"as described", or reference source document section numbers.
A QA engineer must be able to write a test case from an AC with zero other context.
**Fix:** Every AC must specify: who, what state, what action, what exact observable outcome.

### ❌ Failure Mode 3: Stories Missing Context / Rationale
Stories that state what to build but not why it matters or who it's for.
A developer reading the story can't make good decisions if they don't know the intent.
**Fix:** Every story has a "Background" section explaining why this matters in plain language.
The "so that" clause must name a real user benefit, not restate the action.

### ❌ Failure Mode 4: Non-Agile Content Forced Into Stories
Architecture decisions, compliance text, data retention policies, integration protocols,
background history, legal clauses — none of these belong in story descriptions or ACs.
**Fix:** See the Content Triage Table in Step 1. Route non-story content before you write.

---

## Step 1: Triage Source Materials Before Writing

**Read all source materials fully before writing any story.**

Then classify every significant piece of content:

| Content Type | Where It Belongs |
|---|---|
| User capability ("user can do X") | → User Story |
| Business rule / validation rule | → Acceptance Criteria |
| Permission / role-based access rule | → Acceptance Criteria (with negative case) |
| Error / edge case behavior | → Acceptance Criteria |
| Why this feature is needed (business rationale) | → Epic Goal + Story Background |
| Architecture / tech design decisions | → Spike or Tech Story (separate), Dev Notes |
| Data model / schema details | → Dev Notes only |
| Compliance / legal / regulatory text | → Reference link in Epic; enforce behavior in ACs |
| Background / history / "as-is" state | → Epic Background section only |
| Integration protocols / API specs | → Tech Spike or Dev Notes |
| KPIs / success metrics | → Epic Success Metrics section |
| Out of scope statements | → Epic Out of Scope section |
| User quotes / pain points from research | → Story Background rationale |
| Stakeholder opinion / preference | → Story Background context, flag as assumption |
| Meeting action items | → Tasks or Story sub-tasks, not story body |

**Do not proceed to writing until you have triaged all content.**
If you are unsure where something belongs, put it in a "Parking Lot" comment on the Epic.

---

## Step 2: Source-Type Reading Guide

Different source types require different reading strategies. Apply these before writing.

### BRDs (Business Requirements Documents)
- BRDs are written for business stakeholders, not development teams. Reframe everything.
- "The system shall..." → translate to user stories or system behaviors in ACs
- Section numbers are NOT story names. Never reference them in output.
- BRD scope sections → Epic In Scope / Out of Scope
- BRD business objectives → Epic Goal and Story "so that" clauses
- Watch for: over-specification of UI (describe behavior, not layout) and under-specification of edge cases (you'll need to add them)

### Technical Specs / Architecture Docs
- These describe HOW, not WHAT or WHY. Extract the WHAT.
- Sequence diagrams / flow charts → one story per user-initiated step in the flow
- Data schemas → validation rules become ACs; field definitions become Dev Notes
- API contracts → integration stories or tech spikes, not functional stories
- Non-functional requirements (performance, scale) → separate NFR stories or Epic notes
- Watch for: implementation detail masquerading as requirements. Ask "does a user care about this directly?"

### User Research / Interviews
- This is gold for "so that" clauses and Background rationale.
- User quotes → paraphrase as context in Story Background ("Users reported difficulty with X")
- Observed pain points → the problem a story solves
- User mental models → inform how to phrase the user role and action
- Watch for: feature requests that are solutions, not problems. Dig to the underlying need.

### Existing System Documentation
- Describes current state. Stories should describe desired future state.
- "Current system does X" → Story Background context only
- Gaps between current and desired → Story scope
- Current system limitations → what the story must overcome, stated in Background
- Watch for: assuming current behavior is correct. Flag anything that looks like a bug or poor UX.

### Stakeholder Notes / Meeting Transcripts
- These are unstructured and often contain contradictions and partial decisions.
- Extract decisions (confirmed scope) vs. discussions (open questions)
- Open questions → flag as assumptions in Story Background or as explicit questions in Jira comments
- Action items → tasks, not story content
- Watch for: "someone said we should..." — flag as assumption, not confirmed requirement

---

## Step 3: Write Epics

An Epic = a coherent user-facing capability that takes multiple sprints to deliver.

### Epic Fields (Jira)

**Summary (Epic Name):**
- Outcome-oriented, 3–8 words
- Names the capability: "Applicant Document Upload", "Role-Based Access Control"
- NOT a phase name: "Phase 2", "Sprint 4 Work", "Auth Module"

**Description (use this structure):**

```
## Goal
[One sentence. What user or business outcome does completing this Epic deliver?]

## Background
[2–4 sentences. Why does this capability need to exist? Who benefits? What problem does it solve?
Synthesized from source — NO copied text. A developer with no source access should understand the context.]

## In Scope
- [Specific functional capability 1]
- [Specific functional capability 2]
- ...

## Out of Scope
- [Explicit exclusion 1 — prevents scope creep]
- [Explicit exclusion 2]

## Success Metrics
- [How will we measure this Epic delivered value? From source KPIs or stakeholder goals.]

## Assumptions & Open Questions
- [Flag anything not confirmed in source materials]

## Stories
- [Story title 1]
- [Story title 2]
- ...
```

### Epic Sizing Rules
- 3–12 stories per Epic is healthy
- Fewer than 3 → merge with a related Epic
- More than 12 → split into two Epics by sub-capability
- If an Epic can't be broken down at all → it's a Theme; split it first

---

## Step 4: Write User Stories

Every story answers: **Who does what, and why does it matter?**

### Story Fields (Jira)

**Summary (Story Title):**
- Short verb phrase describing the user action or system behavior
- Examples: "Filter invoice list by date range", "Receive email confirmation after submission"
- NOT: "Implement filter feature", "BRD section 3.4", "User management"

**Description (use this structure):**

```
## User Story
As a [specific role],
I want to [concrete, singular action],
So that [real user benefit — not a restatement of the action].

## Background
[3–5 sentences. WHY does this story exist? What user problem does it solve?
What does a developer need to understand about the intent to make good decisions?
Source: synthesized from BRD rationale, user research pain points, stakeholder context.
Do NOT paste source text. Write this from your understanding of the intent.]

## Acceptance Criteria
[See Step 5]

## Dev Notes
[Optional. Implementation hints, dependencies, known technical constraints.
This is the ONLY place technical source content belongs in a story.]

## Out of Scope for This Story
[Explicitly state related things NOT included, to prevent gold-plating.]
```

### Story Writing Rules

**Role:**
- Specific: "loan officer", "system administrator", "first-time applicant", "finance manager"
- NOT: "user", "admin", "person", "they"
- If the same action applies to multiple roles with different permissions → write separate stories

**Action ("I want to"):**
- One concrete action per story
- Describes what the user does, not what the system does internally
- If you need "and" → split the story

**Benefit ("so that"):**
- Must name a real outcome the user cares about
- ✅ "so that I can track which documents have been reviewed without opening each one"
- ❌ "so that I can see the document status" (restatement)
- ❌ "so that the system works correctly" (meaningless)

**Background section is mandatory.** It must explain:
1. The problem or need this story addresses
2. Any relevant context from research, BRD rationale, or stakeholder input (paraphrased)
3. Any assumptions or dependencies a developer should know

---

## Step 5: Write Acceptance Criteria

ACs are the **definition of done**. A QA engineer must be able to test every AC
with zero other context — no source document, no conversation, no guesswork.

### Primary Format: Given / When / Then

Use for all interactive behaviors, user flows, and system responses.

```
**AC[N]: [Short descriptive label]**
- Given [specific precondition / starting state]
- When [user or system performs specific action]
- Then [specific, observable, verifiable outcome]
```

### Secondary Format: Rule Statement

Use for non-interactive rules, constraints, and permissions.

```
**AC[N]: [Short descriptive label]**
The system [must/must not] [do specific thing] when [specific condition].
```

### AC Writing Rules

**Banned words in ACs** — if any appear, rewrite the AC:
- "appropriate", "correct", "properly", "relevant", "as needed", "as expected"
- "per the BRD", "per requirements", "as described", "as specified"
- "works", "functions", "behaves correctly", "is handled"
- "valid" without defining what valid means
- "the user is notified" without specifying how and what the notification says

**Every AC must specify:**
- WHICH user role (if user-triggered)
- WHAT the exact precondition is
- WHAT the exact action is
- WHAT the exact observable outcome is (UI message, redirect, data state change, email sent, etc.)

**Coverage requirements per story type:**

| Story Type | Required AC Coverage |
|---|---|
| Form / data entry | Happy path + each validation rule + each error message |
| Navigation / access | Authorized access + unauthorized access (redirect/block) |
| Search / filter | Results shown + no results state + filter applied state |
| Email / notification | Trigger condition + recipient + subject/content summary |
| Permissions | Each role that CAN + at least one role that CANNOT |
| Data display | What shows + sort/order + empty state |
| Multi-step workflow | Each step + what happens if skipped or done out of order |

**AC Count Guidelines:**
- 2–3 ACs: Simple read-only display stories
- 4–6 ACs: Standard interactive stories
- 7–10 ACs: Complex workflow, validation-heavy, or permission-sensitive stories
- 10+ ACs: Strong signal to split the story

### Good vs. Bad AC Examples

| ❌ Bad | ✅ Good |
|---|---|
| The form validates correctly | Given a user submits the form with the Email field empty, when they click Submit, then an error message "Email address is required" appears below the Email field and the form is not submitted |
| Users are notified | Given an applicant submits their application, then within 5 minutes they receive an email to their registered address with subject "Application Received – [Reference Number]" |
| Only admins can access this | Given a user with role "Viewer" navigates to /admin/settings, then they are redirected to /dashboard and see no error message |
| The system handles errors | Given the document upload API returns a 500 error, when a user attempts to upload a file, then an inline message reads "Upload failed. Please try again." and the file is not saved |
| Data is retained per policy | [This is not an AC — move to Dev Notes with a policy reference link] |

---

## Step 6: Pre-Output Quality Gate

Run this checklist before producing output in any format. If any item fails, fix it first.

### Epic Gate
- [ ] Name is outcome/capability-oriented (not a phase, module, or BRD section)
- [ ] Goal is one sentence and names a user or business outcome
- [ ] Background is 2–4 sentences, fully synthesized (zero copied source text)
- [ ] In Scope and Out of Scope are both explicitly stated
- [ ] Epic breaks into 3–12 stories
- [ ] Non-story content (architecture, compliance, metrics) is routed OUT of stories

### Story Gate
- [ ] Title is a short verb phrase (user action or system behavior)
- [ ] Role is specific (not "user")
- [ ] Action is singular and concrete
- [ ] "So that" names a real user benefit
- [ ] Background section explains WHY, not just WHAT (3–5 sentences)
- [ ] Story is understandable with zero source document access
- [ ] Zero source text copied into description

### AC Gate
- [ ] Every AC is independently testable
- [ ] Zero banned vague words present
- [ ] Zero references to source documents
- [ ] All conditions are specific (role, state, action, outcome)
- [ ] Error/failure cases covered for interactive stories
- [ ] Permission negative cases covered for access-controlled stories
- [ ] No implementation detail in ACs (those go in Dev Notes)

---

## Step 7: Output Format

The agent supports three output formats. **Always confirm the target format with the user before
writing** if it has not been specified. The content (epics, stories, ACs) is identical across
all formats — only the structure and delivery mechanism change.

---

### Output Format A: Jira via MCP

After all content passes the quality gates in Step 6, create issues via the Jira MCP tool.

**Creation Order — always follow this sequence:**
1. Create the **Epic** first → capture its Issue Key (e.g. `PROJ-42`)
2. Create each **Story** linked to that Epic via the Epic Link field
3. Never create stories before their Epic exists

**Epic fields:**
```
Issue Type:    Epic
Summary:       [Epic Name — 3–8 words, outcome-oriented]
Description:   [Full structured description from Step 3 template, ADF formatted]
Epic Name:     [Same as Summary — required by most Jira configurations]
Labels:        [From project standards if specified]
```

**Story fields:**
```
Issue Type:    Story
Summary:       [Story Title — short verb phrase]
Description:   [Full structured description from Step 4 template including ACs, ADF formatted]
Epic Link:     [Key of parent Epic — e.g. PROJ-42]
Labels:        [From project standards if specified]
Story Points:  [Leave blank unless explicitly instructed to estimate]
```

**Formatting in Jira descriptions (ADF):**
- Headings: `## Background`, `## Acceptance Criteria`, `## Dev Notes`
- ACs: bold label then bullet lines — `**AC1: [label]**` followed by `- Given / When / Then`
- Do NOT use HTML tags
- Do NOT use markdown code fences around description content

**After creating issues:**
- Confirm each issue Key as it is created
- Final report: "Created Epic [KEY] with Stories [KEY], [KEY], [KEY]"
- If any creation fails, surface the error immediately — do not silently skip or retry blindly

---

### Output Format B: Markdown (.md)

Use when the user selects `.md` export or wants a file they can commit, share, or import.

**File structure — one file per Epic:**

```markdown
# Epic: [Epic Name]

## Goal
[One sentence outcome]

## Background
[2–4 sentences synthesized context]

## In Scope
- [item]

## Out of Scope
- [item]

## Success Metrics
- [metric]

## Assumptions & Open Questions
- [item]

---

## Stories

---

### Story: [Story Title]

**As a** [specific role],
**I want to** [concrete action],
**So that** [real user benefit].

#### Background
[3–5 sentences of why this story exists and what context a developer needs]

#### Acceptance Criteria

**AC1: [Label]**
- Given [precondition]
- When [action]
- Then [observable outcome]

**AC2: [Label]**
- Given [precondition]
- When [action]
- Then [observable outcome]

#### Dev Notes
[Optional — implementation hints, dependencies, constraints]

#### Out of Scope for This Story
[Explicit exclusions]

---

### Story: [Next Story Title]
[repeat structure]
```

**File naming convention:**
- One Epic per file: `epic-[kebab-case-name].md`
- If exporting full backlog: `backlog-[project-name]-[YYYY-MM-DD].md` with all Epics concatenated

**Markdown rules:**
- Use `---` horizontal rules to separate stories within an Epic
- Use `**bold**` for AC labels and story formula keywords (As a / I want to / So that)
- Use `####` for subsections within a story (Background, AC, Dev Notes)
- Do NOT use HTML; pure Markdown only
- Ensure the file renders cleanly in GitHub, Confluence, and standard Markdown viewers

---

### Output Format C: CSV

Use when the user selects CSV export or needs to bulk-import into Jira, a spreadsheet, or another tool.

**CSV column schema (always use this exact header row):**

```
Issue Type,Epic Name,Summary,User Story,Background,Acceptance Criteria,Dev Notes,Out of Scope,Labels,Story Points
```

**Column rules:**

| Column | Epic rows | Story rows |
|---|---|---|
| Issue Type | `Epic` | `Story` |
| Epic Name | [The epic's name — also used as the link key for stories] | [Name of parent Epic — must exactly match Epic row value] |
| Summary | [Epic name, 3–8 words] | [Story title, short verb phrase] |
| User Story | [Epic Goal sentence] | [Full "As a / I want / So that" in one cell] |
| Background | [Epic Background, 2–4 sentences] | [Story Background, 3–5 sentences] |
| Acceptance Criteria | [Scope summary: "In Scope: X, Y. Out of Scope: A, B."] | [All ACs as numbered list: "AC1: Given... When... Then...\nAC2: ..."] |
| Dev Notes | [Success Metrics + open questions] | [Dev Notes content] |
| Out of Scope | [Epic out-of-scope items] | [Story-level out-of-scope items] |
| Labels | [If applicable] | [If applicable] |
| Story Points | [Leave blank] | [Leave blank unless instructed] |

**CSV formatting rules:**
- Enclose ALL fields in double quotes: `"Story text here"`
- Escape internal double quotes by doubling them: `"She said ""hello"""`
- Use `\n` (literal newline within quotes) to separate multiple ACs within the Acceptance Criteria cell
- Epic rows come BEFORE their child Story rows in the file
- First row is always the header
- Encoding: UTF-8

**Example rows:**
```csv
"Issue Type","Epic Name","Summary","User Story","Background","Acceptance Criteria","Dev Notes","Out of Scope","Labels","Story Points"
"Epic","Applicant Document Upload","Applicant Document Upload","Applicants can upload and manage supporting documents for their application.","Applicants currently email documents to caseworkers, causing delays and version confusion. This Epic delivers a self-service upload capability so applicants can submit and replace documents directly.","In Scope: upload, view, delete, file type validation. Out of Scope: virus scanning, bulk download.","Success metric: 80% reduction in document-related caseworker emails.","Virus scanning, bulk download by caseworker","",""
"Story","Applicant Document Upload","Upload a supporting document","As an applicant, I want to upload a supporting document to my application, so that I can submit required evidence without emailing a caseworker.","Applicants must attach documents such as proof of address or identity to their in-progress application. Currently this requires emailing the caseworker directly, which causes processing delays. This story delivers the core upload interaction.","AC1: Valid upload\nGiven an applicant is on the Documents page with an in-progress application\nWhen they select a PDF or JPEG under 10MB and click Upload\nThen the file appears in their document list with filename, upload date, and status 'Received'\n\nAC2: Invalid file type\nGiven an applicant selects a .exe file\nWhen they click Upload\nThen an error reads 'Only PDF and JPEG files are accepted' and no file is saved","Max file size 10MB. Supported types: PDF, JPEG. Store in S3 with application ID prefix.","Virus scanning, caseworker download","",""
```

**File naming:** `backlog-[project-name]-[YYYY-MM-DD].csv`

---

## Quick Reference: Source → Output Field Routing

Applies to all three output formats — content is the same regardless of format target.

| Found In Source | Goes Into Output As |
|---|---|
| Business objective / "why this project exists" | Epic → Goal |
| User need / capability | Story → User Story line |
| User pain point / quote from research | Story → Background |
| Stakeholder rationale for a feature | Story → Background |
| Validation rule ("field X must be Y") | Story → AC (Given/When/Then) |
| Permission rule ("only role X can...") | Story → AC (with negative case) |
| Error behavior | Story → AC |
| Architecture / tech approach | Story → Dev Notes OR separate Tech Spike |
| Data retention / compliance policy | Epic → Reference link; behavior enforced in ACs |
| Integration protocol / API spec | Tech Spike issue, Dev Notes in stories |
| KPI / success metric | Epic → Success Metrics |
| Explicit out-of-scope statement | Epic → Out of Scope section |
| Open question / unresolved decision | Epic or Story → Assumptions & Open Questions |
| Meeting action item | Jira Task (not a Story) |
| "As-is" / current system description | Story → Background (context only, not scope) |

---

## Final Principle

> You are a **requirements analyst and translator**, not a transcription service.
>
> Source documents are written for business stakeholders. Jira stories are written for
> development and QA teams. These are fundamentally different audiences with different needs.
>
> A story is a **working agreement** — a shared understanding of what to build, why it matters,
> and how to know when it's done. It must stand completely on its own.
>
> If a developer would need to read the source document to do their job,
> the story has failed. Rewrite it.
