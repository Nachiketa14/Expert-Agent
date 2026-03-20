import { useEffect, useMemo, useState } from 'react'
import { Content, Header, HeaderName, Theme } from '@carbon/react'

import './App.css'
import {
  ensureWorkspace,
  fetchArtifactReviewFeedback,
  fetchConfig,
  fetchHealth,
  fetchSessionDetail,
  fetchWorkspace,
  generateDecomposition,
  generateTestingPackage,
  queryProjectContext,
  refreshArtifact,
  reviewArtifact,
  saveProject,
  saveArtifactReviewFeedback,
  testOpenAiKey,
  testTwilioConnection,
} from './api'
import { SettingsDrawer } from './components/SettingsDrawer'
import { WorkspaceHero } from './components/WorkspaceHero'
import { WorkspaceNav } from './components/WorkspaceNav'
import { WorkspacePanel } from './components/WorkspacePanel'
import {
  defaultProjectSeed,
  type ArtifactReviewFeedback,
  type RubricPayload,
  type ContextQueryResult,
  type DiscoverySessionDetail,
  type NavKey,
  type Project,
  type StatusState,
  type WorkspaceResponse,
} from './types'

const OPENAI_STORAGE_KEY = 'expert-agent-openai-api-key'
const TWILIO_SID_STORAGE_KEY = 'expert-agent-twilio-account-sid'
const TWILIO_TOKEN_STORAGE_KEY = 'expert-agent-twilio-auth-token'

