import {
  type ArtifactReviewFeedback,
  defaultDocumentSeed,
  defaultKnowledgeSeed,
  defaultProjectSeed,
  defaultSessionSeed,
  standardArtifactSeed,
  type Artifact,
  type ConfigResponse,
  type ContextQueryResponse,
  type DiscoverySessionDetail,
  type HealthResponse,
  type IdentityAuditEvent,
  type IdentitySession,
  type Project,
  type SMEProfile,
  type RubricPayload,
  type WorkspaceResponse,
} from './types'

const OPERATOR_STORAGE_KEY = 'expert-agent-operator-name'
type AccessTokenProvider = () => Promise<string | null>

let accessTokenProvider: AccessTokenProvider | null = null
let identityProvider: (() => IdentitySession | null) | null = null

export function setAccessTokenProvider(provider: AccessTokenProvider | null) {
  accessTokenProvider = provider
}

export function setIdentityProvider(provider: (() => IdentitySession | null) | null) {
  identityProvider = provider
}

function getOperatorName(): string {
  if (typeof window === 'undefined') return ''
  return localStorage.getItem(OPERATOR_STORAGE_KEY)?.trim() ?? ''
}

function withActor<T extends Record<string, unknown>>(payload: T): T & { actor_name?: string } {
  const actorName = identityProvider?.()?.actor_name?.trim() || getOperatorName()
  if (!actorName) return payload
  return { ...payload, actor_name: actorName }
}

async function buildHeaders(initHeaders?: HeadersInit): Promise<Headers> {
  const headers = new Headers(initHeaders)
  const token = accessTokenProvider ? await accessTokenProvider() : null
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  return headers
}

async function authorizedFetch(url: string, init?: RequestInit): Promise<Response> {
  const headers = await buildHeaders(init?.headers)
  return fetch(url, { cache: 'no-store', ...init, headers })
}

async function readError(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: string; message?: string }
    return payload.detail || payload.message || `Request failed: ${response.status}`
  } catch {
    try {
      const text = await response.text()
      return text.trim() || `Request failed: ${response.status}`
    } catch {
      return `Request failed: ${response.status}`
    }
  }
}

async function getJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await authorizedFetch(url, init)
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  return (await response.json()) as T
}

export async function fetchAuthorizedBlob(url: string, init?: RequestInit): Promise<Blob> {
  const response = await authorizedFetch(url, init)
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  return response.blob()
}

export async function fetchHealth(): Promise<HealthResponse> {
  return getJson<HealthResponse>('/health')
}

export async function fetchConfig(): Promise<ConfigResponse> {
  return getJson<ConfigResponse>('/api/config')
}

export async function fetchIdentitySession(): Promise<IdentitySession> {
  const payload = await getJson<{ identity: IdentitySession }>('/api/auth/session')
  return payload.identity
}

export async function fetchIdentityAudit(limit = 25): Promise<IdentityAuditEvent[]> {
  const payload = await getJson<{ events: IdentityAuditEvent[] }>(`/api/identity-audit?limit=${limit}`)
  return payload.events
}

export async function fetchProjects(): Promise<Project[]> {
  const payload = await getJson<{ projects: Project[] }>('/api/projects')
  return payload.projects
}

export async function fetchProjectDirectory(): Promise<{ projects: Project[]; workspace: null }> {
  const projects = await fetchProjects()
  return { projects, workspace: null }
}

export async function saveProject(project: {
  id?: number
  name: string
  project_type: string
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
}): Promise<Project> {
  const payload = await getJson<{ project: Project }>('/api/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(project)),
  })
  return payload.project
}

export async function deleteProject(projectId: number): Promise<{
  deleted: boolean
  project_id: number
  project_name?: string
  deleted_smes: number[]
  retained_smes: number[]
}> {
  return getJson(`/api/projects/${projectId}`, {
    method: 'DELETE',
  })
}

export async function fetchWorkspace(projectId: number): Promise<WorkspaceResponse> {
  return getJson<WorkspaceResponse>(`/api/projects/${projectId}/workspace`)
}

export async function fetchSessionDetail(sessionId: number): Promise<DiscoverySessionDetail> {
  const payload = await getJson<{ session: DiscoverySessionDetail }>(`/api/sessions/${sessionId}`)
  return payload.session
}

