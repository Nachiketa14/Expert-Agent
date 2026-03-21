export type HealthResponse = { status: string }
export type StatusState = 'red' | 'amber' | 'green'
export type NavKey = 'overview' | 'smes' | 'sessions' | 'knowledge' | 'outputs' | 'sources'

export type ConfigResponse = {
  manifest: {
    roles: string[]
    source_types: string[]
    templates: string[]
  }
  runtime: {
    frontend_mode: string
    frontend_available: boolean
    server_credentials: {
      openai: boolean
      twilio: boolean
    }
    whatsapp_history_limit: number
  }
  artifact_review_rubric: RubricPayload
}

export type Project = {
  id: number
  name: string
  project_type: 'full_discovery' | 'change_request_discovery'
  description: string
  target_issue_id: string
  default_agent: string
  platform_context: string
  organizations: string[]
  verticals: string[]
}

export type SMEProfile = {
  id: number
  name: string
  email?: string
  title: string
  organization?: string
  team: string
  role_mode: string
  vertical: string
  expertise: string
  whatsapp_phone: string
  linkedin_content?: string
  notes?: string
  scope?: string
}

export type DiscoverySession = {
  id: number
  project_id: number
  sme_profile_id: number | null
  title: string
  interaction_mode: string
  channel_type?: string
  status: string
  summary: string
  sme_name?: string
  sme_role?: string
  sme_vertical?: string
}

export type SessionMessage = {
  role: 'user' | 'assistant'
  content: string
}

export type DiscoverySessionDetail = DiscoverySession & {
  participant_name?: string
  participant_role?: string
  initiative_name?: string
  topic?: string
  supporting_context?: string
  messages: SessionMessage[]
}

export type KnowledgeEntry = {
  id: number
  project_id: number
  source_session_id: number | null
  source_document_id?: number | null
  source_sme_profile_id?: number | null
  entry_type: string
  review_status?: string
  provenance_note?: string
  title: string
  content: string
  source_session_title?: string
  source_document_title?: string
  source_sme_name?: string
}

export type Artifact = {
  id: number
  project_id: number
  artifact_type: string
  title: string
  content: string
  review_status?: string
  generation_status?: string
  refresh_note?: string
  last_generated_at?: string | null
}

export type SourceDocument = {
  id: number
  project_id: number
  title: string
  source_type: string
  content: string
}

export type ContextManifest = {
  project_id: number
  project_name: string
  available_scopes: string[]
  counts: Record<string, number>
}

export type ContextQueryResult = {
  scope: string
  item_id: number | null
  title: string
  snippet: string
  source_label: string
  score: number
}

export type ContextQueryResponse = {
  query: string
  scopes: string[]
  results: ContextQueryResult[]
  manifest: ContextManifest
}

export type RubricDimension = {
  key: string
  label: string
  description: string
}

export type RubricPayload = {
  dimensions: RubricDimension[]
  artifact_guidance: Record<string, string[]>
  scale: Record<string, string>
}

export type ArtifactReviewFeedback = {
  artifact_id: number
  reviewer_name: string
  business_clarity: number
  completeness: number
  granularity: number
  ambiguity: number
  traceability: number
  delivery_usefulness: number
  qe_automation_readiness: number
  notes: string
}

export type WorkspaceResponse = {
  project: Project
  smes: SMEProfile[]
  sessions: DiscoverySession[]
  knowledge: KnowledgeEntry[]
  artifacts: Artifact[]
  documents: SourceDocument[]
}

export const roleOptions = [
  { value: 'analytics', label: 'Analytics' },
  { value: 'architecture', label: 'Architecture' },
  { value: 'cage_operations', label: 'Cage Operations' },
  { value: 'compliance', label: 'Compliance / Risk' },
  { value: 'finance', label: 'Finance' },
  { value: 'game_designer', label: 'Game Designer' },
  { value: 'marketing', label: 'Marketing' },
  { value: 'player_development', label: 'Player Development' },
  { value: 'product', label: 'Product' },
  { value: 'qe', label: 'QE / Support' },
  { value: 'table_games', label: 'Table Games' },
] as const

export const customerOrganizationOptions = [
  'Bally’s',
  'Boyd Gaming',
  'Caesars Entertainment',
  'Choctaw Casinos & Resorts',
  'DraftKings at Casino Queen',
  'FanDuel Casino',
  'Golden Nugget',
  'Hard Rock',
  'MGM Resorts',
  'Mohegan',
  'Penn Entertainment',
  'Potawatomi Casino',
  'Seminole Gaming',
  'Station Casinos',
  'Wynn Resorts',
] as const

export const verticalOptions = [
  'Cage Solutions',
  'Data Strategy and Analytics',
  'Game Studio',
  'Platform',
  'Player Development',
  'Player Experience',
  'Table Solutions',
  'Third-Party Development',
] as const

export const phoneCountryOptions = [
  { value: 'us', label: 'United States', dialCode: '+1' },
  { value: 'ca', label: 'Canada', dialCode: '+1' },
  { value: 'gb', label: 'United Kingdom', dialCode: '+44' },
  { value: 'au', label: 'Australia', dialCode: '+61' },
  { value: 'in', label: 'India', dialCode: '+91' },
  { value: 'other', label: 'Other International', dialCode: '+' },
] as const

export const navItems: Array<{ key: NavKey; label: string }> = [
  { key: 'overview', label: 'Project Overview' },
  { key: 'smes', label: 'SMEs' },
  { key: 'sessions', label: 'Sessions' },
  { key: 'knowledge', label: 'Knowledge Model' },
  { key: 'outputs', label: 'Outputs' },
  { key: 'sources', label: 'Source Materials' },
]

