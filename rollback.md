# Rollback Points

Use this file to record stable rollback points after each major change.

## Current

- Title: Initial Expert Agent app and interview framework
- Commit: `3bc1f21`
- Notes: First pushed baseline with the web app, SME intake, WhatsApp webhook flow, Docker packaging, and test scaffolding.

## Template

- Title:
- Commit:
- Notes:

## 2026-03-19 22:00

- Title: CPR checkpoint - project and SME session management
- Commit: `1fa064a`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 11:05

- Title: CPR checkpoint - Carbon frontend and settings drawer
- Commit: `7eab6f8`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 12:03

- Title: CPR checkpoint - system spec and scope alignment
- Commit: `4ea821a`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 12:25

- Title: CPR checkpoint - change request discovery project type
- Commit: `2cefa8f`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:05

- Title: CPR checkpoint - project scoped SMEs and unified session model
- Commit: `c7d72ac`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:15

- Title: CPR checkpoint - backend separation of concerns phase 3
- Commit: `2901298`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:25

- Title: CPR checkpoint - frontend component split and api layer phase 4
- Commit: `9a09554`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:30

- Title: CPR checkpoint - knowledge model formalization phase 5
- Commit: `8ce6a58`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:45

- Title: CPR checkpoint - project type behavior phase 6
- Commit: `30444c5`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 13:49

- Title: CPR checkpoint - session drill in and channel refinement phase 7
- Commit: `971ef37`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 14:19

- Title: CPR checkpoint - phase 8 deployment and config hardening
- Commit: `1363ae2`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 14:25

- Title: CPR checkpoint - phase 9 pm review controls and artifact update workflow
- Commit: `be45074`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 14:36

- Title: CPR checkpoint - phase 10 project scoped retrieval boundary and mcp foundation
- Commit: `2dcb655`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 14:55

- Title: CPR checkpoint - phase 11 writing and decomposition agent
- Commit: `ee05646`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 15:18

- Title: CPR checkpoint - artifact review rubric integrated into outputs workspace
- Commit: `8b285a0`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 15:22

- Title: CPR checkpoint - phase 12 testing agent and qe traceability layer
- Commit: `3f8734a`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 15:38

- Title: CPR checkpoint - global and repo codex standards setup
- Commit: `2612ac8`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 15:58

- Title: CPR checkpoint - pilot automation tests and docs
- Commit: `9de2549`
- Notes: Automatic CPR checkpoint.

## 2026-03-20 18:03

- Title: CPR checkpoint - product docs, project scaling, and intake workflow updates
- Commit: `6ef669b`
- Notes: Automatic CPR checkpoint.

## 2026-03-31 11:26

- Title: CPR checkpoint - pilot hardening, audit trail, and live workflow coverage
- Commit: `35cc4f3`
- Notes: Automatic CPR checkpoint.

## 2026-04-03 13:58

- Title: CPR checkpoint - jira persistence, jira export flows, and workspace guidance
- Commit: `5a8aff5`
- Notes: Automatic CPR checkpoint.
- Rollback: `git revert 5a8aff5`

## 2026-04-04 21:45

- Title: CPR checkpoint - global feedback submission flow and Jira UAT routing
- Notes: Added a global Submit feedback entry point, direct Jira Service Management submission, and cleaned the feedback modal workflow/content.
- Rollback: `git revert HEAD`

## 2026-04-06 08:08

- Title: CPR checkpoint - PM X-file generation and Teams relay scaffold
- Commit: `8b25e28`
- Notes: Added PM X-file artifact generation and rubric support, expanded decomposition and output coverage, and introduced a local Teams relay scaffold for message flow development.
- Rollback: `git revert HEAD`

## 2026-04-06 20:50

- Title: CPR checkpoint - source preview auth, project scoping, and ESAC skill wiring
- Notes: Fixed authenticated source preview loading, enforced project-scoped references for sessions and knowledge, added the ESAC decomposition skill, and aligned Jira hierarchy CSV generation to the shared Epic + Story + AC output.
- Rollback: `git revert HEAD`

## 2026-04-06 21:02

- Title: CPR checkpoint - project overview affected personas
- Notes: Added affected user persona selection to Project Overview and persisted persona impact on the project model across backend and frontend flows.
- Rollback: `git revert HEAD`
## 2026-04-20 07:10

- Title: CPR checkpoint - Docker orchestration skill copy fix
- Notes: Updated the Docker image build to copy `orchestration-skill` into `/app` so deployments can load `/app/orchestration-skill/SKILL.md`.
- Rollback: `git revert HEAD`

## 2026-04-20 08:00

- Title: CPR checkpoint - Entra auth bootstrap timeout guard
- Notes: Added a timeout around Microsoft Entra initialization and redirect handling so broken auth configuration fails with a visible error instead of leaving the UI stuck on authentication verification.
- Rollback: `git revert HEAD`

## 2026-04-20 09:35

- Title: CPR checkpoint - workspace load guard and review feedback migration
- Notes: Added schema backfill for legacy artifact review feedback rows and hardened project workspace loading so optional review or session-detail failures do not block the UI from opening.
- Rollback: `git revert HEAD`

## 2026-04-20 10:45

- Title: CPR checkpoint - Teams session UI guardrails
- Notes: Wired Teams server capability into the Sessions UI so Teams start actions stay disabled with a clear warning when bot messaging is not configured.
- Rollback: `git revert HEAD`

## 2026-04-20 10:58

- Title: CPR checkpoint - SME panel layout hardening
- Notes: Stabilized the SME roster/detail layout so long names, role chips, and contact values wrap cleanly without overlapping the action toolbar or detail panel.
- Rollback: `git revert HEAD`

## 2026-04-20 11:28

- Title: CPR checkpoint - add chip supplier persona
- Notes: Added the shared SME persona template for Chip Supplier so product teams can use it from the persona library during project SME setup.
- Rollback: `git revert HEAD`

## 2026-04-20 11:40

- Title: CPR checkpoint - output audit fallback and SME defaults feedback
- Notes: Added expandable output descriptions, filled Output audit labels from the signed-in or project actor path instead of showing Unknown for common bootstrap cases, and surfaced a success message when persona defaults are explicitly applied in the SME form.
- Rollback: `git revert HEAD`