export async function continueSessionInterview(sessionId: number, data: {
  api_key?: string
  message?: string
  control_prompt?: string
}): Promise<DiscoverySessionDetail> {
  const payload = await getJson<{ session: DiscoverySessionDetail }>(`/api/sessions/${sessionId}/interview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(data)),
  })
  return payload.session
}

export async function appendSessionMessage(sessionId: number, data: {
  role: 'user' | 'assistant'
  content: string
}): Promise<DiscoverySessionDetail> {
  const payload = await getJson<{ session: DiscoverySessionDetail }>(`/api/sessions/${sessionId}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(data)),
  })
  return payload.session
}

export async function sendWhatsAppInvite(sessionId: number, data: {
  app_base_url?: string
  phone?: string
}): Promise<{ session: DiscoverySessionDetail; invite: { to: string; from: string; session_url: string; message_sid: string; status: string } }> {
  return getJson<{ session: DiscoverySessionDetail; invite: { to: string; from: string; session_url: string; message_sid: string; status: string } }>(
    `/api/sessions/${sessionId}/whatsapp/invite`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor(data)),
    },
  )
}

export async function sendTeamsInvite(sessionId: number, data: {
  app_base_url?: string
  teams_upn?: string
}): Promise<{ session: DiscoverySessionDetail; invite: { channel_key: string; session_url: string; message_id: string; status: string } }> {
  return getJson<{ session: DiscoverySessionDetail; invite: { channel_key: string; session_url: string; message_id: string; status: string } }>(
    `/api/sessions/${sessionId}/teams/invite`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor(data)),
    },
  )
}

export async function updateSessionMessage(messageId: number, content: string): Promise<DiscoverySessionDetail> {
  const payload = await getJson<{ session: DiscoverySessionDetail }>(`/api/session-messages/${messageId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ content })),
  })
  return payload.session
}

async function seedDefaultWorkspace(projectId: number) {
  await Promise.all(
    defaultSessionSeed.map(async (session) =>
      authorizedFetch('/api/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(withActor({ project_id: projectId, ...session })),
      }),
    ),
  )
  await Promise.all(
    defaultKnowledgeSeed.map(async (entry) =>
      authorizedFetch('/api/knowledge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(withActor({ project_id: projectId, ...entry })),
      }),
    ),
  )
  await Promise.all(
    standardArtifactSeed(defaultProjectSeed.project_type).map(async (artifact) =>
      authorizedFetch('/api/artifacts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(withActor({ project_id: projectId, ...artifact })),
      }),
    ),
  )
  await Promise.all(
    defaultDocumentSeed.map(async (document) =>
      authorizedFetch(`/api/projects/${projectId}/documents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(withActor(document)),
      }),
    ),
  )
}

export async function ensureWorkspace(): Promise<{ projects: Project[]; workspace: WorkspaceResponse | null }> {
  const projects = await fetchProjects()

  if (projects.length === 0) {
    return { projects: [], workspace: null }
  }

  if (projects[0]) {
    const workspace = await fetchWorkspace(projects[0].id)
    return { projects, workspace }
  }

  return { projects: [], workspace: null }
}

export async function createSampleWorkspace(): Promise<{ projects: Project[]; workspace: WorkspaceResponse | null }> {
  const createdProject = await saveProject(defaultProjectSeed)
  await seedDefaultWorkspace(createdProject.id)
  const projects = [createdProject]
  const workspace = await fetchWorkspace(createdProject.id)
  return { projects, workspace }
}

export async function saveSme(profile: {
  id?: number
  persona_key?: string
  name: string
  whatsapp_phone: string
  teams_upn?: string
  email: string
  linkedin_url?: string
  title: string
  organization: string
  team: string
  role_mode: string
  vertical: string
  expertise: string
  notes: string
}): Promise<SMEProfile> {
  const payload = await getJson<{ profile: SMEProfile }>('/api/smes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(profile)),
  })
  return payload.profile
}

export async function saveSession(session: {
  project_id: number
  session_type?: string
  pre_read_artifact_id?: number | null
  title: string
  session_timestamp: string
  interaction_mode: string
  channel_type: string
  channel_key?: string
  status: string
  summary: string
  participant_name: string
  participant_role: string
  topic: string
  supporting_context: string
  session_id?: number | null
  sme_profile_id?: number | null
}): Promise<DiscoverySessionDetail> {
  const payload = await getJson<{ session: DiscoverySessionDetail }>('/api/sessions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(session)),
  })
  return payload.session
}

