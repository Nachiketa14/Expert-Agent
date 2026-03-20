# Codex Desktop MCP Plan

This plan keeps MCP access separate from the WhatsApp interview channel.

## Goal

Ground the Expert Agent in company context from Confluence and Jira without mixing that concern into the messaging channel implementation.

## Recommended sequence

### MCP 1: Confluence and architecture access

Use the Atlassian Rovo MCP server as the first grounding layer for:

- Architecture Space
- Application Development space
- Systems Engineering space
- Product Management space
- Perfect Pay product documentation

Primary use cases:

- Pull architecture and solution context before or during interviews
- Summarize platform constraints and dependencies
- Ground PRD and SOW outputs in documented business and platform reality

### MCP 2: Jira access or artifact output

Add Jira access after the first version is working well.

Primary use cases:

- Create epics from approved discovery outputs
- Create user stories and acceptance criteria drafts
- Link requirements back to source discovery sessions

## Why keep these separate from WhatsApp

WhatsApp is the conversation channel.

MCP is the context and tool-access layer.

This separation keeps the app easier to reason about:

- Twilio handles message delivery
- the app handles interview sessions
- MCP handles retrieval from Confluence and Jira

## Suggested MCP grounding flow

1. Search Confluence spaces for initiative and platform context.
2. Pull the most relevant architecture and product pages.
3. Build a short grounding packet:
   - platform capabilities
   - dependencies
   - constraints
   - related projects
   - open technical questions
4. Use that packet in the interview session.
5. After synthesis, optionally push approved artifacts into Jira.

## Information architecture

Treat the sources as layered:

- Declared architecture:
  - Architecture Space
- Implementation reality:
  - Application Development
  - Systems Engineering
- Product and domain context:
  - Product Management
  - Perfect Pay product docs

## Setup notes

The current repository does not include a live Codex desktop MCP client config because:

- tenant-specific Atlassian details are needed
- OAuth and org policy must be handled in the user environment
- Codex desktop configuration location and auth flow should be verified on the target machine

The next practical step is to connect Codex desktop to the Atlassian Rovo MCP server and validate:

- Confluence search
- Confluence page read
- Jira search
- Jira issue create or update
