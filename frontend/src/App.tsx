import { useEffect, useMemo, useState } from 'react'
import {
  Button,
  Content,
  Header,
  HeaderName,
  InlineLoading,
  Select,
  SelectItem,
  StructuredListBody,
  StructuredListCell,
  StructuredListRow,
  StructuredListWrapper,
  Tab,
  TabList,
  TabPanel,
  TabPanels,
  Tabs,
  Tag,
  TextArea,
  TextInput,
  Theme,
  Tile,
} from '@carbon/react'
import {
  ChatLaunch,
  Document,
  Folder,
  IbmWatsonxAssistant,
  NotebookReference,
  SettingsAdjust,
  UserAvatar,
} from '@carbon/icons-react'
import './App.css'

type HealthResponse = { status: string }
type StatusState = 'red' | 'amber' | 'green'
type NavKey = 'overview' | 'smes' | 'sessions' | 'knowledge' | 'outputs' | 'sources'

type ConfigResponse = {
  manifest: {
    roles: string[]
    source_types: string[]
    templates: string[]
  }
}

type Project = {
  id: number
  name: string
  description: string
  default_agent: string
  platform_context: string
}

type SMEProfile = {
  id: number
  name: string
  title: string
  team: string
  role_mode: string
  vertical: string
  expertise: string
  whatsapp_phone: string
}

type DiscoverySession = {
  id: number
  project_id: number
  sme_profile_id: number | null
  title: string
  interaction_mode: string
  status: string
  summary: string
  sme_name?: string
  sme_role?: string
  sme_vertical?: string
}

type KnowledgeEntry = {
  id: number
  project_id: number
  source_session_id: number | null
  entry_type: string
  title: string
  content: string
}

type Artifact = {
  id: number
  project_id: number
  artifact_type: string
  title: string
  content: string
}

type SourceDocument = {
  id: number
  project_id: number
  title: string
  source_type: string
  content: string
}

type WorkspaceResponse = {
  project: Project
  smes: SMEProfile[]
  sessions: DiscoverySession[]
  knowledge: KnowledgeEntry[]
  artifacts: Artifact[]
  documents: SourceDocument[]
}

const OPENAI_STORAGE_KEY = 'expert-agent-openai-api-key'
const TWILIO_SID_STORAGE_KEY = 'expert-agent-twilio-account-sid'
const TWILIO_TOKEN_STORAGE_KEY = 'expert-agent-twilio-auth-token'

const roleOptions = [
  { value: 'product', label: 'Product' },
  { value: 'game_designer', label: 'Game Designer' },
  { value: 'table_games', label: 'Table Games' },
  { value: 'cage_operations', label: 'Cage Operations' },
  { value: 'finance', label: 'Finance / Accounting' },
  { value: 'compliance', label: 'Compliance / Risk' },
  { value: 'marketing', label: 'Marketing / Player Experience' },
  { value: 'analytics', label: 'Analytics' },
  { value: 'architecture', label: 'Engineering / Architecture' },
  { value: 'qe', label: 'QE / Support' },
]

const navItems: Array<{ key: NavKey; label: string }> = [
  { key: 'overview', label: 'Project Overview' },
  { key: 'smes', label: 'SMEs' },
  { key: 'sessions', label: 'Sessions' },
  { key: 'knowledge', label: 'Knowledge Model' },
  { key: 'outputs', label: 'Outputs' },
  { key: 'sources', label: 'Source Materials' },
]

const defaultProjectSeed = {
  name: 'Progressive Application Refresh',
  description:
    'Discovery workspace for the next iteration of the progressive application, with PM-led setup and SME-driven sessions.',
  default_agent: 'Expert Agent',
  platform_context:
    'Perfect Pay platform context. Keep the conversation business-led, use casino-native language, and connect discovery back to workflows, controls, dependencies, and operator impact.',
}