export async function assignProjectSme(projectId: number, data: {
  sme_profile_id: number
  scope: string
  notes: string
}): Promise<SMEProfile> {
  const payload = await getJson<{ profile: SMEProfile }>(`/api/projects/${projectId}/smes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(data)),
  })
  return payload.profile
}

export async function deleteProjectSme(projectId: number, smeProfileId: number): Promise<{ deleted: boolean }> {
  return getJson(`/api/projects/${projectId}/smes/${smeProfileId}`, {
    method: 'DELETE',
  })
}

export async function addArtifact(data: {
  project_id: number
  artifact_type: string
  title: string
  content?: string
  target_url?: string
}): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>('/api/artifacts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(data)),
  })
  return payload.artifact
}

export async function deleteArtifact(artifactId: number): Promise<{ deleted: boolean }> {
  return getJson(`/api/artifacts/${artifactId}`, {
    method: 'DELETE',
  })
}

export async function addProjectDocument(projectId: number, data: {
  document_id?: number
  title: string
  source_type: string
  content: string
  reference_link?: string
  external_key?: string
}): Promise<{ id: number; title: string; source_type: string; content: string; reference_link?: string; external_key?: string; file_name?: string; mime_type?: string }> {
  const payload = await getJson<{ document: { id: number; title: string; source_type: string; content: string; reference_link?: string; external_key?: string; file_name?: string; mime_type?: string } }>(
    `/api/projects/${projectId}/documents`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor(data)),
    },
  )
  return payload.document
}

export async function uploadProjectDocument(projectId: number, data: {
  document_id?: number
  title: string
  source_type: string
  content: string
  file: File
}): Promise<{ id: number; title: string; source_type: string; content: string; reference_link?: string; external_key?: string; file_name?: string; mime_type?: string }> {
  const form = new FormData()
  form.append('file', data.file)
  form.append('title', data.title)
  form.append('source_type', data.source_type)
  form.append('content', data.content)
  if (data.document_id) form.append('document_id', String(data.document_id))
  const actorName = identityProvider?.()?.actor_name?.trim() || getOperatorName()
  if (actorName) form.append('actor_name', actorName)
  const payload = await getJson<{ document: { id: number; title: string; source_type: string; content: string; reference_link?: string; external_key?: string; file_name?: string; mime_type?: string } }>(
    `/api/projects/${projectId}/documents/upload`,
    {
      method: 'POST',
      body: form,
    },
  )
  return payload.document
}

export async function deleteProjectDocument(documentId: number): Promise<{ deleted: boolean }> {
  return getJson(`/api/documents/${documentId}`, {
    method: 'DELETE',
  })
}

export async function importJiraIssueDocuments(projectId: number, issueValues: string[]): Promise<Array<{ id: number; title: string; source_type: string; content: string }>> {
  const payload = await getJson<{ documents: Array<{ id: number; title: string; source_type: string; content: string }> }>(
    `/api/projects/${projectId}/documents/import-jira`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor({ issue_values: issueValues })),
    },
  )
  return payload.documents
}

export async function importWebsiteDocument(
  projectId: number,
  url: string,
  documentId?: number,
  notes = '',
): Promise<{ id: number; title: string; source_type: string; content: string; reference_link?: string }> {
  const payload = await getJson<{ document: { id: number; title: string; source_type: string; content: string; reference_link?: string } }>(
    `/api/projects/${projectId}/documents/import-website`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor({ url, document_id: documentId, notes })),
    },
  )
  return payload.document
}

export async function refreshJiraIssueDocument(documentId: number): Promise<{ id: number; title: string; source_type: string; content: string }> {
  const payload = await getJson<{ document: { id: number; title: string; source_type: string; content: string } }>(
    `/api/documents/${documentId}/refresh-jira`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor({ issue_values: [] })),
    },
  )
  return payload.document
}

export async function deleteSession(sessionId: number): Promise<{ deleted: boolean }> {
  return getJson(`/api/sessions/${sessionId}`, {
    method: 'DELETE',
  })
}

export async function extractFiles(apiKey: string, files: File[]): Promise<Array<{ filename: string; text: string }>> {
  const formData = new FormData()
  formData.append('api_key', apiKey)
  files.forEach((file) => formData.append('files', file))
  const response = await fetch('/api/extract', {
    method: 'POST',
    body: formData,
  })
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  const payload = (await response.json()) as { files: Array<{ filename: string; text: string }> }
  return payload.files
}

export async function testOpenAiKey(apiKey: string): Promise<{ detail?: string }> {
  return getJson<{ detail?: string }>('/api/test-key', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ api_key: apiKey }),
  })
}

export async function testTwilioConnection(accountSid: string, authToken: string): Promise<{ detail?: string; message?: string }> {
  return getJson<{ detail?: string; message?: string }>('/api/test-twilio', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ account_sid: accountSid, auth_token: authToken }),
  })
}

export async function refreshArtifact(artifactId: number, refreshNote = '', targetUrl = '', apiKey = ''): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>(`/api/artifacts/${artifactId}/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ refresh_note: refreshNote, target_url: targetUrl, api_key: apiKey })),
  })
  return payload.artifact
}