export const defaultProjectSeed = {
  name: 'Progressive Application Refresh',
  project_type: 'full_discovery' as const,
  description:
    'Discovery workspace for the next iteration of the progressive application, with PM-led setup and SME-driven sessions.',
  target_issue_id: '',
  default_agent: 'Expert Agent',
  platform_context:
    'Perfect Pay platform context. Keep the conversation business-led, use casino-native language, and connect discovery back to workflows, controls, dependencies, and operator impact.',
  organizations: ['Caesars Entertainment'],
  verticals: ['Game Studio', 'Platform'],
}

export const emptyProjectSeed = {
  name: '',
  project_type: 'full_discovery' as const,
  description: '',
  target_issue_id: '',
  default_agent: 'Expert Agent',
  platform_context: '',
  organizations: [],
  verticals: [],
}

export const projectTypeOptions = [
  { value: 'full_discovery', label: 'Full Discovery Project' },
  { value: 'change_request_discovery', label: 'Change Request Discovery Project' },
] as const

export function projectTypeLabel(projectType: Project['project_type']) {
  return projectType === 'change_request_discovery' ? 'Change Request Discovery Project' : 'Full Discovery Project'
}

export const defaultSessionSeed = [
  {
    title: 'Game Studio async discovery',
    interaction_mode: 'async',
    status: 'in_progress',
    summary: 'Primary SME async session for progressive concept evolution and configurable game behavior.',
  },
  {
    title: 'PM + SME facilitated review',
    interaction_mode: 'facilitated',
    status: 'paused',
    summary: 'Live working session to review scope, operating impacts, and whether outputs should be refreshed.',
  },
  {
    title: 'Transcript ingestion baseline',
    interaction_mode: 'transcript',
    status: 'submitted',
    summary: 'Imported notes and transcript snippets captured as reusable source material.',
  },
]

export const defaultKnowledgeSeed = [
  { entry_type: 'workflow', title: 'Current operator workflow', content: 'Track current floor flow, approvals, and exception handling.' },
  { entry_type: 'business_rule', title: 'Configuration control', content: 'Capture which rules can be operator-configured versus fixed.' },
  { entry_type: 'constraint', title: 'Live environment guardrails', content: 'Keep questioning at the business and operational level unless technical detail is required.' },
  { entry_type: 'dependency', title: 'Perfect Pay dependencies', content: 'Tie discovery back to shared platform services and surrounding operational teams.' },
  { entry_type: 'assumption', title: 'PM-controlled outputs', content: 'Artifacts update only when the PM explicitly triggers generation.' },
  { entry_type: 'glossary', title: 'Casino-native glossary', content: 'Capture evolving terms from SMEs as a reusable reference across outputs.' },
]

export const defaultArtifactSeed = [
  { artifact_type: 'brief', title: 'Product brief draft', content: 'Executive-level summary tied to the current knowledge model.' },
  { artifact_type: 'prd', title: 'PRD draft', content: 'Structured requirements that can evolve as discovery continues.' },
  { artifact_type: 'sow', title: 'SOW draft', content: 'Scope-of-work style summary for downstream planning and alignment.' },
  { artifact_type: 'discovery_summary', title: 'Discovery summary', content: 'Structured discovery recap tied to sessions, SMEs, and source evidence.' },
  { artifact_type: 'epics', title: 'Epics and stories', content: 'PM-triggered decomposition view for engineering and QE handoff.' },
  { artifact_type: 'stories', title: 'User stories', content: 'Structured story draft generated from the current project knowledge model.' },
  { artifact_type: 'acceptance_criteria', title: 'Acceptance criteria', content: 'Acceptance-ready detail generated from the current project knowledge model.' },
  { artifact_type: 'quality_flags', title: 'Requirement quality flags', content: 'Known gaps, assumptions, and issues that should be reviewed before testing.' },
  { artifact_type: 'test_scenarios', title: 'Test scenarios', content: 'QE-oriented scenario coverage generated from current stories and requirements.' },
  { artifact_type: 'test_cases', title: 'Test cases', content: 'Structured test cases generated from current stories, rules, and acceptance criteria.' },
  { artifact_type: 'traceability_matrix', title: 'Requirement to test traceability', content: 'Links between requirements and candidate test coverage.' },
  { artifact_type: 'test_gaps', title: 'Test readiness gaps', content: 'Known QE automation and testability gaps that still need attention.' },
]

export function standardArtifactSeed(projectType: Project['project_type']) {
  if (projectType === 'change_request_discovery') {
    return [
      ...defaultArtifactSeed,
      {
        artifact_type: 'change_request_summary',
        title: 'Change request summary',
        content: 'Structured change request content suitable for Jira intake or issue update.',
      },
    ]
  }
  return defaultArtifactSeed
}

export const defaultDocumentSeed = [
  { title: 'Progressive design notes', source_type: 'notes', content: 'Initial game design thinking and operating concerns from early discussions.' },
  { title: 'Operator SOP excerpts', source_type: 'sop', content: 'Floor procedures, approvals, and exception handling context.' },
]

export function sentenceCase(value: string) {
  return value.replace(/_/g, ' ').replace(/\b\w/g, (match) => match.toUpperCase())
}

export function statusTagType(status: StatusState) {
  if (status === 'green') return 'green'
  if (status === 'amber') return 'warm-gray'
  return 'red'
}
