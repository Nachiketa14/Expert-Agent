# Artifact Review Rubric

Use this rubric to review Expert Agent outputs before they become the basis for downstream planning, testing, or automation. The goal is to evaluate not only whether an artifact reads well, but whether it is complete, usable, and detailed enough to support engineering and QE execution.

## How to use this rubric

For each artifact type, score each dimension on a 1 to 5 scale:

- `1` = not usable
- `2` = weak and incomplete
- `3` = usable with significant editing
- `4` = strong with minor edits
- `5` = ready for downstream use

Capture both score and comments. Low scores should lead to either:

- more discovery
- improved decomposition
- direct editing of the artifact generation pattern

## Shared evaluation dimensions

These dimensions apply across all artifact types.

### 1. Business clarity

Does the artifact clearly explain the business problem, purpose, and expected value?

Look for:

- a clear statement of the problem or need
- understandable business intent
- language that is meaningful to business stakeholders

### 2. Completeness

Does the artifact cover the major elements expected for its type?

Look for:

- missing sections
- weak treatment of scope, rules, dependencies, or risks
- unsupported conclusions

### 3. Granularity

Is the level of detail appropriate for the artifact’s purpose?

Look for:

- too vague to act on
- too detailed for the stage
- inconsistent detail across sections

### 4. Ambiguity

Is the content precise enough to reduce interpretation risk?

Look for:

- unclear actors
- vague behaviors
- missing conditions or outcomes
- overloaded terms

### 5. Traceability

Can the artifact be traced back to sessions, knowledge entries, and source materials?

Look for:

- alignment to known discovery inputs
- clear connection to knowledge model content
- ability to explain where the content came from

### 6. Delivery usefulness

Would engineering, product, and QE know what to do next from this artifact?

Look for:

- implementable next steps
- planning usefulness
- evidence of handoff readiness

### 7. QE automation readiness

Is the artifact structured and explicit enough to support automated test creation and execution?

Look for:

- clear behaviors
- explicit rules
- defined actors and actions
- expected outcomes
- edge cases and exceptions
- low ambiguity

This dimension should be weighted heavily for user stories, acceptance criteria, and downstream delivery artifacts.

## Artifact-specific review guidance

## Product brief

The brief should align business stakeholders on what the initiative is, why it matters, and why it should move forward.

### Review criteria

- Is the business problem clearly stated?
- Is the strategic or operational value visible?
- Is the scope understandable at a high level?
- Are major dependencies or risks surfaced early?
- Is the brief concise enough for leadership while still being actionable?

### Common failure modes

- sounds polished but says very little
- lacks urgency or business rationale
- reads like a feature summary instead of a decision document

## PRD

The PRD should define the problem, scope, workflows, rules, assumptions, dependencies, and major delivery context with enough clarity to drive implementation planning.

### Review criteria

- Are current and future workflows understandable?
- Are business rules explicit?
- Are scope boundaries clear?
- Are assumptions and dependencies visible?
- Are open questions called out instead of buried?
- Does it support architecture and engineering review?

### Common failure modes

- workflows are too abstract
- business rules are implied but not stated
- scope and constraints are mixed together
- dependencies are incomplete

## Epics

Epics should reflect real delivery slices, not just headings or themes.

### Review criteria

- Does each epic represent a coherent outcome?
- Are epics aligned to workflows or rule groupings?
- Are they understandable to product and engineering?
- Is the decomposition logical rather than arbitrary?

### Common failure modes

- epics are just labels with no delivery meaning
- too broad to estimate or discuss
- too narrow and really just stories

## User stories

User stories should turn discovery into implementable behavior at the right level of detail.

### Review criteria

- Is each story behavior-focused?
- Does it describe a clear actor, action, and reason?
- Is the scope of the story manageable?
- Is it traceable back to discovery inputs?
- Would a delivery team know what to build?

### Common failure modes

- stories restate requirements vaguely
- story format is present, but behavior is unclear
- too much business context is missing
- stories are not decomposed enough for implementation

## Acceptance criteria

Acceptance criteria should be explicit enough to drive both validation and automation.

### Review criteria

- Are expected outcomes clear?
- Are important rules and exceptions included?
- Are preconditions and conditions visible where needed?
- Can QE derive executable test scenarios from them?
- Do they avoid vague words like “appropriately” or “as needed”?

### Common failure modes

- criteria are too high level
- important rules are missing
- edge cases are ignored
- criteria are duplicative or inconsistent

## Requirement quality flags

Quality flags should expose what is still weak, unresolved, or risky.

### Review criteria

- Are assumptions visible?
- Are open questions explicit?
- Are conflicts surfaced instead of silently flattened?
- Are there clear signs of where more discovery is needed?

### Common failure modes

- flags are too generic
- obvious ambiguity is not called out
- risks and gaps are hidden in prose instead of surfaced directly

## QE automation readiness checklist

Use this as a focused pass on stories and acceptance criteria.

- Are actors clearly defined?
- Are system actions or responses clearly stated?
- Are expected outcomes observable and testable?
- Are business rules explicit rather than implied?
- Are conditions, thresholds, and permissions stated?
- Are negative paths or exceptions identified where relevant?
- Are dependencies or required data conditions visible?
- Are terms used consistently enough for automation?

If the answer is `no` to several of these, the output is not yet ready to drive automated test generation and execution.

## Suggested review workflow

1. Generate a sample set of artifacts from one real project.
2. Review the product brief and PRD with product and business stakeholders.
3. Review epics, stories, and acceptance criteria with engineering and QE.
4. Score each artifact using this rubric.
5. Capture pattern-level feedback:
   - structure
   - content
   - granularity
   - missing fields
   - language issues
6. Update generation logic and templates before building more downstream automation on top.

## Minimum recommended standard

Before using artifacts as inputs to downstream automated testing or execution workflows, aim for:

- Product brief: mostly `4s`
- PRD: mostly `4s`
- Epics: mostly `4s`
- User stories: mostly `4s`
- Acceptance criteria: mostly `4s` or `5s`
- QE automation readiness: no critical gaps

If acceptance criteria and automation readiness are below that level, the Testing Agent should not be treated as reliable without more refinement upstream.
