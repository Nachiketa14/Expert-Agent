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
  type Project,
  type SMEProfile,
  type RubricPayload,
  type WorkspaceResponse,
} from './types'

async function getJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`)
  }
  return (await response.json()) as T
}

export async function fetchHealth(): Promise<HealthResponse> {
  return getJson<HealthResponse>('/health')
}

export async function fetchConfig(): Promise<ConfigResponse> {
  return getJson<ConfigResponse>('/api/config')
}

export async function fetchProjects(): Promise<Project[]> {
  const payload = await getJson<{ projects: Project[] }>('/api/projects')
  return payload.projects
}

export async function saveProject(project: {
  name: string
  project_type: string
  description: string
  target_issue_id: string
  default_agent: string
  platform_context: string
  organizations: string[]
  verticals: string[]
}): Promise<Project> {
  const payload = await getJson<{ project: Project }>('/api/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(project),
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

async function seedDefaultWorkspace(projectId: number) {
  await Promise.all(
    defaultSessionSeed.map((session) =>
      fetch('/api/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, ...session }),
      }),
    ),
  )
  await Promise.all(
    defaultKnowledgeSeed.map((entry) =>
      fetch('/api/knowledge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, ...entry }),
      }),
    ),
  )
  await Promise.all(
    standardArtifactSeed(defaultProjectSeed.project_type).map((artifact) =>
      fetch('/api/artifacts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, ...artifact }),
      }),
    ),
  )
  await Promise.all(
    defaultDocumentSeed.map((document) =>
      fetch(`/api/projects/${projectId}/documents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(document),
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
  name: string
  whatsapp_phone: string
  email: string
  linkedin_content: string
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
    body: JSON.stringify(profile),
  })
  return payload.profile
}

export async function assignProjectSme(projectId: number, data: {
  sme_profile_id: number
  scope: string
  notes: string
}): Promise<SMEProfile> {
  const payload = await getJson<{ profile: SMEProfile }>(`/api/projects/${projectId}/smes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return payload.profile
}

export async function addArtifact(data: {
  project_id: number
  artifact_type: string
  title: string
  content?: string
}): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>('/api/artifacts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return payload.artifact
}

export async function addProjectDocument(projectId: number, data: {
  title: string
  source_type: string
  content: string
}): Promise<{ id: number; title: string; source_type: string; content: string }> {
  const payload = await getJson<{ document: { id: number; title: string; source_type: string; content: string } }>(
    `/api/projects/${projectId}/documents`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    },
  )
  return payload.document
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
    throw new Error(`Request failed: ${response.status}`)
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

export async function refreshArtifact(artifactId: number, refreshNote = ''): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>(`/api/artifacts/${artifactId}/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_note: refreshNote }),
  })
  return payload.artifact
}

export async function reviewArtifact(artifactId: number, reviewStatus: string, refreshNote = ''): Promise<Artifact> {
  const payload = await getJson<{ artifact: Artifact }>(`/api/artifacts/${artifactId}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ review_status: reviewStatus, refresh_note: refreshNote }),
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
    body: JSON.stringify({ refresh_note: refreshNote }),
  })
  return payload.artifacts
}

export async function generateTestingPackage(projectId: number, refreshNote = ''): Promise<Artifact[]> {
  const payload = await getJson<{ artifacts: Artifact[] }>(`/api/projects/${projectId}/testing-package`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_note: refreshNote }),
  })
  return payload.artifacts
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
      body: JSON.stringify(feedback),
    },
  )
}