const defaultSessionSeed = [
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

const defaultKnowledgeSeed = [
  { entry_type: 'workflow', title: 'Current operator workflow', content: 'Track current floor flow, approvals, and exception handling.' },
  { entry_type: 'business_rule', title: 'Configuration control', content: 'Capture which rules can be operator-configured versus fixed.' },
  { entry_type: 'constraint', title: 'Live environment guardrails', content: 'Keep questioning at the business and operational level unless technical detail is required.' },
  { entry_type: 'dependency', title: 'Perfect Pay dependencies', content: 'Tie discovery back to shared platform services and surrounding operational teams.' },
  { entry_type: 'assumption', title: 'PM-controlled outputs', content: 'Artifacts update only when the PM explicitly triggers generation.' },
  { entry_type: 'glossary', title: 'Casino-native glossary', content: 'Capture evolving terms from SMEs as a reusable reference across outputs.' },
]

const defaultArtifactSeed = [
  { artifact_type: 'brief', title: 'Product brief draft', content: 'Executive-level summary tied to the current knowledge model.' },
  { artifact_type: 'prd', title: 'PRD draft', content: 'Structured requirements that can evolve as discovery continues.' },
  { artifact_type: 'epics', title: 'Epics and stories', content: 'PM-triggered decomposition view for engineering and QE handoff.' },
]

const defaultDocumentSeed = [
  { title: 'Progressive design notes', source_type: 'notes', content: 'Initial game design thinking and operating concerns from early discussions.' },
  { title: 'Operator SOP excerpts', source_type: 'sop', content: 'Floor procedures, approvals, and exception handling context.' },
]

function statusTagType(status: StatusState) {
  if (status === 'green') return 'green'
  if (status === 'amber') return 'warm-gray'
  return 'red'
}

function sentenceCase(value: string) {
  return value.replace(/_/g, ' ').replace(/\b\w/g, (match) => match.toUpperCase())
}

function App() {
  const [health, setHealth] = useState('checking')
  const [roleCount, setRoleCount] = useState(0)
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [workspace, setWorkspace] = useState<WorkspaceResponse | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [drawerPinned, setDrawerPinned] = useState(false)
  const [activeNav, setActiveNav] = useState<NavKey>('overview')
  const [loadingWorkspace, setLoadingWorkspace] = useState(true)

  const [openAiKey, setOpenAiKey] = useState('')
  const [twilioSid, setTwilioSid] = useState('')
  const [twilioToken, setTwilioToken] = useState('')
  const [projectName, setProjectName] = useState(defaultProjectSeed.name)
  const [projectDescription, setProjectDescription] = useState(defaultProjectSeed.description)
  const [platformContext, setPlatformContext] = useState(defaultProjectSeed.platform_context)
  const [roleMode, setRoleMode] = useState('game_designer')
  const [notes, setNotes] = useState(
    'Ask one question at a time, keep the tone conversational, and stay grounded in business workflows, rules, exceptions, and operator impact.',
  )

  const [openAiStatus, setOpenAiStatus] = useState<{ state: StatusState; text: string }>({
    state: 'red',
    text: 'Not configured',
  })
  const [twilioStatus, setTwilioStatus] = useState<{ state: StatusState; text: string }>({
    state: 'red',
    text: 'Not configured',
  })

  const metrics = useMemo(
    () => [
      { label: 'SMEs', value: String(workspace?.smes.length ?? 0) },
      { label: 'Sessions', value: String(workspace?.sessions.length ?? 0) },
      { label: 'Outputs', value: String(workspace?.artifacts.length ?? 0) },
      { label: 'Knowledge entries', value: String(workspace?.knowledge.length ?? 0) },
    ],
    [workspace],
  )

  const loadWorkspace = async (projectId: number) => {
    setLoadingWorkspace(true)
    try {
      const response = await fetch(`/api/projects/${projectId}/workspace`)
      if (!response.ok) throw new Error('Failed to load workspace')
      const payload = (await response.json()) as WorkspaceResponse
      setWorkspace(payload)
      setSelectedProjectId(payload.project.id)
      setProjectName(payload.project.name)
      setProjectDescription(payload.project.description)
      setPlatformContext(payload.project.platform_context)
    } finally {
      setLoadingWorkspace(false)
    }
  }

  const ensureDefaultWorkspace = async () => {
    const projectsResponse = await fetch('/api/projects')
    const projectsPayload = (await projectsResponse.json()) as { projects: Project[] }
    let nextProjects = projectsPayload.projects

    if (nextProjects.length === 0) {
      const createProject = await fetch('/api/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(defaultProjectSeed),
      })
      const createdProjectPayload = (await createProject.json()) as { project: Project }
      const projectId = createdProjectPayload.project.id

      await Promise.all(defaultSessionSeed.map((session) =>
        fetch('/api/sessions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ project_id: projectId, ...session }),
        }),
      ))
      await Promise.all(defaultKnowledgeSeed.map((entry) =>
        fetch('/api/knowledge', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ project_id: projectId, ...entry }),
        }),
      ))
      await Promise.all(defaultArtifactSeed.map((artifact) =>
        fetch('/api/artifacts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ project_id: projectId, ...artifact }),
        }),
      ))
      await Promise.all(defaultDocumentSeed.map((document) =>
        fetch(`/api/projects/${projectId}/documents`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(document),
        }),
      ))

      nextProjects = [createdProjectPayload.project]
    }

    setProjects(nextProjects)
    if (nextProjects[0]) {
      await loadWorkspace(nextProjects[0].id)
    }
  }

  useEffect(() => {
    const load = async () => {
      try {
        const [healthResponse, configResponse] = await Promise.all([fetch('/health'), fetch('/api/config')])
        const healthData = (await healthResponse.json()) as HealthResponse
        const configData = (await configResponse.json()) as ConfigResponse
        setHealth(healthData.status)
        setRoleCount(configData.manifest.roles.length)
        await ensureDefaultWorkspace()
      } catch {
        setHealth('offline')
        setLoadingWorkspace(false)
      }
    }

    setOpenAiKey(localStorage.getItem(OPENAI_STORAGE_KEY) ?? '')
    setTwilioSid(localStorage.getItem(TWILIO_SID_STORAGE_KEY) ?? '')
    setTwilioToken(localStorage.getItem(TWILIO_TOKEN_STORAGE_KEY) ?? '')
    void load()
  }, [])

  useEffect(() => {
    setOpenAiStatus(
      openAiKey ? { state: 'amber', text: 'Configured, not tested' } : { state: 'red', text: 'Not configured' },
    )
  }, [openAiKey])

  useEffect(() => {
    setTwilioStatus(
      twilioSid && twilioToken
        ? { state: 'amber', text: 'Configured, not tested' }
        : { state: 'red', text: 'Not configured' },
    )
  }, [twilioSid, twilioToken])

  const saveOpenAi = () => {
    if (openAiKey.trim()) {
      localStorage.setItem(OPENAI_STORAGE_KEY, openAiKey.trim())
      setOpenAiStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      localStorage.removeItem(OPENAI_STORAGE_KEY)
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
    }
  }

  const saveTwilio = () => {
    if (twilioSid.trim() && twilioToken.trim()) {
      localStorage.setItem(TWILIO_SID_STORAGE_KEY, twilioSid.trim())
      localStorage.setItem(TWILIO_TOKEN_STORAGE_KEY, twilioToken.trim())
      setTwilioStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      localStorage.removeItem(TWILIO_SID_STORAGE_KEY)
      localStorage.removeItem(TWILIO_TOKEN_STORAGE_KEY)
      setTwilioStatus({ state: 'red', text: 'Not configured' })
    }
  }

  const testOpenAi = async () => {
    if (!openAiKey.trim()) {
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setOpenAiStatus({ state: 'amber', text: 'Testing connection' })
    const response = await fetch('/api/test-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: openAiKey.trim() }),
    })
    const data = (await response.json()) as { detail?: string }
    setOpenAiStatus(
      response.ok ? { state: 'green', text: 'Connected' } : { state: 'red', text: data.detail ?? 'Connection failed' },
    )
  }

  const testTwilio = async () => {
    if (!twilioSid.trim() || !twilioToken.trim()) {
      setTwilioStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setTwilioStatus({ state: 'amber', text: 'Testing connection' })
    const response = await fetch('/api/test-twilio', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ account_sid: twilioSid.trim(), auth_token: twilioToken.trim() }),
    })
    const data = (await response.json()) as { detail?: string; message?: string }
    setTwilioStatus(
      response.ok
        ? { state: 'green', text: data.message ?? 'Connected' }
        : { state: 'red', text: data.detail ?? 'Connection failed' },
    )
  }

  const saveProjectWorkspace = async () => {
    const response = await fetch('/api/projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: projectName,
        description: projectDescription,
        default_agent: 'Expert Agent',
        platform_context: platformContext,
      }),
    })
    const payload = (await response.json()) as { project: Project }
    const nextProjects = projects.filter((project) => project.id !== payload.project.id)
    setProjects([payload.project, ...nextProjects])
    await loadWorkspace(payload.project.id)
  }

  const closeDrawerIfNotPinned = () => {
    if (!drawerPinned) setDrawerOpen(false)
  }

  const knowledgeGroups = useMemo(() => {
    const grouped = new Map<string, KnowledgeEntry[]>()
    for (const entry of workspace?.knowledge ?? []) {
      const entries = grouped.get(entry.entry_type) ?? []
      entries.push(entry)
      grouped.set(entry.entry_type, entries)
    }
    return Array.from(grouped.entries())
  }, [workspace])

  const renderMainPanel = () => {
    if (loadingWorkspace) {
      return (
        <Tile className="workspace-panel">
          <InlineLoading description="Loading workspace" status="active" />
        </Tile>
      )
    }

    if (!workspace) {
      return (
        <Tile className="workspace-panel">
          <p className="panel-note">The workspace could not be loaded.</p>
        </Tile>
      )
    }

    switch (activeNav) {
      case 'overview':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Project overview</p>
                <h2>{workspace.project.name}</h2>
              </div>
              <Tag type="cool-gray">{workspace.project.default_agent}</Tag>
            </div>
            <div className="overview-grid">
              {metrics.map((metric) => (
                <div key={metric.label} className="metric-block">
                  <span className="metric-label">{metric.label}</span>
                  <strong>{metric.value}</strong>
                </div>
              ))}
            </div>
            <div className="text-block">
              <p className="eyebrow">Discovery focus</p>
              <p>{workspace.project.description}</p>
            </div>
            <div className="text-block">
              <p className="eyebrow">Platform context</p>
              <p>{workspace.project.platform_context}</p>
            </div>
            <div className="text-block">
              <p className="eyebrow">Navigation model</p>
              <p>Move between SMEs, sessions, knowledge, outputs, and source materials without forcing a rigid workflow path.</p>
            </div>
          </Tile>
        )
      case 'smes':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SMEs</p>
                <h2>Contributor roster</h2>
              </div>
              <UserAvatar size={20} />
            </div>
            <StructuredListWrapper aria-label="SME roster">
              <StructuredListBody>
                {workspace.smes.length === 0 ? (
                  <StructuredListRow>
                    <StructuredListCell>No SME profiles have been loaded yet.</StructuredListCell>
                  </StructuredListRow>
                ) : (
                  workspace.smes.map((profile) => (
                    <StructuredListRow key={profile.id}>
                      <StructuredListCell>
                        <div className="roster-entry">
                          <strong>{profile.name}</strong>
                          <span>
                            {profile.title || sentenceCase(profile.role_mode)}
                            {profile.vertical ? ` · ${profile.vertical}` : ''}
                          </span>
                          <span>{profile.expertise || profile.whatsapp_phone}</span>
                        </div>
                      </StructuredListCell>
                    </StructuredListRow>
                  ))
                )}
              </StructuredListBody>
            </StructuredListWrapper>
            <p className="panel-note">SME context shapes questioning, helps route topics, and keeps sessions grounded in the right business lens.</p>
          </Tile>
        )
      case 'sessions':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Sessions</p>
                <h2>Persistent session visibility</h2>
              </div>
              <ChatLaunch size={20} />
            </div>
            <div className="session-grid">
              {workspace.sessions.map((session) => (
                <div key={session.id} className="session-card">
                  <div className="session-card__header">
                    <strong>{session.title}</strong>
                    <Tag type={session.status === 'submitted' ? 'green' : session.status === 'paused' ? 'warm-gray' : 'blue'}>
                      {sentenceCase(session.status)}
                    </Tag>
                  </div>
                  <span>{sentenceCase(session.interaction_mode)} mode</span>
                  <p>{session.summary || 'No summary yet.'}</p>
                  <p className="panel-note">
                    {session.sme_name ? `${session.sme_name} · ` : ''}
                    {session.sme_role ? sentenceCase(session.sme_role) : 'Awaiting SME assignment'}
                  </p>
                </div>
              ))}
            </div>
          </Tile>
        )
      case 'knowledge':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Knowledge model</p>
                <h2>Structured and conversational understanding</h2>
              </div>
              <NotebookReference size={20} />
            </div>
            <div className="knowledge-groups">
              {knowledgeGroups.map(([entryType, entries]) => (
                <div key={entryType} className="knowledge-group">
                  <p className="eyebrow">{sentenceCase(entryType)}</p>
                  <ul className="knowledge-list">
                    {entries.map((entry) => (
                      <li key={entry.id}>
                        <strong>{entry.title}</strong>
                        {entry.content ? ` — ${entry.content}` : ''}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
            <p className="panel-note">This view should keep evolving as new sessions, transcripts, and uploaded materials add evidence to the project model.</p>
          </Tile>
        )
      case 'outputs':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Outputs</p>
                <h2>PM-controlled artifact generation</h2>
              </div>
              <Document size={20} />
            </div>
            <div className="session-grid">
              {workspace.artifacts.map((artifact) => (
                <div key={artifact.id} className="session-card">
                  <div className="session-card__header">
                    <strong>{artifact.title}</strong>
                    <Tag type="teal">{sentenceCase(artifact.artifact_type)}</Tag>
                  </div>
                  <p>{artifact.content || 'This artifact is ready to be refreshed from the latest knowledge model.'}</p>
                </div>
              ))}
            </div>
          </Tile>
        )
      case 'sources':
        return (
          <Tile className="workspace-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Source materials</p>
                <h2>Shared evidence base</h2>
              </div>
              <Folder size={20} />
            </div>
            <div className="session-grid">
              {workspace.documents.map((document) => (
                <div key={document.id} className="session-card">
                  <div className="session-card__header">
                    <strong>{document.title}</strong>
                    <Tag type="purple">{sentenceCase(document.source_type)}</Tag>
                  </div>
                  <p>{document.content}</p>
                </div>
              ))}
            </div>
          </Tile>
        )
    }
  }

  return (
    <Theme theme="g100">
      <div className="settings-hotspot" onMouseEnter={() => setDrawerOpen(true)} aria-hidden="true" />
      <div
        className={`settings-drawer ${drawerOpen ? 'is-open' : ''}`}
        onMouseEnter={() => setDrawerOpen(true)}
        onMouseLeave={closeDrawerIfNotPinned}
      >
        <div className="settings-drawer__header">
          <div className="settings-drawer__title">
            <SettingsAdjust size={20} />
            <span>Settings</span>
          </div>
          <Button kind={drawerPinned ? 'primary' : 'ghost'} size="sm" onClick={() => setDrawerPinned((current) => !current)}>
            {drawerPinned ? 'Pinned' : 'Pin'}
          </Button>
        </div>
        <Tabs>
          <TabList aria-label="Settings tabs" contained>
            <Tab>OpenAI</Tab>
            <Tab>Twilio</Tab>
            <Tab>Project</Tab>
          </TabList>
          <TabPanels>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(openAiStatus.state)}>{openAiStatus.text}</Tag>
                </div>
                <TextInput id="drawer-openai-key" labelText="Secret key" type="password" value={openAiKey} onChange={(e) => setOpenAiKey(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={saveOpenAi}>Save</Button>
                  <Button size="sm" kind="secondary" onClick={testOpenAi}>Test</Button>
                </div>
                <a href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">Create or manage OpenAI API keys</a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(twilioStatus.state)}>{twilioStatus.text}</Tag>
                </div>
                <TextInput id="drawer-twilio-sid" labelText="Account SID" value={twilioSid} onChange={(e) => setTwilioSid(e.target.value)} />
                <TextInput id="drawer-twilio-token" labelText="Auth token" type="password" value={twilioToken} onChange={(e) => setTwilioToken(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={saveTwilio}>Save</Button>
                  <Button size="sm" kind="secondary" onClick={testTwilio}>Test</Button>
                </div>
                <a href="https://console.twilio.com/" target="_blank" rel="noreferrer">Open Twilio Console</a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <Select
                  id="project-selector"
                  labelText="Current project"
                  value={selectedProjectId === null ? '' : String(selectedProjectId)}
                  onChange={(e) => {
                    const value = Number(e.target.value)
                    if (value) void loadWorkspace(value)
                  }}
                >
                  <SelectItem text="Select a project" value="" />
                  {projects.map((project) => (
                    <SelectItem key={project.id} text={project.name} value={String(project.id)} />
                  ))}
                </Select>
                <TextInput id="project-name" labelText="Project name" value={projectName} onChange={(e) => setProjectName(e.target.value)} />
                <TextArea id="project-description" labelText="Discovery scope" rows={4} value={projectDescription} onChange={(e) => setProjectDescription(e.target.value)} />
                <TextArea id="platform-context" labelText="Platform context" rows={5} value={platformContext} onChange={(e) => setPlatformContext(e.target.value)} />
                <Select id="role-mode" labelText="Primary interview role" value={roleMode} onChange={(e) => setRoleMode(e.target.value)}>
                  {roleOptions.map((option) => <SelectItem key={option.value} text={option.label} value={option.value} />)}
                </Select>
                <TextArea id="notes" labelText="Interview guidance" rows={5} value={notes} onChange={(e) => setNotes(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={() => void saveProjectWorkspace()}>Save Project</Button>
                </div>
              </div>
            </TabPanel>
          </TabPanels>
        </Tabs>
      </div>

      <Header aria-label="Expert Agent">
        <HeaderName href="#" prefix="WDTS">
          Expert Agent
        </HeaderName>
      </Header>

      <Content className="workspace-shell">
        <aside className="workspace-nav">
          <div className="workspace-nav__header">
            <p className="eyebrow">PM workspace</p>
            <h2>{workspace?.project.name ?? projectName}</h2>
            {health === 'checking' ? (
              <InlineLoading description="Checking backend" status="active" />
            ) : (
              <Tag type={health === 'ok' ? 'green' : 'red'}>{health === 'ok' ? 'Connected' : 'Offline'}</Tag>
            )}
          </div>
          <div className="workspace-nav__context">
            <Tag type="cool-gray">{roleCount} role modes</Tag>
            <Tag type="cool-gray">{workspace?.project.default_agent ?? 'Expert Agent'}</Tag>
          </div>
          <nav className="workspace-nav__menu">
            {navItems.map((item) => (
              <button
                key={item.key}
                className={`workspace-nav__item ${activeNav === item.key ? 'is-active' : ''}`}
                onClick={() => setActiveNav(item.key)}
              >
                {item.label}
              </button>
            ))}
          </nav>
        </aside>

        <main className="workspace-main">
          <section className="workspace-hero">
            <p className="eyebrow">Structured but flexible discovery</p>
            <h1>Use one workspace to set up projects, manage SME sessions, review knowledge, and update outputs as discovery evolves.</h1>
            <p className="hero-copy">
              The interface now follows the system specification more closely: a split-view PM workspace, session-aware discovery,
              persistent project knowledge, and outputs tied back to the current state of the knowledge model.
            </p>
            <div className="hero-actions">
              <Button renderIcon={ChatLaunch}>Continue Discovery</Button>
              <Button kind="tertiary" renderIcon={Document}>Update Artifacts</Button>
              <Button kind="ghost" renderIcon={IbmWatsonxAssistant}>Review Sessions</Button>
            </div>
          </section>
          {renderMainPanel()}
        </main>
      </Content>
    </Theme>
  )
}

export default App
