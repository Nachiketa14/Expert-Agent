import { useCallback, useEffect, useMemo, useState } from 'react'
import { AppBar, Box, Toolbar, Typography } from '@mui/material'

import './App.css'
import {
  addArtifact,
  addProjectDocument,
  assignProjectSme,
  createSampleWorkspace,
  deleteProject as deleteProjectApi,
  ensureWorkspace,
  extractFiles,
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
  saveSme,
  saveArtifactReviewFeedback,
  testOpenAiKey,
  testTwilioConnection,
} from './api'
import { ProjectSetupPanel } from './components/ProjectSetupPanel'
import { SettingsDrawer } from './components/SettingsDrawer'
import { WorkspaceHero } from './components/WorkspaceHero'
import { WorkspaceNav } from './components/WorkspaceNav'
import { WorkspacePanel } from './components/WorkspacePanel'
import {
  customerOrganizationOptions,
  defaultProjectSeed,
  emptyProjectSeed,
  phoneCountryOptions,
  standardArtifactSeed,
  verticalOptions,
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
const OTHER_ORGANIZATION_VALUE = '__other__'
const OTHER_VERTICAL_VALUE = '__other__'

function formatPhoneInput(country: string, value: string) {
  const digits = value.replace(/\D/g, '')
  if (country === 'us' || country === 'ca') {
    const trimmed = digits.slice(0, 10)
    if (trimmed.length <= 3) return trimmed
    if (trimmed.length <= 6) return `(${trimmed.slice(0, 3)}) ${trimmed.slice(3)}`
    return `(${trimmed.slice(0, 3)}) ${trimmed.slice(3, 6)}-${trimmed.slice(6)}`
  }
  const dialCode = phoneCountryOptions.find((option) => option.value === country)?.dialCode ?? '+'
  const trimmed = digits.slice(0, 15)
  if (!trimmed) return dialCode
  const groups = trimmed.match(/.{1,3}/g) ?? []
  return `${dialCode} ${groups.join(' ')}`.trim()
}

function normalizeEmail(value: string) {
  return value.trim().toLowerCase()
}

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
  const [savingProject, setSavingProject] = useState(false)
  const [savingSme, setSavingSme] = useState(false)
  const [savingSourceMaterial, setSavingSourceMaterial] = useState(false)
  const [isCreatingProject, setIsCreatingProject] = useState(false)

  const [openAiKey, setOpenAiKey] = useState('')
  const [twilioSid, setTwilioSid] = useState('')
  const [twilioToken, setTwilioToken] = useState('')
  const [projectName, setProjectName] = useState(defaultProjectSeed.name)
  const [projectType, setProjectType] = useState<Project['project_type']>(defaultProjectSeed.project_type)
  const [projectDescription, setProjectDescription] = useState(defaultProjectSeed.description)
  const [targetIssueId, setTargetIssueId] = useState(defaultProjectSeed.target_issue_id)
  const [platformContext, setPlatformContext] = useState(defaultProjectSeed.platform_context)
  const [projectOrganizations, setProjectOrganizations] = useState<string[]>(defaultProjectSeed.organizations)
  const [projectOrganizationOther, setProjectOrganizationOther] = useState('')
  const [projectVerticals, setProjectVerticals] = useState<string[]>(defaultProjectSeed.verticals)
  const [roleMode, setRoleMode] = useState('game_designer')
  const [notes, setNotes] = useState(
    'Ask one question at a time, keep the tone conversational, and stay grounded in business workflows, rules, exceptions, and operator impact.',
  )
  const [smeName, setSmeName] = useState('')
  const [smePhoneCountry, setSmePhoneCountry] = useState('us')
  const [smeWhatsappPhone, setSmeWhatsappPhone] = useState('')
  const [smeEmail, setSmeEmail] = useState('')
  const [smeLinkedinContent, setSmeLinkedinContent] = useState('')
  const [smeTitle, setSmeTitle] = useState('')
  const [smeOrganization, setSmeOrganization] = useState('')
  const [smeOrganizationChoice, setSmeOrganizationChoice] = useState('')
  const [smeTeam, setSmeTeam] = useState('')
  const [smeRoleMode, setSmeRoleMode] = useState('product')
  const [smeVertical, setSmeVertical] = useState('')
  const [smeVerticalChoice, setSmeVerticalChoice] = useState('')
  const [smeExpertise, setSmeExpertise] = useState('')
  const [smeNotes, setSmeNotes] = useState('')
  const [smeScope, setSmeScope] = useState('')
  const [sourceTitle, setSourceTitle] = useState('')
  const [sourceType, setSourceType] = useState('notes')
  const [sourceContent, setSourceContent] = useState('')
  const [sourceReferenceLink, setSourceReferenceLink] = useState('')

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

  const resetToEmptyProjectState = useCallback(() => {
    setWorkspace(null)
    setProjects([])
    setSelectedProjectId(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setProjectName(emptyProjectSeed.name)
    setProjectType(emptyProjectSeed.project_type)
    setProjectDescription(emptyProjectSeed.description)
    setTargetIssueId(emptyProjectSeed.target_issue_id)
    setPlatformContext(emptyProjectSeed.platform_context)
    setProjectOrganizations(emptyProjectSeed.organizations)
    setProjectOrganizationOther('')
    setProjectVerticals(emptyProjectSeed.verticals)
    setSmeName('')
    setSmePhoneCountry('us')
    setSmeWhatsappPhone('')
    setSmeEmail('')
    setSmeLinkedinContent('')
    setSmeTitle('')
    setSmeOrganization('')
    setSmeOrganizationChoice('')
    setSmeTeam('')
    setSmeRoleMode('product')
    setSmeVertical('')
    setSmeVerticalChoice('')
    setSmeExpertise('')
    setSmeNotes('')
    setSmeScope('')
    setIsCreatingProject(true)
    setActiveNav('overview')
  }, [])

  async function ensureStandardArtifacts(project: Project, currentWorkspace: WorkspaceResponse) {
    const existingTypes = new Set(currentWorkspace.artifacts.map((artifact) => artifact.artifact_type))
    const missingArtifacts = standardArtifactSeed(project.project_type).filter(
      (artifact) => !existingTypes.has(artifact.artifact_type),
    )
    if (missingArtifacts.length === 0) {
      return currentWorkspace
    }
    await Promise.all(
      missingArtifacts.map((artifact) =>
        addArtifact({
          project_id: project.id,
          artifact_type: artifact.artifact_type,
          title: artifact.title,
          content: artifact.content,
        }),
      ),
    )
    return fetchWorkspace(project.id)
  }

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

  const loadWorkspace = useCallback(async (projectId: number) => {
    setLoadingWorkspace(true)
    try {
      const initialPayload = await fetchWorkspace(projectId)
      const payload = await ensureStandardArtifacts(initialPayload.project, initialPayload)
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
      setProjectOrganizations(payload.project.organizations)
      setProjectOrganizationOther('')
      setProjectVerticals(payload.project.verticals)
      setIsCreatingProject(false)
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
  }, [])

  const rehydrateFromBackend = useCallback(async () => {
    const workspaceData = await ensureWorkspace()
    setProjects(workspaceData.projects)
    if (workspaceData.workspace) {
      await loadWorkspace(workspaceData.workspace.project.id)
    } else {
      resetToEmptyProjectState()
    }
  }, [loadWorkspace, resetToEmptyProjectState])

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
        if (workspaceData.workspace) {
          await loadWorkspace(workspaceData.workspace.project.id)
        } else {
          resetToEmptyProjectState()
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
  }, [loadWorkspace, resetToEmptyProjectState])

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
    setSavingProject(true)
    try {
      const shouldBootstrapArtifacts = isCreatingProject
      const project = await saveProject({
        name: projectName,
        project_type: projectType,
        description: projectDescription,
        target_issue_id: targetIssueId,
        default_agent: 'Expert Agent',
        platform_context: platformContext,
        organizations: [
          ...projectOrganizations.filter((item) => item !== 'Other'),
          ...projectOrganizationOther.split(',').map((item) => item.trim()).filter(Boolean),
        ],
        verticals: projectVerticals,
      })
      if (shouldBootstrapArtifacts) {
        await Promise.all(
          standardArtifactSeed(project.project_type).map((artifact) =>
            addArtifact({
              project_id: project.id,
              artifact_type: artifact.artifact_type,
              title: artifact.title,
              content: artifact.content,
            }),
          ),
        )
      }
      const nextProjects = projects.filter((item) => item.id !== project.id)
      setProjects([project, ...nextProjects])
      await loadWorkspace(project.id)
    } finally {
      setSavingProject(false)
    }
  }

  function handleStartNewProject() {
    setActiveNav('overview')
    setIsCreatingProject(true)
    setWorkspace(null)
    setSelectedProjectId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    setProjectName(emptyProjectSeed.name)
    setProjectType(emptyProjectSeed.project_type)
    setProjectDescription(emptyProjectSeed.description)
    setTargetIssueId(emptyProjectSeed.target_issue_id)
    setPlatformContext(emptyProjectSeed.platform_context)
    setProjectOrganizations(emptyProjectSeed.organizations)
    setProjectOrganizationOther('')
    setProjectVerticals(emptyProjectSeed.verticals)
    setSmeName('')
    setSmePhoneCountry('us')
    setSmeWhatsappPhone('')
    setSmeEmail('')
    setSmeLinkedinContent('')
    setSmeTitle('')
    setSmeOrganization('')
    setSmeOrganizationChoice('')
    setSmeTeam('')
    setSmeRoleMode('product')
    setSmeVertical('')
    setSmeVerticalChoice('')
    setSmeExpertise('')
    setSmeNotes('')
    setSmeScope('')
  }

  async function handleCreateSampleWorkspace() {
    setLoadingWorkspace(true)
    try {
      const workspaceData = await createSampleWorkspace()
      setProjects(workspaceData.projects)
      setWorkspace(workspaceData.workspace)
      if (workspaceData.workspace) {
        await loadWorkspace(workspaceData.workspace.project.id)
      }
    } finally {
      setLoadingWorkspace(false)
    }
  }

  async function handleSaveProjectSme() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId) return
    setSavingSme(true)
    try {
      const profile = await saveSme({
        name: smeName,
        whatsapp_phone: smeWhatsappPhone,
        email: smeEmail,
        linkedin_content: smeLinkedinContent,
        title: smeTitle,
        organization: smeOrganization,
        team: smeTeam,
        role_mode: smeRoleMode,
        vertical: smeVertical,
        expertise: smeExpertise,
        notes: smeNotes,
      })
      await assignProjectSme(projectId, {
        sme_profile_id: profile.id,
        scope: smeScope,
        notes: smeNotes,
      })
      await loadWorkspace(projectId)
      setSmeName('')
      setSmePhoneCountry('us')
      setSmeWhatsappPhone('')
      setSmeEmail('')
      setSmeLinkedinContent('')
      setSmeTitle('')
      setSmeOrganization('')
      setSmeOrganizationChoice('')
      setSmeTeam('')
      setSmeRoleMode('product')
      setSmeVertical('')
      setSmeVerticalChoice('')
      setSmeExpertise('')
      setSmeNotes('')
      setSmeScope('')
    } finally {
      setSavingSme(false)
    }
  }

  async function handleUploadSmeLinkedinContent(file: File | null) {
    if (!file) return
    const content = await file.text()
    setSmeLinkedinContent((current) => (current.trim() ? `${current.trim()}\n\n${content.trim()}` : content.trim()))
  }

  function handleChangeSmePhoneCountry(value: string) {
    setSmePhoneCountry(value)
    setSmeWhatsappPhone('')
  }

  function handleChangeProjectOrganizations(value: string[]) {
    setProjectOrganizations(value)
    if (!value.includes('Other')) {
      setProjectOrganizationOther('')
    }
  }

  function handleChangeSmeWhatsappPhone(value: string) {
    setSmeWhatsappPhone(formatPhoneInput(smePhoneCountry, value))
  }

  function handleChangeSmeEmail(value: string) {
    setSmeEmail(normalizeEmail(value))
  }

  function handleChangeSmeOrganizationChoice(value: string) {
    setSmeOrganizationChoice(value)
    if (!value) {
      setSmeOrganization('')
      return
    }
    if (value === OTHER_ORGANIZATION_VALUE) {
      setSmeOrganization('')
      return
    }
    setSmeOrganization(value)
  }

  function handleChangeSmeOrganization(value: string) {
    setSmeOrganization(value)
    const matchingOption = customerOrganizationOptions.find((option) => option === value)
    setSmeOrganizationChoice(matchingOption ?? OTHER_ORGANIZATION_VALUE)
  }

  function handleChangeSmeVerticalChoice(value: string) {
    setSmeVerticalChoice(value)
    if (!value) {
      setSmeVertical('')
      return
    }
    if (value === OTHER_VERTICAL_VALUE) {
      setSmeVertical('')
      return
    }
    setSmeVertical(value)
  }

  function handleChangeSmeVertical(value: string) {
    setSmeVertical(value)
    const matchingOption = verticalOptions.find((option) => option === value)
    setSmeVerticalChoice(matchingOption ?? OTHER_VERTICAL_VALUE)
  }

  async function handleUploadSourceMaterial(file: File | null) {
    if (!file) return
    const extracted = await extractFiles(openAiKey.trim(), [file])
    const nextText = extracted[0]?.text ?? ''
    setSourceContent((current) => (current.trim() ? `${current.trim()}\n\n${nextText.trim()}` : nextText.trim()))
    if (!sourceTitle.trim()) {
      setSourceTitle(file.name.replace(/\.[^.]+$/, ''))
    }
  }

  async function handleSaveSourceMaterial() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId) return
    setSavingSourceMaterial(true)
    try {
      const content =
        sourceType === 'confluence_page'
          ? [sourceReferenceLink.trim() ? `Confluence page: ${sourceReferenceLink.trim()}` : '', sourceContent.trim()]
              .filter(Boolean)
              .join('\n\n')
          : sourceContent.trim()
      await addProjectDocument(projectId, {
        title: sourceTitle,
        source_type: sourceType,
        content,
      })
      await loadWorkspace(projectId)
      setSourceTitle('')
      setSourceType('notes')
      setSourceContent('')
      setSourceReferenceLink('')
      setActiveNav('sources')
    } finally {
      setSavingSourceMaterial(false)
    }
  }

  async function handleDeleteProject() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId || !workspace) return
    const confirmed = window.confirm(
      `Delete project "${workspace.project.name}"? This will remove its sessions, source materials, knowledge, artifacts, and only delete SMEs that are not attached to any other project.`,
    )
    if (!confirmed) return

    setWorkspace(null)
    setSelectedProjectId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    await deleteProjectApi(projectId)
    await rehydrateFromBackend()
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
    <>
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
        projectOrganizations={projectOrganizations}
        projectOrganizationOther={projectOrganizationOther}
        projectVerticals={projectVerticals}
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
        onChangeProjectOrganizations={handleChangeProjectOrganizations}
        onChangeProjectOrganizationOther={setProjectOrganizationOther}
        onChangeProjectVerticals={setProjectVerticals}
        onChangeRoleMode={setRoleMode}
        onChangeNotes={setNotes}
        onSaveOpenAi={saveOpenAi}
        onTestOpenAi={() => void handleTestOpenAi()}
        onSaveTwilio={saveTwilio}
        onTestTwilio={() => void handleTestTwilio()}
        onSaveProject={() => void handleSaveProject()}
      />

      <AppBar position="sticky" color="inherit" elevation={0} sx={{ borderBottom: '1px solid #dde3e8' }}>
        <Toolbar sx={{ minHeight: '48px !important' }}>
          <Typography variant="subtitle2" sx={{ letterSpacing: '0.08em', textTransform: 'uppercase', color: 'primary.main', mr: 1 }}>
            WDTS
          </Typography>
          <Typography variant="h6" component="div">
            Expert Agent
          </Typography>
        </Toolbar>
      </AppBar>

      <Box className="workspace-shell">
        <WorkspaceNav
          projectName={workspace?.project.name ?? projectName}
          health={health}
          roleCount={roleCount}
          agentName={workspace?.project.default_agent ?? 'Expert Agent'}
          projects={projects}
          selectedProjectId={selectedProjectId}
          activeNav={activeNav}
          onCreateProject={handleStartNewProject}
          onSelectProject={(projectId) => void loadWorkspace(projectId)}
          onSelectNav={setActiveNav}
        />

        <main className="workspace-main">
          <WorkspaceHero
            onCreateProject={() => handleStartNewProject()}
            onCreateSampleProject={() => void handleCreateSampleWorkspace()}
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
          {activeNav === 'overview' ? (
            <ProjectSetupPanel
              workspaceProjectName={workspace?.project.name}
              hasWorkspace={Boolean(workspace)}
              isCreatingProject={isCreatingProject}
              projectName={projectName}
              projectType={projectType}
              projectDescription={projectDescription}
              targetIssueId={targetIssueId}
              platformContext={platformContext}
              projectOrganizations={projectOrganizations}
              projectOrganizationOther={projectOrganizationOther}
              projectVerticals={projectVerticals}
              savingProject={savingProject}
              savingSme={savingSme}
              projectSmes={workspace?.smes ?? []}
              smeName={smeName}
              smePhoneCountry={smePhoneCountry}
              smeWhatsappPhone={smeWhatsappPhone}
              smeEmail={smeEmail}
              smeLinkedinContent={smeLinkedinContent}
              smeTitle={smeTitle}
              smeOrganization={smeOrganization}
              smeOrganizationChoice={smeOrganizationChoice}
              smeTeam={smeTeam}
              smeRoleMode={smeRoleMode}
              smeVertical={smeVertical}
              smeVerticalChoice={smeVerticalChoice}
              smeExpertise={smeExpertise}
              smeNotes={smeNotes}
              smeScope={smeScope}
              onStartNewProject={handleStartNewProject}
              onChangeProjectName={setProjectName}
              onChangeProjectType={setProjectType}
              onChangeProjectDescription={setProjectDescription}
              onChangeTargetIssueId={setTargetIssueId}
              onChangePlatformContext={setPlatformContext}
              onChangeProjectOrganizations={handleChangeProjectOrganizations}
              onChangeProjectOrganizationOther={setProjectOrganizationOther}
              onChangeProjectVerticals={setProjectVerticals}
              onSaveProject={() => void handleSaveProject()}
              onDeleteProject={() => void handleDeleteProject()}
              onChangeSmeName={setSmeName}
              onChangeSmePhoneCountry={handleChangeSmePhoneCountry}
              onChangeSmeWhatsappPhone={handleChangeSmeWhatsappPhone}
              onChangeSmeEmail={handleChangeSmeEmail}
              onChangeSmeLinkedinContent={setSmeLinkedinContent}
              onUploadSmeLinkedinContent={(file) => void handleUploadSmeLinkedinContent(file)}
              onChangeSmeTitle={setSmeTitle}
              onChangeSmeOrganization={handleChangeSmeOrganization}
              onChangeSmeOrganizationChoice={handleChangeSmeOrganizationChoice}
              onChangeSmeTeam={setSmeTeam}
              onChangeSmeRoleMode={setSmeRoleMode}
              onChangeSmeVertical={handleChangeSmeVertical}
              onChangeSmeVerticalChoice={handleChangeSmeVerticalChoice}
              onChangeSmeExpertise={setSmeExpertise}
              onChangeSmeNotes={setSmeNotes}
              onChangeSmeScope={setSmeScope}
              onSaveProjectSme={() => void handleSaveProjectSme()}
            />
          ) : null}
          {activeNav !== 'overview' ? (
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
              sourceTitle={sourceTitle}
              sourceType={sourceType}
              sourceContent={sourceContent}
              sourceReferenceLink={sourceReferenceLink}
              savingSourceMaterial={savingSourceMaterial}
              onSelectSession={(sessionId) => void handleSelectSession(sessionId)}
              onRefreshArtifact={(artifactId) => void handleRefreshArtifact(artifactId)}
              onReviewArtifact={(artifactId, reviewStatus) => void handleReviewArtifact(artifactId, reviewStatus)}
              onChangeContextQuery={setContextQuery}
              onRunContextQuery={() => void handleRunContextQuery()}
              onGenerateDecomposition={() => void handleGenerateDecomposition()}
              onGenerateTestingPackage={() => void handleGenerateTestingPackage()}
              onSaveArtifactReview={(artifactId, feedback) => void handleSaveArtifactReview(artifactId, feedback)}
              onChangeSourceTitle={setSourceTitle}
              onChangeSourceType={setSourceType}
              onChangeSourceContent={setSourceContent}
              onChangeSourceReferenceLink={setSourceReferenceLink}
              onUploadSourceMaterial={(file) => void handleUploadSourceMaterial(file)}
              onSaveSourceMaterial={() => void handleSaveSourceMaterial()}
            />
          ) : null}
        </main>
      </Box>
    </>
  )
}
