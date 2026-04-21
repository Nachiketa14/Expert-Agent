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
    app_version: string
    feedback_form_url: string
    feedback_service_desk_id: string
    feedback_request_type_id: string
    frontend_mode: string
    frontend_available: boolean
    server_credentials: {
      openai: boolean
      twilio: boolean
      teams: boolean
    }
    identity: {
      enabled: boolean
      provider: string
      entra: {
        tenant_id: string
        client_id: string
        authority: string
        audience: string
        scope: string
      }
    }
    whatsapp_history_limit: number
  }
  artifact_review_rubric: RubricPayload
}

export type IdentitySession = {
  authenticated: boolean
  provider: string
  display_name?: string
  email?: string
  username?: string
  actor_name?: string
  tenant_id?: string
  object_id?: string
  subject?: string
  roles?: string[]
  scopes?: string[]
}

export type IdentityAuditEvent = {
  id: number
  provider: string
  event_type: string
  actor_name: string
  actor_email: string
  actor_subject: string
  actor_tenant_id: string
  route: string
  method: string
  status_code: number
  details: Record<string, string | number | boolean | null>
  created_at: string
}

export type Project = {
  id: number
  name: string
  project_type: 'full_discovery' | 'change_request_discovery'
  jira_project_key: string
  description: string
  novel_features: string
  potential_later_phase_features: string
  creator: string
  collaborators: string[]
  plan_id: string
  confluence_page_url: string
  cr_id: string
  target_issue_id: string
  default_agent: string
  platform_context: string
  organizations: string[]
  verticals: string[]
  operating_areas: string[]
  affected_personas: string[]
  primary_operating_area: string
  /** Optional extended fields from API / workspace payloads */
  introduces_new_persona?: boolean
  new_persona_name?: string
  new_persona_details?: string
  known_risks?: string
  archived?: boolean
  created_by?: string
  updated_by?: string
  created_at?: string
  updated_at?: string
}

export type SMEProfile = {
  id: number
  project_sme_id?: number
  persona_key?: string
  name: string
  email?: string
  linkedin_url?: string
  title: string
  organization?: string
  team: string
  role_mode: string
  vertical: string
  expertise: string
  whatsapp_phone: string
  teams_upn?: string
  /** Teams Graph / bot addressing (when configured server-side) */
  teams_chat_id?: string
  teams_user_id?: string
  linkedin_content?: string
  notes?: string
  scope?: string
  created_by?: string
  updated_by?: string
  created_at?: string
  updated_at?: string
}

export type DiscoverySession = {
  id: number
  project_id: number
  sme_profile_id: number | null
  session_type?: 'discovery' | 'architect_input'
  pre_read_artifact_id?: number | null
  pre_read_artifact_title?: string
  pre_read_artifact_type?: string
  title: string
  session_timestamp?: string
  interaction_mode: string
  channel_type?: string
  channel_key?: string
  status: string
  summary: string
  sme_name?: string
  sme_role?: string
  sme_vertical?: string
  created_by?: string
  updated_by?: string
  created_at?: string
  updated_at?: string
}

export type SessionMessage = {
  id: number
  role: 'user' | 'assistant'
  content: string
}

export type DiscoverySessionDetail = DiscoverySession & {
  participant_name?: string
  participant_role?: string
  initiative_name?: string
  topic?: string
  supporting_context?: string
  /** Set when async channel conversation has started (e.g. Teams/WhatsApp) */
  async_started_at?: string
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
  target_url?: string
  last_generated_at?: string | null
  created_by?: string
  updated_by?: string
  created_at?: string
  updated_at?: string
}

export type SourceDocument = {
  id: number
  project_id: number
  title: string
  source_type: string
  content: string
  reference_link?: string
  external_key?: string
  file_name?: string
  mime_type?: string
  storage_path?: string
  created_by?: string
  updated_by?: string
  created_at?: string
  updated_at?: string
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
  'Ballys Colombo',
  'BCLC',
  'CoD Manila',
  'CoD Sri Lanka',
  'Crown MEL',
  'Crown SYD',
  'Galaxy Macau',
  'Genting',
  'Graton',
  'Hoiana',
  'Internal',
  'Landing',
  'LaVie',
  'Loto Quebec',
  'Melco',
  'MGM',
  'Midori',
  'Mohegan Inspire',
  'MPU',
  'Nagaworld',
  'Newport World',
  'Resorts World LV',
  'Resorts World NY',
  'RWS',
  'SJM',
  'Starworld',
  'Wynn Macau',
] as const