export async function reviewArtifact(artifactId: number, reviewStatus: string, refreshNote = ''): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>(`/api/artifacts/${artifactId}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ review_status: reviewStatus, refresh_note: refreshNote })),
  })
  return payload.artifact
}

export async function queryProjectContext(
  projectId: number,
  query: string,
  scopes: string[] = [],
  limit = 8,
): Promise<ContextQueryResponse> {
  return getJson<ContextQueryResponse>(`/api/projects/${projectId}/context/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, scopes, limit }),
  })
}

export async function generateDecomposition(projectId: number, refreshNote = ''): Promise<Artifact[]> {
  const payload = await getJson<{ artifacts: Artifact[] }>(`/api/projects/${projectId}/decomposition`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ refresh_note: refreshNote })),
  })
  return payload.artifacts
}

export async function generateTestingPackage(projectId: number, refreshNote = ''): Promise<Artifact[]> {
  const payload = await getJson<{ artifacts: Artifact[] }>(`/api/projects/${projectId}/testing-package`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ refresh_note: refreshNote })),
  })
  return payload.artifacts
}

export async function publishJpd(projectId: number): Promise<{ published: boolean; issue_key: string; issue_url: string; attachments: string[] }> {
  return getJson(`/api/projects/${projectId}/publish/jpd`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({})),
  })
}

export async function validateJpd(projectId: number): Promise<{ valid: boolean; issue_key: string; summary: string; status: string; issue_url: string }> {
  return getJson(`/api/projects/${projectId}/validate/jpd`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({})),
  })
}

export async function createJiraIssuesFromArtifact(
  artifactId: number,
): Promise<{ created_count: number; issues: Array<{ issue_key: string; issue_type: string; summary: string; issue_url: string }> }> {
  return getJson(`/api/artifacts/${artifactId}/create-jira`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({})),
  })
}

export async function publishArtifactToConfluence(
  artifactId: number,
  pageUrl: string,
  apiKey = '',
): Promise<{ artifact: Artifact; publish_result: { published: boolean; page_id: string; page_url: string; title: string } }> {
  return getJson(`/api/artifacts/${artifactId}/publish/confluence`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ page_url: pageUrl, api_key: apiKey })),
  })
}

export async function saveArtifactTargetUrl(artifactId: number, targetUrl: string): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>(`/api/artifacts/${artifactId}/target-url`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor({ target_url: targetUrl })),
  })
  return payload.artifact
}

export async function fetchArtifactReviewFeedback(
  artifactId: number,
): Promise<{ rubric: RubricPayload; feedback: ArtifactReviewFeedback | null }> {
  return getJson<{ rubric: RubricPayload; feedback: ArtifactReviewFeedback | null }>(
    `/api/artifacts/${artifactId}/review-feedback`,
  )
}

export async function saveArtifactReviewFeedback(
  artifactId: number,
  feedback: Omit<ArtifactReviewFeedback, 'artifact_id'>,
): Promise<{ rubric: RubricPayload; feedback: ArtifactReviewFeedback | null }> {
  return getJson<{ rubric: RubricPayload; feedback: ArtifactReviewFeedback | null }>(
    `/api/artifacts/${artifactId}/review-feedback`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(withActor(feedback)),
    },
  )
}

export async function submitFeedbackRequest(data: {
  issue_type: 'Feedback or Observation' | 'Defect (test case fail)'
  summary: string
  details: string
  actor_email?: string
}): Promise<{ created: boolean; issue_key: string; issue_url: string; request_id: string; portal_url: string }> {
  return getJson('/api/feedback/submit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(withActor(data)),
  })
}
