import SearchIcon from '@mui/icons-material/Search'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Alert, AppBar, Box, Button, Card, CardContent, Chip, FormControl, InputAdornment, InputLabel, MenuItem, Select, Snackbar, Stack, Tab, Tabs, TextField, Toolbar, Typography } from '@mui/material'
import { ThemeProvider, createTheme } from '@mui/material/styles'

import './App.css'
import {
  addArtifact,
  addProjectDocument,
  assignProjectSme,
  createSampleWorkspace,
  deleteArtifact,
  deleteProjectDocument,
  deleteProject as deleteProjectApi,
  deleteProjectSme,
  deleteSession,
  ensureWorkspace,
  extractFiles,
  fetchArtifactReviewFeedback,
  fetchConfig,
  fetchHealth,
  fetchSessionDetail,
  fetchWorkspace,
  generateDecomposition,
  generateTestingPackage,
  publishJpd,
  publishArtifactToConfluence,
  queryProjectContext,
  refreshArtifact,
  reviewArtifact,
  saveArtifactTargetUrl,
  saveProject,
  saveSession,
  saveSme,
  saveArtifactReviewFeedback,
  testOpenAiKey,
  testTwilioConnection,
  uploadProjectDocument,
  validateJpd,
  continueSessionInterview,
} from './api'
import { ProjectSetupPanel } from './components/ProjectSetupPanel'
import { SettingsDrawer } from './components/SettingsDrawer'
import { WorkspacePanel } from './components/WorkspacePanel'
import {
  customerOrganizationOptions,
  defaultProjectSeed,
  emptyProjectSeed,
  phoneCountryOptions,
  standardArtifactSeed,
  verticalToneMap,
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

function normalizeProject(project: Project): Project {
  return {
    ...project,
    creator: project.creator ?? '',
    collaborators: project.collaborators ?? [],
    plan_id: project.plan_id ?? project.target_issue_id ?? project.cr_id ?? '',
    confluence_page_url: project.confluence_page_url ?? '',
    cr_id: project.cr_id ?? '',
    target_issue_id: project.target_issue_id ?? '',
    organizations: project.organizations ?? [],
    verticals: project.verticals ?? [],
  }
}

function WdtsMark() {
  return (
    <Box sx={{ width: 54, height: 54, display: 'grid', placeItems: 'center' }}>
      <svg viewBox="0 0 120 120" width="48" height="48" aria-hidden="true">
        <path d="M20 61c0-18 17-29 40-54 23 25 40 36 40 54 0 18-13 30-29 30-6 0-11-2-13-5 0 0 1 9 8 18H54c7-9 8-18 8-18-2 3-7 5-13 5-16 0-29-12-29-30Z" fill="none" stroke="#1f1f1f" strokeWidth="6" strokeLinejoin="round" />
        <path d="M60 34 74 48 60 62 46 48Z" fill="#A32136" />
        <circle cx="56" cy="49" r="4.2" fill="#111" />
        <circle cx="64" cy="49" r="4.2" fill="#111" />
        <circle cx="60" cy="43" r="4.2" fill="#111" />
        <rect x="58.8" y="51.8" width="2.4" height="8.2" fill="#111" />
        <path d="M60 61c-2 0-3.8 1.2-4.5 3.1h9C63.8 62.2 62 61 60 61Z" fill="#111" />
      </svg>
    </Box>
  )
}

const theme = createTheme({
  palette: {
    primary: { main: '#A32136' },
    secondary: { main: '#7a7a7a' },
    background: { default: '#f4f4f4', paper: '#ffffff' },
    text: { primary: '#3b3b3b' },
  },
})

export default function App() {
  const [, setHealth] = useState('checking')
  const [, setRoleCount] = useState(0)
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [workspace, setWorkspace] = useState<WorkspaceResponse | null>(null)
  const [selectedSmeId, setSelectedSmeId] = useState<number | null>(null)
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null)
  const [selectedSessionDetail, setSelectedSessionDetail] = useState<DiscoverySessionDetail | null>(null)
  const [loadingSessionDetail, setLoadingSessionDetail] = useState(false)
  const [refreshingArtifactId, setRefreshingArtifactId] = useState<number | null>(null)
  const [reviewingArtifactId, setReviewingArtifactId] = useState<number | null>(null)
  const [publishingConfluenceArtifactId, setPublishingConfluenceArtifactId] = useState<number | null>(null)
  const [savingArtifactTargetUrlId, setSavingArtifactTargetUrlId] = useState<number | null>(null)
  const [contextQuery, setContextQuery] = useState('')
  const [contextResults, setContextResults] = useState<ContextQueryResult[]>([])
  const [loadingContextQuery, setLoadingContextQuery] = useState(false)
  const [generatingDecomposition, setGeneratingDecomposition] = useState(false)
  const [generatingTestingPackage, setGeneratingTestingPackage] = useState(false)
  const [validatingJpd, setValidatingJpd] = useState(false)
  const [publishingJpd, setPublishingJpd] = useState(false)
  const [serverOpenAiAvailable, setServerOpenAiAvailable] = useState(false)
  const [artifactReviewRubric, setArtifactReviewRubric] = useState<RubricPayload | null>(null)
  const [artifactReviewFeedback, setArtifactReviewFeedback] = useState<Record<number, ArtifactReviewFeedback | null>>({})
  const [savingArtifactReviewId, setSavingArtifactReviewId] = useState<number | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [drawerPinned, setDrawerPinned] = useState(false)
  const [flashMessage, setFlashMessage] = useState<{ severity: 'success' | 'info' | 'warning' | 'error'; text: string } | null>(null)
  const [activeNav, setActiveNav] = useState<NavKey>('overview')
  const [loadingWorkspace, setLoadingWorkspace] = useState(true)
  const [savingProject, setSavingProject] = useState(false)
  const [savingSme, setSavingSme] = useState(false)
  const [savingSourceMaterial, setSavingSourceMaterial] = useState(false)
  const [isCreatingProject, setIsCreatingProject] = useState(false)
  const [projectEditMode, setProjectEditMode] = useState(false)
  const [showSmeForm, setShowSmeForm] = useState(false)
  const [showSessionForm, setShowSessionForm] = useState(false)
  const [showSourceForm, setShowSourceForm] = useState(false)
  const [projectSearch, setProjectSearch] = useState('')
  const [projectVerticalFilter, setProjectVerticalFilter] = useState('')

  const [openAiKey, setOpenAiKey] = useState('')
  const [twilioSid, setTwilioSid] = useState('')
  const [twilioToken, setTwilioToken] = useState('')
  const [projectName, setProjectName] = useState(defaultProjectSeed.name)
  const [projectType, setProjectType] = useState<Project['project_type']>(defaultProjectSeed.project_type)
  const [projectDescription, setProjectDescription] = useState(defaultProjectSeed.description)
  const [projectCreator, setProjectCreator] = useState(defaultProjectSeed.creator)
  const [projectCollaborators, setProjectCollaborators] = useState(defaultProjectSeed.collaborators.join(', '))
  const [projectPlanId, setProjectPlanId] = useState(defaultProjectSeed.plan_id)
  const [projectConfluencePageUrl, setProjectConfluencePageUrl] = useState(defaultProjectSeed.confluence_page_url)
  const [projectCrId, setProjectCrId] = useState(defaultProjectSeed.cr_id)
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
  const [pendingSourceFile, setPendingSourceFile] = useState<File | null>(null)
  const [selectedSourceId, setSelectedSourceId] = useState<number | null>(null)
  const [editingSmeId, setEditingSmeId] = useState<number | null>(null)
  const [creatingSession, setCreatingSession] = useState(false)
  const [interviewingSession, setInterviewingSession] = useState(false)
  const [editingSessionId, setEditingSessionId] = useState<number | null>(null)
  const [newSessionTitle, setNewSessionTitle] = useState('')
  const [newSessionMode, setNewSessionMode] = useState('async')
  const [newSessionSmeId, setNewSessionSmeId] = useState<number | ''>('')
  const [newSessionSummary, setNewSessionSummary] = useState('')
  const [newSessionTopic, setNewSessionTopic] = useState('')
  const [newSessionTimestamp, setNewSessionTimestamp] = useState(new Date().toISOString().slice(0, 16))
  const [interviewMessage, setInterviewMessage] = useState('')
  const [recordingSupported, setRecordingSupported] = useState(false)
  const [isRecordingTranscript, setIsRecordingTranscript] = useState(false)
  const [editingSourceId, setEditingSourceId] = useState<number | null>(null)
  type SpeechRecognitionLike = {
    continuous: boolean
    interimResults: boolean
    start: () => void
    stop: () => void
    onresult: ((event: { resultIndex: number; results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
    onend: (() => void) | null
  }
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)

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
    setSelectedSmeId(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setSelectedSourceId(null)
    setProjectName(emptyProjectSeed.name)
    setProjectType(emptyProjectSeed.project_type)
    setProjectDescription(emptyProjectSeed.description)
    setProjectCreator(emptyProjectSeed.creator)
    setProjectCollaborators(emptyProjectSeed.collaborators.join(', '))
    setProjectPlanId(emptyProjectSeed.plan_id)
    setProjectConfluencePageUrl(emptyProjectSeed.confluence_page_url)
    setProjectCrId(emptyProjectSeed.cr_id)
    setTargetIssueId(emptyProjectSeed.target_issue_id)
    setPlatformContext(emptyProjectSeed.platform_context)
    setProjectOrganizations(emptyProjectSeed.organizations)
    setProjectOrganizationOther('')
    setProjectVerticals(emptyProjectSeed.verticals)
    setSmeName('')
    setSmePhoneCountry('us')
    setSmeWhatsappPhone('')
    setSmeEmail('')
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
    setProjectEditMode(false)
    setShowSmeForm(false)
    setShowSessionForm(false)
    setShowSourceForm(false)
    setEditingSmeId(null)
    setEditingSessionId(null)
    setEditingSourceId(null)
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
      const normalizedInitialPayload = {
        ...initialPayload,
        project: normalizeProject(initialPayload.project),
      }
      const payload = await ensureStandardArtifacts(normalizedInitialPayload.project, normalizedInitialPayload)
      const normalizedProject = normalizeProject(payload.project)
      const feedbackEntries = await Promise.all(
        payload.artifacts.map(async (artifact) => {
          const review = await fetchArtifactReviewFeedback(artifact.id)
          return [artifact.id, review.feedback] as const
        }),
      )
      setWorkspace({ ...payload, project: normalizedProject })
      setArtifactReviewFeedback(Object.fromEntries(feedbackEntries))
      setContextResults([])
      setSelectedProjectId(normalizedProject.id)
      setProjectName(normalizedProject.name)
      setProjectType(normalizedProject.project_type)
      setProjectDescription(normalizedProject.description)
      setProjectCreator(normalizedProject.creator ?? '')
      setProjectCollaborators((normalizedProject.collaborators ?? []).join(', '))
      setProjectPlanId(normalizedProject.plan_id ?? '')
      setProjectConfluencePageUrl(normalizedProject.confluence_page_url ?? '')
      setProjectCrId(normalizedProject.cr_id ?? '')
      setTargetIssueId(normalizedProject.target_issue_id)
      setPlatformContext(normalizedProject.platform_context)
      setProjectOrganizations(normalizedProject.organizations)
      setProjectOrganizationOther('')
      setProjectVerticals(normalizedProject.verticals)
      setIsCreatingProject(false)
      setProjectEditMode(false)
      setShowSmeForm(false)
      setShowSessionForm(false)
      setShowSourceForm(false)
      setEditingSmeId(null)
      setEditingSessionId(null)
      setEditingSourceId(null)
      setSelectedSmeId(payload.smes[0]?.id ?? null)
      setSelectedSourceId(payload.documents[0]?.id ?? null)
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
    setProjects(workspaceData.projects.map(normalizeProject))
    setWorkspace(null)
    setSelectedProjectId(null)
    setSelectedSmeId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setSelectedSourceId(null)
    setIsCreatingProject(false)
    setProjectEditMode(false)
    setShowSmeForm(false)
    setShowSessionForm(false)
    setShowSourceForm(false)
    setEditingSmeId(null)
    setEditingSessionId(null)
    setEditingSourceId(null)
  }, [])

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
        setServerOpenAiAvailable(Boolean(configData.runtime.server_credentials.openai))
        setArtifactReviewRubric(configData.artifact_review_rubric)
        setProjects(workspaceData.projects.map(normalizeProject))
        setWorkspace(null)
        setSelectedProjectId(null)
        setSelectedSmeId(null)
        setSelectedSessionId(null)
        setSelectedSessionDetail(null)
        setSelectedSourceId(null)
        setIsCreatingProject(false)
        setProjectEditMode(false)
        setShowSmeForm(false)
        setShowSessionForm(false)
        setShowSourceForm(false)
        setEditingSmeId(null)
        setEditingSessionId(null)
        setEditingSourceId(null)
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
        creator: projectCreator,
        collaborators: projectCollaborators.split(',').map((item) => item.trim()).filter(Boolean),
        plan_id: projectPlanId,
        confluence_page_url: projectConfluencePageUrl,
        cr_id: projectType === 'change_request_discovery' ? '' : projectCrId,
        target_issue_id: projectType === 'change_request_discovery' ? projectPlanId : targetIssueId,
        default_agent: 'Expert Agent',
        platform_context: platformContext,
        organizations: [
          ...projectOrganizations.filter((item) => item !== 'Other'),
          ...projectOrganizationOther.split(',').map((item) => item.trim()).filter(Boolean),
        ],
        verticals: projectVerticals.slice(0, 1),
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
      const normalizedProject = normalizeProject(project)
      const nextProjects = projects.filter((item) => item.id !== project.id)
      setProjects([normalizedProject, ...nextProjects])
      await loadWorkspace(project.id)
    } finally {
      setSavingProject(false)
    }
  }

  function handleStartNewProject() {
    setActiveNav('overview')
    setIsCreatingProject(true)
    setProjectEditMode(false)
    setShowSmeForm(false)
    setShowSessionForm(false)
    setShowSourceForm(false)
    setEditingSmeId(null)
    setEditingSessionId(null)
    setEditingSourceId(null)
    setWorkspace(null)
    setSelectedProjectId(null)
    setSelectedSmeId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setSelectedSourceId(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    setSelectedSourceId(null)
    setProjectName(emptyProjectSeed.name)
    setProjectType(emptyProjectSeed.project_type)
    setProjectDescription(emptyProjectSeed.description)
    setProjectCreator(emptyProjectSeed.creator)
    setProjectCollaborators(emptyProjectSeed.collaborators.join(', '))
    setProjectPlanId(emptyProjectSeed.plan_id)
    setProjectConfluencePageUrl(emptyProjectSeed.confluence_page_url)
    setProjectCrId(emptyProjectSeed.cr_id)
    setTargetIssueId(emptyProjectSeed.target_issue_id)
    setPlatformContext(emptyProjectSeed.platform_context)
    setProjectOrganizations(emptyProjectSeed.organizations)
    setProjectOrganizationOther('')
    setProjectVerticals(emptyProjectSeed.verticals)
    setSmeName('')
    setSmePhoneCountry('us')
    setSmeWhatsappPhone('')
    setSmeEmail('')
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
    setNewSessionTitle('')
    setNewSessionMode('async')
    setNewSessionSmeId('')
    setNewSessionSummary('')
    setNewSessionTopic('')
    setNewSessionTimestamp(new Date().toISOString().slice(0, 16))
  }

  async function handleCreateSampleWorkspace() {
    setLoadingWorkspace(true)
    try {
      const workspaceData = await createSampleWorkspace()
      setProjects(workspaceData.projects.map(normalizeProject))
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
        id: editingSmeId ?? undefined,
        name: smeName,
        whatsapp_phone: smeWhatsappPhone,
        email: smeEmail,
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
      setSelectedSmeId(profile.id)
      setSmeName('')
      setSmePhoneCountry('us')
      setSmeWhatsappPhone('')
      setSmeEmail('')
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
      setShowSmeForm(false)
      setEditingSmeId(null)
    } finally {
      setSavingSme(false)
    }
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
    setPendingSourceFile(file)
    const extracted = await extractFiles(openAiKey.trim(), [file])
    const nextText = extracted[0]?.text ?? ''
    setSourceContent((current) => (current.trim() ? `${current.trim()}\n\n${nextText.trim()}` : nextText.trim()))
    setSourceTitle((current) => current.trim() || file.name.replace(/\.[^.]+$/, ''))
    setSourceType('uploaded_document')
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
      const document = pendingSourceFile
        ? await uploadProjectDocument(projectId, {
            document_id: editingSourceId ?? undefined,
            title: sourceTitle,
            source_type: sourceType,
            content,
            file: pendingSourceFile,
          })
        : await addProjectDocument(projectId, {
            document_id: editingSourceId ?? undefined,
            title: sourceTitle,
            source_type: sourceType,
            content,
          })
      await loadWorkspace(projectId)
      setSourceTitle('')
      setSourceType('notes')
      setSourceContent('')
      setSourceReferenceLink('')
      setPendingSourceFile(null)
      setSelectedSourceId(document.id)
      setShowSourceForm(false)
      setEditingSourceId(null)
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
    setSelectedSmeId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setSelectedSourceId(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    await deleteProjectApi(projectId)
    await rehydrateFromBackend()
  }

  async function handleCreateSession() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId || !newSessionTitle.trim()) return
    setCreatingSession(true)
    try {
      const selectedSme = workspace?.smes.find((item) => item.id === newSessionSmeId)
      const session = await saveSession({
        project_id: projectId,
        title: newSessionTitle.trim(),
        session_timestamp: newSessionTimestamp,
        interaction_mode: newSessionMode,
        channel_type: 'web',
        status: 'in_progress',
        summary: newSessionSummary.trim(),
        participant_name: selectedSme?.name ?? '',
        participant_role: selectedSme?.role_mode ?? 'product',
        topic: newSessionTopic.trim(),
        supporting_context: selectedSme?.scope ?? '',
        session_id: editingSessionId,
        sme_profile_id: typeof newSessionSmeId === 'number' ? newSessionSmeId : null,
      })
      await loadWorkspace(projectId)
      setSelectedSessionId(session.id)
      setNewSessionTitle('')
      setNewSessionMode('async')
      setNewSessionSmeId('')
      setNewSessionSummary('')
      setNewSessionTopic('')
      setNewSessionTimestamp(new Date().toISOString().slice(0, 16))
      setShowSessionForm(false)
      setEditingSessionId(null)
      setActiveNav('sessions')
    } finally {
      setCreatingSession(false)
    }
  }

  async function handleStartInterview() {
    if (!selectedSessionId) return
    setInterviewingSession(true)
    try {
      const detail = await continueSessionInterview(selectedSessionId, { api_key: openAiKey.trim(), message: '' })
      setSelectedSessionDetail(detail)
    } finally {
      setInterviewingSession(false)
    }
  }

  async function handleSendInterviewMessage() {
    if (!selectedSessionId || !interviewMessage.trim()) return
    setInterviewingSession(true)
    try {
      const detail = await continueSessionInterview(selectedSessionId, {
        api_key: openAiKey.trim(),
        message: interviewMessage.trim(),
      })
      setSelectedSessionDetail(detail)
      setInterviewMessage('')
    } finally {
      setInterviewingSession(false)
    }
  }

  function handleCloseProject() {
    setWorkspace(null)
    setSelectedProjectId(null)
    setSelectedSmeId(null)
    setSelectedSessionId(null)
    setSelectedSessionDetail(null)
    setArtifactReviewFeedback({})
    setContextResults([])
    setIsCreatingProject(false)
    setProjectEditMode(false)
    setShowSmeForm(false)
    setShowSessionForm(false)
    setShowSourceForm(false)
    setEditingSmeId(null)
    setEditingSessionId(null)
    setEditingSourceId(null)
  }

  function handleOpenProject(projectId: number) {
    setActiveNav('overview')
    setIsCreatingProject(false)
    setProjectEditMode(false)
    setShowSmeForm(false)
    setShowSessionForm(false)
    setShowSourceForm(false)
    void loadWorkspace(projectId)
  }

  function handleBeginNewSme() {
    setShowSmeForm(true)
    setEditingSmeId(null)
    setSmeName('')
    setSmePhoneCountry('us')
    setSmeWhatsappPhone('')
    setSmeEmail('')
    setSmeTitle('')
    setSmeOrganization('')
    setSmeOrganizationChoice('')
    setSmeRoleMode('product')
    setSmeVertical('')
    setSmeVerticalChoice('')
    setSmeExpertise('')
    setSmeNotes('')
    setSmeScope('')
  }

  function handleBeginEditSme() {
    const selected = workspace?.smes.find((item) => item.id === selectedSmeId)
    if (!selected) return
    setShowSmeForm(true)
    setEditingSmeId(selected.id)
    setSmeName(selected.name ?? '')
    setSmeWhatsappPhone(selected.whatsapp_phone ?? '')
    setSmeEmail(selected.email ?? '')
    setSmeTitle(selected.title ?? '')
    setSmeOrganization(selected.organization ?? '')
    setSmeOrganizationChoice(customerOrganizationOptions.find((option) => option === selected.organization) ?? OTHER_ORGANIZATION_VALUE)
    setSmeRoleMode(selected.role_mode ?? 'product')
    setSmeVertical(selected.vertical ?? '')
    setSmeVerticalChoice(verticalOptions.find((option) => option === selected.vertical) ?? OTHER_VERTICAL_VALUE)
    setSmeExpertise(selected.expertise ?? '')
    setSmeNotes(selected.notes ?? '')
    setSmeScope(selected.scope ?? '')
  }

  async function handleDeleteSelectedSme() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId || !selectedSmeId) return
    if (!window.confirm('Remove this SME from the project? The SME profile will only be deleted if it is not used anywhere else.')) return
    await deleteProjectSme(projectId, selectedSmeId)
    await loadWorkspace(projectId)
    setShowSmeForm(false)
    setEditingSmeId(null)
  }

  function handleBeginNewSession() {
    setShowSessionForm(true)
    setEditingSessionId(null)
    setNewSessionTitle('')
    setNewSessionMode('async')
    setNewSessionSmeId('')
    setNewSessionSummary('')
    setNewSessionTopic('')
    setNewSessionTimestamp(new Date().toISOString().slice(0, 16))
  }

  function handleBeginEditSession() {
    const selected = workspace?.sessions.find((item) => item.id === selectedSessionId)
    if (!selected) return
    setShowSessionForm(true)
    setEditingSessionId(selected.id)
    setNewSessionTitle(selected.title ?? '')
    setNewSessionMode(selected.interaction_mode ?? 'async')
    setNewSessionSmeId(selected.sme_profile_id ?? '')
    setNewSessionSummary(selected.summary ?? '')
    setNewSessionTopic(selectedSessionDetail?.topic ?? '')
    setNewSessionTimestamp((selected.session_timestamp ?? '').slice(0, 16) || new Date().toISOString().slice(0, 16))
  }

  async function handleDeleteSelectedSession() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId || !selectedSessionId) return
    if (!window.confirm('Delete this session and its captured messages?')) return
    await deleteSession(selectedSessionId)
    await loadWorkspace(projectId)
    setShowSessionForm(false)
    setEditingSessionId(null)
  }

  function handleBeginNewSource() {
    setShowSourceForm(true)
    setEditingSourceId(null)
    setSourceTitle('')
    setSourceType('notes')
    setSourceContent('')
    setSourceReferenceLink('')
    setPendingSourceFile(null)
  }

  function handleBeginEditSource() {
    const selected = workspace?.documents.find((item) => item.id === selectedSourceId)
    if (!selected) return
    setShowSourceForm(true)
    setEditingSourceId(selected.id)
    setSourceTitle(selected.title ?? '')
    setSourceType(selected.source_type ?? 'notes')
    setSourceContent(selected.content ?? '')
    setSourceReferenceLink('')
    setPendingSourceFile(null)
  }

  async function handleDeleteSelectedSource() {
    const projectId = selectedProjectId ?? workspace?.project.id
    if (!projectId || !selectedSourceId) return
    if (!window.confirm('Delete this source material?')) return
    await deleteProjectDocument(selectedSourceId)
    await loadWorkspace(projectId)
    setShowSourceForm(false)
    setEditingSourceId(null)
    setPendingSourceFile(null)
  }

  const projectDirty = useMemo(() => {
    if (isCreatingProject) {
      return Boolean(projectName.trim())
    }
    if (!workspace) return false
    const normalizedOrganizations = [
      ...projectOrganizations.filter((item) => item !== 'Other'),
      ...projectOrganizationOther.split(',').map((item) => item.trim()).filter(Boolean),
    ].sort()
    const currentOrganizations = [...(workspace.project.organizations ?? [])].sort()
    const currentCollaborators = [...(workspace.project.collaborators ?? [])].join(', ')
    return (
      projectName !== workspace.project.name ||
      projectType !== workspace.project.project_type ||
      projectDescription !== workspace.project.description ||
      projectCreator !== (workspace.project.creator ?? '') ||
      projectCollaborators !== currentCollaborators ||
      projectPlanId !== (workspace.project.plan_id ?? '') ||
      projectConfluencePageUrl !== (workspace.project.confluence_page_url ?? '') ||
      (projectType !== 'change_request_discovery' && projectCrId !== (workspace.project.cr_id ?? '')) ||
      (projectType !== 'change_request_discovery' && targetIssueId !== workspace.project.target_issue_id) ||
      platformContext !== workspace.project.platform_context ||
      normalizedOrganizations.join('|') !== currentOrganizations.join('|') ||
      (projectVerticals[0] ?? '') !== ((workspace.project.verticals ?? [])[0] ?? '')
    )
  }, [
    isCreatingProject,
    workspace,
    projectName,
    projectType,
    projectDescription,
    projectCreator,
    projectCollaborators,
    projectPlanId,
    projectConfluencePageUrl,
    projectCrId,
    targetIssueId,
    platformContext,
    projectOrganizations,
    projectOrganizationOther,
    projectVerticals,
  ])

  const filteredProjects = useMemo(() => {
    const filtered = projects.filter((project) => {
      const matchesName = !projectSearch.trim() || project.name.toLowerCase().includes(projectSearch.trim().toLowerCase())
      const projectVertical = project.verticals[0] ?? ''
      const matchesVertical = !projectVerticalFilter || projectVertical === projectVerticalFilter
      return matchesName && matchesVertical
    })
    return {
      full: filtered.filter((project) => project.project_type === 'full_discovery'),
      change: filtered.filter((project) => project.project_type === 'change_request_discovery'),
    }
  }, [projectSearch, projectVerticalFilter, projects])

  useEffect(() => {
    type SpeechRecognitionConstructor = new () => SpeechRecognitionLike
    const recognitionWindow = window as Window & {
      webkitSpeechRecognition?: SpeechRecognitionConstructor
      SpeechRecognition?: SpeechRecognitionConstructor
    }
    const Recognition = recognitionWindow.SpeechRecognition ?? recognitionWindow.webkitSpeechRecognition
    if (!Recognition) return
    setRecordingSupported(true)
    const recognition = new Recognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.onresult = (event) => {
      let transcript = ''
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        transcript += event.results[index][0].transcript
      }
      setNewSessionSummary((current) => [current.trim(), transcript.trim()].filter(Boolean).join(' ').trim())
    }
    recognition.onend = () => setIsRecordingTranscript(false)
    recognitionRef.current = recognition
  }, [])

  function toggleTranscriptRecording() {
    if (!recognitionRef.current) return
    if (isRecordingTranscript) {
      recognitionRef.current.stop()
      setIsRecordingTranscript(false)
      return
    }
    recognitionRef.current.start()
    setIsRecordingTranscript(true)
  }

  async function handleRefreshArtifact(artifactId: number, targetUrl = '') {
    if (!workspace) return
    setRefreshingArtifactId(artifactId)
    try {
      await refreshArtifact(
        artifactId,
        'PM-triggered update from the current project knowledge model.',
        targetUrl,
        openAiKey.trim(),
      )
      await loadWorkspace(workspace.project.id)
    } finally {
      setRefreshingArtifactId(null)
    }
  }

  async function handleDeleteArtifact(artifactId: number) {
    if (!workspace) return
    if (!window.confirm('Delete this artifact?')) return
    await deleteArtifact(artifactId)
    await loadWorkspace(workspace.project.id)
  }

  async function handlePublishConfluenceArtifact(artifactId: number, pageUrl: string) {
    if (!workspace) return
    setPublishingConfluenceArtifactId(artifactId)
    try {
      const response = await publishArtifactToConfluence(artifactId, pageUrl, openAiKey.trim())
      await loadWorkspace(workspace.project.id)
      setFlashMessage({
        severity: 'success',
        text: `Published to Confluence page ${response.publish_result.page_id}.`,
      })
    } catch (error) {
      setFlashMessage({
        severity: 'error',
        text: error instanceof Error ? error.message : 'Confluence publish failed.',
      })
    } finally {
      setPublishingConfluenceArtifactId(null)
    }
  }

  async function handleSaveArtifactTargetUrl(artifactId: number, targetUrl: string) {
    if (!workspace) return
    setSavingArtifactTargetUrlId(artifactId)
    try {
      const updatedArtifact = await saveArtifactTargetUrl(artifactId, targetUrl)
      setWorkspace((current) => {
        if (!current) return current
        return {
          ...current,
          artifacts: current.artifacts.map((artifact) => (artifact.id === artifactId ? updatedArtifact : artifact)),
        }
      })
    } finally {
      setSavingArtifactTargetUrlId(null)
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

  async function handlePublishJpd() {
    if (!workspace) return
    setPublishingJpd(true)
    try {
      const response = await publishJpd(workspace.project.id)
      await loadWorkspace(workspace.project.id)
      setFlashMessage({
        severity: 'success',
        text: `Published to ${response.issue_key} with ${response.attachments.length} attachment(s).`,
      })
    } catch (error) {
      setFlashMessage({
        severity: 'error',
        text: error instanceof Error ? error.message : 'Jira publish failed.',
      })
    } finally {
      setPublishingJpd(false)
    }
  }

  async function handleValidateJpd() {
    if (!workspace) return
    setValidatingJpd(true)
    try {
      const response = await validateJpd(workspace.project.id)
      setFlashMessage({
        severity: 'success',
        text: `PLAN is valid: ${response.issue_key} · ${response.summary || 'No summary returned.'} · Status: ${response.status || 'Unknown'}`,
      })
    } catch (error) {
      setFlashMessage({
        severity: 'error',
        text: error instanceof Error ? error.message : 'Jira validation failed.',
      })
    } finally {
      setValidatingJpd(false)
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
    <ThemeProvider theme={theme}>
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
        serverOpenAiAvailable={serverOpenAiAvailable}
        localOpenAiKeyPresent={Boolean(openAiKey.trim())}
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

      <Box className="app-shell-accent" />
      <AppBar position="sticky" color="inherit" elevation={0} className="app-shell-header">
        <Toolbar className="app-shell-toolbar">
          <Stack direction="row" spacing={1.5} alignItems="center">
            <WdtsMark />
            <Box>
              <Typography variant="h5" component="div" sx={{ color: '#1f1f1f', fontWeight: 800, lineHeight: 1.05 }}>
                Expert Agent
              </Typography>
              <Typography variant="body2" sx={{ color: '#6a6a6a', fontWeight: 600, letterSpacing: '0.02em' }}>
                Discovery Workspace
              </Typography>
            </Box>
          </Stack>
          <Box sx={{ flex: 1 }} />
          <Stack direction="row" spacing={1} alignItems="center" useFlexGap flexWrap="wrap">
            {workspace ? (
              <Chip
                size="small"
                variant="outlined"
                label={workspace.project.project_type === 'change_request_discovery' ? 'Change request' : 'Full discovery'}
                sx={{ borderColor: '#d7d1cb', color: '#4a4a4a', bgcolor: '#fff' }}
              />
            ) : null}
            {workspace?.project.verticals?.[0] ? (
              <Chip
                size="small"
                label={workspace.project.verticals[0]}
                variant="outlined"
                sx={{
                  backgroundColor: verticalToneMap[workspace.project.verticals[0]]?.background ?? '#f4f4f4',
                  borderColor: verticalToneMap[workspace.project.verticals[0]]?.border ?? '#8d8d8d',
                  color: verticalToneMap[workspace.project.verticals[0]]?.text ?? '#525252',
                }}
              />
            ) : null}
            <Typography variant="body2" className="app-shell-status">
              Local dev
            </Typography>
          </Stack>
        </Toolbar>
      </AppBar>

      <Snackbar
        open={Boolean(flashMessage)}
        autoHideDuration={5000}
        onClose={() => setFlashMessage(null)}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert onClose={() => setFlashMessage(null)} severity={flashMessage?.severity ?? 'info'} variant="filled" sx={{ width: '100%' }}>
          {flashMessage?.text ?? ''}
        </Alert>
      </Snackbar>

      <Box className="workspace-shell">
        <main className="workspace-main workspace-main--full">
          {!workspace && !isCreatingProject ? (
            <Box className="project-directory">
              <Box className="panel-heading">
                <Box>
                  <Typography className="eyebrow">Project directory</Typography>
                  <Typography variant="h4">Projects</Typography>
                </Box>
                <Stack direction="row" spacing={1}>
                  <Button variant="contained" onClick={handleStartNewProject}>Create new project</Button>
                  <Button variant="outlined" onClick={() => void handleCreateSampleWorkspace()}>Load sample project</Button>
                </Stack>
              </Box>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
                <TextField
                  placeholder="Search project name"
                  value={projectSearch}
                  onChange={(event) => setProjectSearch(event.target.value)}
                  fullWidth
                  InputProps={{
                    startAdornment: (
                      <InputAdornment position="start">
                        <SearchIcon fontSize="small" />
                      </InputAdornment>
                    ),
                  }}
                />
                <FormControl sx={{ minWidth: 220 }}>
                  <InputLabel id="project-directory-vertical-filter-label">Filter by vertical</InputLabel>
                  <Select
                    labelId="project-directory-vertical-filter-label"
                    label="Filter by vertical"
                    value={projectVerticalFilter}
                    onChange={(event) => setProjectVerticalFilter(String(event.target.value))}
                  >
                    <MenuItem value="">All verticals</MenuItem>
                    {verticalOptions.map((option) => (
                      <MenuItem key={option} value={option}>{option}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Stack>
              <Stack spacing={3}>
                <Box>
                  <Typography className="eyebrow">Full Discovery Projects</Typography>
                  <Box className="project-directory__grid">
                    {filteredProjects.full.map((project) => (
                      <Card key={project.id} className="project-card" elevation={0} onClick={() => handleOpenProject(project.id)}>
                        <CardContent>
                          <Stack spacing={1}>
                            <Box className="session-card__header">
                              <strong>{project.name}</strong>
                              {project.verticals[0] ? (
                                <Chip
                                  label={project.verticals[0]}
                                  size="small"
                                  variant="outlined"
                                  sx={{
                                    backgroundColor: verticalToneMap[project.verticals[0]]?.background ?? '#f4f4f4',
                                    borderColor: verticalToneMap[project.verticals[0]]?.border ?? '#8d8d8d',
                                    color: verticalToneMap[project.verticals[0]]?.text ?? '#525252',
                                  }}
                                />
                              ) : null}
                            </Box>
                            <Typography className="panel-note">{project.description || 'No summary added yet.'}</Typography>
                            <Typography variant="body2">{project.organizations.join(', ') || 'No organizations'}</Typography>
                          </Stack>
                        </CardContent>
                      </Card>
                    ))}
                    {filteredProjects.full.length === 0 ? <Typography className="panel-note">No full discovery projects match the current filter.</Typography> : null}
                  </Box>
                </Box>
                <Box>
                  <Typography className="eyebrow">Change Request Projects</Typography>
                  <Box className="project-directory__grid">
                    {filteredProjects.change.map((project) => (
                      <Card key={project.id} className="project-card project-card--cr" elevation={0} onClick={() => handleOpenProject(project.id)}>
                        <CardContent>
                          <Stack spacing={1}>
                            <Box className="session-card__header">
                              <strong>{project.name}</strong>
                              {project.verticals[0] ? (
                                <Chip
                                  label={project.verticals[0]}
                                  size="small"
                                  variant="outlined"
                                  sx={{
                                    backgroundColor: verticalToneMap[project.verticals[0]]?.background ?? '#f4f4f4',
                                    borderColor: verticalToneMap[project.verticals[0]]?.border ?? '#8d8d8d',
                                    color: verticalToneMap[project.verticals[0]]?.text ?? '#525252',
                                  }}
                                />
                              ) : null}
                            </Box>
                            <Typography className="panel-note project-card__summary">{project.description || 'No summary added yet.'}</Typography>
                            <Typography variant="body2">{[project.organizations.join(', '), project.plan_id].filter(Boolean).join(' · ') || 'No linked references'}</Typography>
                          </Stack>
                        </CardContent>
                      </Card>
                    ))}
                    {filteredProjects.change.length === 0 ? <Typography className="panel-note">No change request projects match the current filter.</Typography> : null}
                  </Box>
                </Box>
              </Stack>
            </Box>
          ) : null}
          {workspace && !isCreatingProject ? (
            <Box className="project-workspace">
              <Box className="panel-heading">
                <Box>
                  <Typography variant="h4">{workspace.project.name}</Typography>
                  <Typography className="panel-note">{workspace.project.project_type === 'change_request_discovery' ? 'Change request discovery project' : 'Full discovery project'}</Typography>
                </Box>
                <Button variant="outlined" onClick={handleCloseProject}>Back to project list</Button>
              </Box>
              <Tabs
                value={activeNav}
                onChange={(_event, value) => setActiveNav(value)}
                variant="scrollable"
                allowScrollButtonsMobile
                className="workspace-tabs"
                sx={{
                  '& .MuiTab-root': { color: '#4a4a4a' },
                  '& .Mui-selected': { color: '#A32136 !important' },
                  '& .MuiTabs-indicator': { backgroundColor: '#A32136' },
                }}
              >
                <Tab label="Project Overview" value="overview" />
                <Tab label="SMEs" value="smes" />
                <Tab label="Sessions" value="sessions" />
                <Tab label="Source Materials" value="sources" />
                <Tab label="Outputs" value="outputs" />
                <Tab label="Knowledge Base" value="knowledge" />
              </Tabs>
            </Box>
          ) : null}
          {(isCreatingProject || (Boolean(workspace) && activeNav === 'overview' && projectEditMode)) ? (
            <ProjectSetupPanel
              workspaceProjectName={workspace?.project.name}
              hasWorkspace={Boolean(workspace)}
              isCreatingProject={isCreatingProject}
              projectName={projectName}
              projectType={projectType}
              projectDescription={projectDescription}
              projectCreator={projectCreator}
              projectCollaborators={projectCollaborators}
              projectPlanId={projectPlanId}
              projectConfluencePageUrl={projectConfluencePageUrl}
              platformContext={platformContext}
              projectOrganizations={projectOrganizations}
              projectOrganizationOther={projectOrganizationOther}
              projectVerticals={projectVerticals}
              projectDirty={projectDirty}
              savingProject={savingProject}
              onStartNewProject={handleStartNewProject}
              onCancelCreate={handleCloseProject}
              onExitEdit={() => setProjectEditMode(false)}
              onChangeProjectName={setProjectName}
              onChangeProjectType={setProjectType}
              onChangeProjectDescription={setProjectDescription}
              onChangeProjectCreator={setProjectCreator}
              onChangeProjectCollaborators={setProjectCollaborators}
              onChangeProjectPlanId={setProjectPlanId}
              onChangeProjectConfluencePageUrl={setProjectConfluencePageUrl}
              onChangePlatformContext={setPlatformContext}
              onChangeProjectOrganizations={handleChangeProjectOrganizations}
              onChangeProjectOrganizationOther={setProjectOrganizationOther}
              onChangeProjectVertical={((value: string) => setProjectVerticals(value ? [value] : []))}
              onSaveProject={() => void handleSaveProject()}
              onDeleteProject={() => void handleDeleteProject()}
            />
          ) : null}
          {workspace && (activeNav !== 'overview' || !projectEditMode) ? (
            <WorkspacePanel
              activeNav={activeNav}
              workspace={workspace}
              loadingWorkspace={loadingWorkspace}
              metrics={metrics}
              selectedSmeId={selectedSmeId}
              selectedSessionId={selectedSessionId}
              selectedSessionDetail={selectedSessionDetail}
              loadingSessionDetail={loadingSessionDetail}
              refreshingArtifactId={refreshingArtifactId}
              reviewingArtifactId={reviewingArtifactId}
              publishingConfluenceArtifactId={publishingConfluenceArtifactId}
              savingArtifactTargetUrlId={savingArtifactTargetUrlId}
              savingArtifactReviewId={savingArtifactReviewId}
              contextQuery={contextQuery}
              contextResults={contextResults}
              loadingContextQuery={loadingContextQuery}
              generatingDecomposition={generatingDecomposition}
              generatingTestingPackage={generatingTestingPackage}
              validatingJpd={validatingJpd}
              publishingJpd={publishingJpd}
              artifactReviewRubric={artifactReviewRubric}
              artifactReviewFeedback={artifactReviewFeedback}
              sourceTitle={sourceTitle}
              sourceType={sourceType}
              sourceContent={sourceContent}
              sourceReferenceLink={sourceReferenceLink}
              selectedSourceId={selectedSourceId}
              savingSourceMaterial={savingSourceMaterial}
              creatingSession={creatingSession}
              interviewingSession={interviewingSession}
              newSessionTitle={newSessionTitle}
              newSessionMode={newSessionMode}
              newSessionSmeId={newSessionSmeId}
              newSessionSummary={newSessionSummary}
              newSessionTopic={newSessionTopic}
              newSessionTimestamp={newSessionTimestamp}
              interviewMessage={interviewMessage}
              showSmeForm={showSmeForm}
              showSessionForm={showSessionForm}
              showSourceForm={showSourceForm}
              editingSmeId={editingSmeId}
              editingSessionId={editingSessionId}
              editingSourceId={editingSourceId}
              projectEditMode={projectEditMode}
              recordingSupported={recordingSupported}
              isRecordingTranscript={isRecordingTranscript}
              smeName={smeName}
              smePhoneCountry={smePhoneCountry}
              smeWhatsappPhone={smeWhatsappPhone}
              smeEmail={smeEmail}
              smeTitle={smeTitle}
              smeOrganization={smeOrganization}
              smeOrganizationChoice={smeOrganizationChoice}
              smeRoleMode={smeRoleMode}
              smeVertical={smeVertical}
              smeVerticalChoice={smeVerticalChoice}
              smeExpertise={smeExpertise}
              smeNotes={smeNotes}
              smeScope={smeScope}
              savingSme={savingSme}
              onSelectSme={setSelectedSmeId}
              onSelectSession={(sessionId) => void handleSelectSession(sessionId)}
              onCreateSession={() => void handleCreateSession()}
              onToggleProjectEdit={() => setProjectEditMode((current) => !current)}
              onBeginNewSme={handleBeginNewSme}
              onBeginEditSme={handleBeginEditSme}
              onDeleteSelectedSme={() => void handleDeleteSelectedSme()}
              onCancelSmeForm={() => {
                setShowSmeForm(false)
                setEditingSmeId(null)
              }}
              onBeginNewSession={handleBeginNewSession}
              onBeginEditSession={handleBeginEditSession}
              onDeleteSelectedSession={() => void handleDeleteSelectedSession()}
              onCancelSessionForm={() => {
                setShowSessionForm(false)
                setEditingSessionId(null)
              }}
              onBeginNewSource={handleBeginNewSource}
              onBeginEditSource={handleBeginEditSource}
              onDeleteSelectedSource={() => void handleDeleteSelectedSource()}
              onCancelSourceForm={() => {
                setShowSourceForm(false)
                setEditingSourceId(null)
                setPendingSourceFile(null)
              }}
              onChangeNewSessionTitle={setNewSessionTitle}
              onChangeNewSessionMode={setNewSessionMode}
              onChangeNewSessionSmeId={setNewSessionSmeId}
              onChangeNewSessionSummary={setNewSessionSummary}
              onChangeNewSessionTopic={setNewSessionTopic}
              onChangeNewSessionTimestamp={setNewSessionTimestamp}
              onToggleTranscriptRecording={toggleTranscriptRecording}
              onChangeInterviewMessage={setInterviewMessage}
              onStartInterview={() => void handleStartInterview()}
              onSendInterviewMessage={() => void handleSendInterviewMessage()}
              onChangeSmeName={setSmeName}
              onChangeSmePhoneCountry={handleChangeSmePhoneCountry}
              onChangeSmeWhatsappPhone={handleChangeSmeWhatsappPhone}
              onChangeSmeEmail={handleChangeSmeEmail}
              onChangeSmeTitle={setSmeTitle}
              onChangeSmeOrganization={handleChangeSmeOrganization}
              onChangeSmeOrganizationChoice={handleChangeSmeOrganizationChoice}
              onChangeSmeRoleMode={setSmeRoleMode}
              onChangeSmeVertical={handleChangeSmeVertical}
              onChangeSmeVerticalChoice={handleChangeSmeVerticalChoice}
              onChangeSmeExpertise={setSmeExpertise}
              onChangeSmeNotes={setSmeNotes}
              onChangeSmeScope={setSmeScope}
              onSaveProjectSme={() => void handleSaveProjectSme()}
              onRefreshArtifact={(artifactId, targetUrl) => void handleRefreshArtifact(artifactId, targetUrl)}
              onPublishConfluenceArtifact={(artifactId, pageUrl) => void handlePublishConfluenceArtifact(artifactId, pageUrl)}
              onSaveArtifactTargetUrl={(artifactId, targetUrl) => void handleSaveArtifactTargetUrl(artifactId, targetUrl)}
              onDeleteArtifact={(artifactId) => void handleDeleteArtifact(artifactId)}
              onReviewArtifact={(artifactId, reviewStatus) => void handleReviewArtifact(artifactId, reviewStatus)}
              onChangeContextQuery={setContextQuery}
              onRunContextQuery={() => void handleRunContextQuery()}
              onGenerateDecomposition={() => void handleGenerateDecomposition()}
              onGenerateTestingPackage={() => void handleGenerateTestingPackage()}
              onValidateJpd={() => void handleValidateJpd()}
              onPublishJpd={() => void handlePublishJpd()}
              onSaveArtifactReview={(artifactId, feedback) => void handleSaveArtifactReview(artifactId, feedback)}
              onChangeSourceTitle={setSourceTitle}
              onChangeSourceType={setSourceType}
              onChangeSourceContent={setSourceContent}
              onChangeSourceReferenceLink={setSourceReferenceLink}
              onSelectSource={setSelectedSourceId}
              onUploadSourceMaterial={(file) => void handleUploadSourceMaterial(file)}
              onSaveSourceMaterial={() => void handleSaveSourceMaterial()}
            />
          ) : null}
        </main>
        <Box component="footer" className="app-shell-footer">
          <Typography variant="body2">Local development environment</Typography>
          <Typography variant="body2">Expert Agent v0.1</Typography>
        </Box>
      </Box>
    </ThemeProvider>
  )
}