export const verticalOptions = [
  'Cage Solutions',
  'Data Products',
  'Game Studio',
  'Marketing',
  'Platform',
  'Player Development',
  'Player Experience',
  'Table Solutions',
  'Third-Party Development',
] as const

export const operatingAreaOptions = [
  'Table Games Operations',
  'Cage & Treasury',
  'Player Development',
  'Casino Marketing',
  'Finance & Accounting',
  'Performance Analysis',
  'Compliance & AML',
  'Surveillance & Security',
  'HR & Workforce Management',
] as const

export const verticalToneMap: Record<string, { background: string; border: string; text: string }> = {
  'Table Solutions': { background: '#fbe4e7', border: '#A32136', text: '#7d1a2a' },
  'Cage Solutions': { background: '#fff4bf', border: '#d4b106', text: '#6b5a00' },
  'Data Products': { background: '#e5f0ff', border: '#3d70b2', text: '#1f4b99' },
  'Game Studio': { background: '#defbe6', border: '#24a148', text: '#176a2b' },
  Marketing: { background: '#f6ebff', border: '#8a3ffc', text: '#6929c4' },
  Platform: { background: '#e0e0e0', border: '#8d8d8d', text: '#525252' },
}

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
  { key: 'sources', label: 'Source Materials' },
  { key: 'sessions', label: 'Sessions' },
  { key: 'outputs', label: 'Outputs' },
  { key: 'knowledge', label: 'Knowledge Base' },
]

export const defaultProjectSeed = {
  name: 'Progressive Application Refresh',
  project_type: 'full_discovery' as const,
  jira_project_key: '',
  description:
    'Discovery workspace for the next iteration of the progressive application, with PM-led setup and SME-driven sessions.',
  novel_features: '',
  potential_later_phase_features: '',
  creator: '',
  collaborators: [],
  plan_id: '',
  confluence_page_url: '',
  cr_id: '',
  target_issue_id: '',
  default_agent: 'Expert Agent',
  platform_context:
    'Perfect Pay platform context. Keep the conversation business-led, use casino-native language, and connect discovery back to workflows, controls, dependencies, and operator impact.',
  organizations: ['Caesars Entertainment'],
  verticals: ['Game Studio'],
  operating_areas: ['Table Games Operations'],
  affected_personas: [],
  primary_operating_area: 'Table Games Operations',
}

export const emptyProjectSeed = {
  name: '',
  project_type: 'full_discovery' as const,
  jira_project_key: '',
  description: '',
  novel_features: '',
  potential_later_phase_features: '',
  creator: '',
  collaborators: [],
  plan_id: '',
  confluence_page_url: '',
  cr_id: '',
  target_issue_id: '',
  default_agent: 'Expert Agent',
  platform_context: '',
  organizations: [],
  verticals: [],
  operating_areas: [],
  affected_personas: [],
  primary_operating_area: '',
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
  {
    title: 'Architect input session',
    interaction_mode: 'facilitated',
    status: 'in_progress',
    summary: 'Structured architecture input session grounded by the PRD pre-read and used for engineering handoff.',
    session_type: 'architect_input',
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
  { artifact_type: 'executive_summary', title: 'Executive summary', content: 'Leadership-facing summary tied to the current knowledge model.' },
  { artifact_type: 'product_brief', title: 'Product brief', content: 'Product brief tied to the current knowledge model and discovery evidence.' },
  { artifact_type: 'pm_x_file', title: 'PM X-File', content: 'Peer-review style gap analysis showing where evidence is thin and what source additions would improve outputs.' },
  { artifact_type: 'prd', title: 'PRD draft', content: 'Structured requirements that can evolve as discovery continues.' },
  { artifact_type: 'developer_ready_prompt', title: 'Developer-ready prompt', content: 'Engineering handoff prompt grounded in the PRD and architect input session.' },
  { artifact_type: 'sow', title: 'SOW document', content: 'Scope-of-work style summary for downstream planning and alignment.' },
  { artifact_type: 'epics', title: 'Epics', content: 'Epic-only planning output generated from the current project knowledge model.' },
  { artifact_type: 'epics_stories_ac', title: 'Epics + stories + AC', content: 'Combined epics, user stories, and acceptance criteria package for engineering and QE handoff.' },
  { artifact_type: 'jira_hierarchy_csv', title: 'Jira hierarchy CSV', content: 'CSV export of Initiative, Epic, and Story rows structured for Jira import workflows.' },
]

export function standardArtifactSeed(projectType: Project['project_type']) {
  if (projectType === 'change_request_discovery') {
    return [
      { artifact_type: 'change_request_summary', title: 'JPD description draft', content: 'Saved copy of the synthesized content published to the JPD description field.' },
      ...defaultArtifactSeed,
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