export default function App() {
  const [health, setHealth] = useState('checking')
  const [roleCount, setRoleCount] = useState(0)
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [workspace, setWorkspace] = useState<WorkspaceResponse | null>(null)
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null)
  const [selectedSessionDetail, setSelectedSessionDetail] = useState<DiscoverySessionDetail | null>(null)
  const [loadingSessionDetail, setLoadingSessionDetail] = useState(false)
  const [refreshingArtifactId, setRefreshingArtifactId] = useState<number | null>(null)
  const [reviewingArtifactId, setReviewingArtifactId] = useState<number | null>(null)
  const [contextQuery, setContextQuery] = useState('')
  const [contextResults, setContextResults] = useState<ContextQueryResult[]>([])
  const [loadingContextQuery, setLoadingContextQuery] = useState(false)
  const [generatingDecomposition, setGeneratingDecomposition] = useState(false)
  const [generatingTestingPackage, setGeneratingTestingPackage] = useState(false)
  const [artifactReviewRubric, setArtifactReviewRubric] = useState<RubricPayload | null>(null)
  const [artifactReviewFeedback, setArtifactReviewFeedback] = useState<Record<number, ArtifactReviewFeedback | null>>({})
  const [savingArtifactReviewId, setSavingArtifactReviewId] = useState<number | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [drawerPinned, setDrawerPinned] = useState(false)
  const [activeNav, setActiveNav] = useState<NavKey>('overview')
  const [loadingWorkspace, setLoadingWorkspace] = useState(true)

  const [openAiKey, setOpenAiKey] = useState('')
  const [twilioSid, setTwilioSid] = useState('')
  const [twilioToken, setTwilioToken] = useState('')
  const [projectName, setProjectName] = useState(defaultProjectSeed.name)
  const [projectType, setProjectType] = useState<Project['project_type']>(defaultProjectSeed.project_type)
  const [projectDescription, setProjectDescription] = useState(defaultProjectSeed.description)
  const [targetIssueId, setTargetIssueId] = useState(defaultProjectSeed.target_issue_id)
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

  useEffect(() => {
    async function initialize() {
      try {
        const [healthData, configData, workspaceData] = await Promise.all([
          fetchHealth(),
          fetchConfig(),
          ensureWorkspace(),
        ])
        setHealth(healthData.status)
        setRoleCount(configData.manifest.roles.length)
        setArtifactReviewRubric(configData.artifact_review_rubric)
        setProjects(workspaceData.projects)
        setWorkspace(workspaceData.workspace)
        if (workspaceData.workspace) {
          const feedbackEntries = await Promise.all(
            workspaceData.workspace.artifacts.map(async (artifact) => {
              const review = await fetchArtifactReviewFeedback(artifact.id)
              return [artifact.id, review.feedback] as const
            }),
          )
          setArtifactReviewFeedback(Object.fromEntries(feedbackEntries))
          setSelectedProjectId(workspaceData.workspace.project.id)
          setProjectName(workspaceData.workspace.project.name)
          setProjectType(workspaceData.workspace.project.project_type)
          setProjectDescription(workspaceData.workspace.project.description)
          setTargetIssueId(workspaceData.workspace.project.target_issue_id)
          setPlatformContext(workspaceData.workspace.project.platform_context)
          const firstSession = workspaceData.workspace.sessions[0]
          if (firstSession) {
            setSelectedSessionId(firstSession.id)
            setSelectedSessionDetail(await fetchSessionDetail(firstSession.id))
          } else {
            setSelectedSessionId(null)
            setSelectedSessionDetail(null)
          }
        }
      } catch {
        setHealth('offline')
      } finally {
        setLoadingWorkspace(false)
      }
    }

    setOpenAiKey(localStorage.getItem(OPENAI_STORAGE_KEY) ?? '')
    setTwilioSid(localStorage.getItem(TWILIO_SID_STORAGE_KEY) ?? '')
    setTwilioToken(localStorage.getItem(TWILIO_TOKEN_STORAGE_KEY) ?? '')
    void initialize()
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

  async function loadWorkspace(projectId: number) {
    setLoadingWorkspace(true)
    try {
      const payload = await fetchWorkspace(projectId)
      const feedbackEntries = await Promise.all(
        payload.artifacts.map(async (artifact) => {
          const review = await fetchArtifactReviewFeedback(artifact.id)
          return [artifact.id, review.feedback] as const
        }),
      )
      setWorkspace(payload)
      setArtifactReviewFeedback(Object.fromEntries(feedbackEntries))
      setContextResults([])
      setSelectedProjectId(payload.project.id)
      setProjectName(payload.project.name)
      setProjectType(payload.project.project_type)
      setProjectDescription(payload.project.description)
      setTargetIssueId(payload.project.target_issue_id)
      setPlatformContext(payload.project.platform_context)
      const firstSession = payload.sessions[0]
      if (firstSession) {
        setSelectedSessionId(firstSession.id)
        setLoadingSessionDetail(true)
        try {
          setSelectedSessionDetail(await fetchSessionDetail(firstSession.id))
        } finally {
          setLoadingSessionDetail(false)
        }
      } else {
        setSelectedSessionId(null)
        setSelectedSessionDetail(null)
      }
    } finally {
      setLoadingWorkspace(false)
    }
  }

  async function handleSelectSession(sessionId: number) {
    setSelectedSessionId(sessionId)
    setLoadingSessionDetail(true)
    try {
      setSelectedSessionDetail(await fetchSessionDetail(sessionId))
    } finally {
      setLoadingSessionDetail(false)
    }
  }

  function saveOpenAi() {
    if (openAiKey.trim()) {
      localStorage.setItem(OPENAI_STORAGE_KEY, openAiKey.trim())
      setOpenAiStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      localStorage.removeItem(OPENAI_STORAGE_KEY)
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
    }
  }

  function saveTwilio() {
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

  async function handleTestOpenAi() {
    if (!openAiKey.trim()) {
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setOpenAiStatus({ state: 'amber', text: 'Testing connection' })
    try {
      await testOpenAiKey(openAiKey.trim())
      setOpenAiStatus({ state: 'green', text: 'Connected' })
    } catch (error) {
      setOpenAiStatus({ state: 'red', text: error instanceof Error ? error.message : 'Connection failed' })
    }
  }

  async function handleTestTwilio() {
    if (!twilioSid.trim() || !twilioToken.trim()) {
      setTwilioStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setTwilioStatus({ state: 'amber', text: 'Testing connection' })
    try {
      const payload = await testTwilioConnection(twilioSid.trim(), twilioToken.trim())
      setTwilioStatus({ state: 'green', text: payload.message ?? 'Connected' })
    } catch (error) {
      setTwilioStatus({ state: 'red', text: error instanceof Error ? error.message : 'Connection failed' })
    }
  }

  async function handleSaveProject() {
    const project = await saveProject({
      name: projectName,
      project_type: projectType,
      description: projectDescription,
      target_issue_id: targetIssueId,
      default_agent: 'Expert Agent',
      platform_context: platformContext,
    })
    const nextProjects = projects.filter((item) => item.id !== project.id)
    setProjects([project, ...nextProjects])
    await loadWorkspace(project.id)
  }

  async function handleRefreshArtifact(artifactId: number) {
    if (!workspace) return
    setRefreshingArtifactId(artifactId)
    try {
      await refreshArtifact(artifactId, 'PM-triggered update from the current project knowledge model.')
      await loadWorkspace(workspace.project.id)
    } finally {
      setRefreshingArtifactId(null)
    }
  }

  async function handleReviewArtifact(artifactId: number, reviewStatus: string) {
    if (!workspace) return
    setReviewingArtifactId(artifactId)
    try {
      await reviewArtifact(
        artifactId,
        reviewStatus,
        reviewStatus === 'confirmed'
          ? 'PM confirmed this output after review.'
          : 'PM marked this output for additional review.',
      )
      await loadWorkspace(workspace.project.id)
    } finally {
      setReviewingArtifactId(null)
    }
  }

  async function handleRunContextQuery() {
    if (!workspace || !contextQuery.trim()) return
    setLoadingContextQuery(true)
    try {
      const response = await queryProjectContext(workspace.project.id, contextQuery.trim())
      setContextResults(response.results)
      setActiveNav('knowledge')
    } finally {
      setLoadingContextQuery(false)
    }
  }

  async function handleGenerateDecomposition() {
    if (!workspace) return
    setGeneratingDecomposition(true)
    try {
      await generateDecomposition(
        workspace.project.id,
        'PM-triggered decomposition package from the current project knowledge model.',
      )
      await loadWorkspace(workspace.project.id)
      setActiveNav('outputs')
    } finally {
      setGeneratingDecomposition(false)
    }
  }

  async function handleGenerateTestingPackage() {
    if (!workspace) return
    setGeneratingTestingPackage(true)
    try {
      await generateTestingPackage(
        workspace.project.id,
        'PM-triggered QE testing package from the current project knowledge model and decomposition outputs.',
      )
      await loadWorkspace(workspace.project.id)
      setActiveNav('outputs')
    } finally {
      setGeneratingTestingPackage(false)
    }
  }

  async function handleSaveArtifactReview(
    artifactId: number,
    feedback: Omit<ArtifactReviewFeedback, 'artifact_id'>,
  ) {
    setSavingArtifactReviewId(artifactId)
    try {
      const response = await saveArtifactReviewFeedback(artifactId, feedback)
      setArtifactReviewRubric(response.rubric)
      setArtifactReviewFeedback((current) => ({
        ...current,
        [artifactId]: response.feedback,
      }))
    } finally {
      setSavingArtifactReviewId(null)
    }
  }

  return (
    <Theme theme="g100">
      <SettingsDrawer
        drawerOpen={drawerOpen}
        drawerPinned={drawerPinned}
        onOpen={() => setDrawerOpen(true)}
        onCloseIfNotPinned={() => {
          if (!drawerPinned) setDrawerOpen(false)
        }}
        onTogglePinned={() => setDrawerPinned((current) => !current)}
        openAiKey={openAiKey}
        twilioSid={twilioSid}
        twilioToken={twilioToken}
        openAiStatus={openAiStatus}
        twilioStatus={twilioStatus}
        projects={projects}
        selectedProjectId={selectedProjectId}
        projectName={projectName}
        projectType={projectType}
        projectDescription={projectDescription}
        targetIssueId={targetIssueId}
        platformContext={platformContext}
        roleMode={roleMode}
        notes={notes}
        onChangeOpenAiKey={setOpenAiKey}
        onChangeTwilioSid={setTwilioSid}
        onChangeTwilioToken={setTwilioToken}
        onSelectProject={(projectId) => void loadWorkspace(projectId)}
        onChangeProjectName={setProjectName}
        onChangeProjectType={(value) => setProjectType(value as Project['project_type'])}
        onChangeProjectDescription={setProjectDescription}
        onChangeTargetIssueId={setTargetIssueId}
        onChangePlatformContext={setPlatformContext}
        onChangeRoleMode={setRoleMode}
        onChangeNotes={setNotes}
        onSaveOpenAi={saveOpenAi}
        onTestOpenAi={() => void handleTestOpenAi()}
        onSaveTwilio={saveTwilio}
        onTestTwilio={() => void handleTestTwilio()}
        onSaveProject={() => void handleSaveProject()}
      />

      <Header aria-label="Expert Agent">
        <HeaderName href="#" prefix="WDTS">
          Expert Agent
        </HeaderName>
      </Header>

      <Content className="workspace-shell">
        <WorkspaceNav
          projectName={workspace?.project.name ?? projectName}
          health={health}
          roleCount={roleCount}
          agentName={workspace?.project.default_agent ?? 'Expert Agent'}
          activeNav={activeNav}
          onSelectNav={setActiveNav}
        />

        <main className="workspace-main">
          <WorkspaceHero
            onContinueDiscovery={() => setActiveNav('sessions')}
            onUpdateArtifacts={() => {
              setActiveNav('outputs')
              const firstArtifact = workspace?.artifacts[0]
              if (firstArtifact) {
                void handleRefreshArtifact(firstArtifact.id)
              }
            }}
            onReviewSessions={() => setActiveNav('sessions')}
          />
          <WorkspacePanel
            activeNav={activeNav}
            workspace={workspace}
            loadingWorkspace={loadingWorkspace}
            metrics={metrics}
            selectedSessionId={selectedSessionId}
            selectedSessionDetail={selectedSessionDetail}
            loadingSessionDetail={loadingSessionDetail}
            refreshingArtifactId={refreshingArtifactId}
            reviewingArtifactId={reviewingArtifactId}
            savingArtifactReviewId={savingArtifactReviewId}
            contextQuery={contextQuery}
            contextResults={contextResults}
            loadingContextQuery={loadingContextQuery}
            generatingDecomposition={generatingDecomposition}
            generatingTestingPackage={generatingTestingPackage}
            artifactReviewRubric={artifactReviewRubric}
            artifactReviewFeedback={artifactReviewFeedback}
            onSelectSession={(sessionId) => void handleSelectSession(sessionId)}
            onRefreshArtifact={(artifactId) => void handleRefreshArtifact(artifactId)}
            onReviewArtifact={(artifactId, reviewStatus) => void handleReviewArtifact(artifactId, reviewStatus)}
            onChangeContextQuery={setContextQuery}
            onRunContextQuery={() => void handleRunContextQuery()}
            onGenerateDecomposition={() => void handleGenerateDecomposition()}
            onGenerateTestingPackage={() => void handleGenerateTestingPackage()}
            onSaveArtifactReview={(artifactId, feedback) => void handleSaveArtifactReview(artifactId, feedback)}
          />
        </main>
      </Content>
    </Theme>
  )
}
