import InsertDriveFileOutlinedIcon from '@mui/icons-material/InsertDriveFileOutlined'
import MicIcon from '@mui/icons-material/Mic'
import CloseIcon from '@mui/icons-material/Close'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogContent,
  DialogTitle,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useState } from 'react'

import {
  customerOrganizationOptions,
  phoneCountryOptions,
  sentenceCase,
  standardArtifactSeed,
  verticalToneMap,
  verticalOptions,
  type ArtifactReviewFeedback,
  type ContextQueryResult,
  type DiscoverySessionDetail,
  type KnowledgeEntry,
  type NavKey,
  type RubricPayload,
  type WorkspaceResponse,
} from '../types'

type WorkspacePanelProps = {
  activeNav: NavKey
  workspace: WorkspaceResponse | null
  loadingWorkspace: boolean
  metrics: Array<{ label: string; value: string }>
  selectedSmeId: number | null
  selectedSessionId: number | null
  selectedSessionDetail: DiscoverySessionDetail | null
  loadingSessionDetail: boolean
  refreshingArtifactId: number | null
  reviewingArtifactId: number | null
  publishingConfluenceArtifactId: number | null
  savingArtifactTargetUrlId: number | null
  savingArtifactReviewId: number | null
  contextQuery: string
  contextResults: ContextQueryResult[]
  loadingContextQuery: boolean
  generatingDecomposition: boolean
  generatingTestingPackage: boolean
  validatingJpd: boolean
  publishingJpd: boolean
  lastPublishedJpdUrl: string
  artifactReviewRubric: RubricPayload | null
  artifactReviewFeedback: Record<number, ArtifactReviewFeedback | null>
  sourceTitle: string
  sourceType: string
  sourceContent: string
  sourceReferenceLink: string
  jiraIssueImportText: string
  selectedSourceId: number | null
  savingSourceMaterial: boolean
  importingJiraIssues: boolean
  refreshingJiraDocumentId: number | null
  creatingSession: boolean
  interviewingSession: boolean
  updatingSessionStatus: boolean
  sendingWhatsAppInvite: boolean
  newSessionTitle: string
  newSessionMode: string
  newSessionSmeId: number | ''
  newSessionSummary: string
  newSessionTopic: string
  newSessionTimestamp: string
  interviewMessage: string
  facilitatedQuestion: string
  editingSessionMessageId: number | null
  editingSessionMessageContent: string
  savingSessionMessage: boolean
  previewArtifactId: number | null
  showSmeForm: boolean
  showSessionForm: boolean
  showSourceForm: boolean
  showJiraImportForm: boolean
  editingSmeId: number | null
  editingSessionId: number | null
  editingSourceId: number | null
  projectEditMode: boolean
  recordingSupported: boolean
  isRecordingTranscript: boolean
  smeName: string
  smePhoneCountry: string
  smeWhatsappPhone: string
  smeEmail: string
  smeTitle: string
  smeOrganization: string
  smeOrganizationChoice: string
  smeRoleMode: string
  smeVertical: string
  smeVerticalChoice: string
  smeExpertise: string
  smeNotes: string
  smeScope: string
  savingSme: boolean
  onSelectSme: (smeId: number) => void
  onSelectSession: (sessionId: number) => void
  onCreateSession: () => void
  onToggleProjectEdit: () => void
  onBeginNewSme: () => void
  onBeginEditSme: () => void
  onDeleteSelectedSme: () => void
  onCancelSmeForm: () => void
  onBeginNewSession: () => void
  onBeginEditSession: () => void
  onDeleteSelectedSession: () => void
  onCancelSessionForm: () => void
  onBeginNewSource: () => void
  onBeginEditSource: () => void
  onDeleteSelectedSource: () => void
  onCancelSourceForm: () => void
  onChangeNewSessionTitle: (value: string) => void
  onChangeNewSessionMode: (value: string) => void
  onChangeNewSessionSmeId: (value: number | '') => void
  onChangeNewSessionSummary: (value: string) => void
  onChangeNewSessionTopic: (value: string) => void
  onChangeNewSessionTimestamp: (value: string) => void
  onToggleTranscriptRecording: () => void
  onChangeInterviewMessage: (value: string) => void
  onChangeFacilitatedQuestion: (value: string) => void
  onBeginEditSessionMessage: (messageId: number, content: string) => void
  onChangeEditingSessionMessageContent: (value: string) => void
  onCancelEditSessionMessage: () => void
  onSaveSessionMessageEdit: () => void
  onStartInterview: () => void
  onSendInterviewMessage: () => void
  onSkipInterviewQuestion: () => void
  onInsertFacilitatedQuestion: () => void
  onPauseSession: () => void
  onResumeSession: () => void
  onSendWhatsAppInvite: () => void
  onReturnToProjectList: () => void
  onChangeSmeName: (value: string) => void
  onChangeSmePhoneCountry: (value: string) => void
  onChangeSmeWhatsappPhone: (value: string) => void
  onChangeSmeEmail: (value: string) => void
  onChangeSmeTitle: (value: string) => void
  onChangeSmeOrganization: (value: string) => void
  onChangeSmeOrganizationChoice: (value: string) => void
  onChangeSmeRoleMode: (value: string) => void
  onChangeSmeVertical: (value: string) => void
  onChangeSmeVerticalChoice: (value: string) => void
  onChangeSmeExpertise: (value: string) => void
  onChangeSmeNotes: (value: string) => void
  onChangeSmeScope: (value: string) => void
  onSaveProjectSme: () => void
  onRefreshArtifact: (artifactId: number, targetUrl?: string) => void
  onPublishConfluenceArtifact: (artifactId: number, pageUrl: string) => void
  onPreviewArtifact: (artifactId: number | null) => void
  onSaveArtifactTargetUrl: (artifactId: number, targetUrl: string) => void
  onDeleteArtifact: (artifactId: number) => void
  onReviewArtifact: (artifactId: number, reviewStatus: string) => void
  onChangeContextQuery: (value: string) => void
  onRunContextQuery: () => void
  onGenerateDecomposition: () => void
  onGenerateTestingPackage: () => void
  onValidateJpd: () => void
  onPublishJpd: () => void
  onSaveArtifactReview: (artifactId: number, feedback: Omit<ArtifactReviewFeedback, 'artifact_id'>) => void
  onChangeSourceTitle: (value: string) => void
  onChangeSourceType: (value: string) => void
  onChangeSourceContent: (value: string) => void
  onChangeSourceReferenceLink: (value: string) => void
  onChangeJiraIssueImportText: (value: string) => void
  onSelectSource: (sourceId: number) => void
  onUploadSourceMaterial: (file: File | null) => void
  onSaveSourceMaterial: () => void
  onToggleJiraImportForm: () => void
  onCancelJiraImport: () => void
  onImportJiraIssues: () => void
  onRefreshSelectedJiraSource: () => void
}

function groupKnowledge(entries: KnowledgeEntry[]) {
  const grouped = new Map<string, KnowledgeEntry[]>()
  for (const entry of entries) {
    const items = grouped.get(entry.entry_type) ?? []
    items.push(entry)
    grouped.set(entry.entry_type, items)
  }
  return Array.from(grouped.entries())
}

function generationChipColor(status?: string): 'default' | 'success' | 'info' {
  if (status === 'current') return 'success'
  if (status === 'refreshing') return 'info'
  return 'default'
}

function reviewChipColor(status?: string): 'default' | 'success' | 'error' | 'warning' {
  if (status === 'confirmed') return 'success'
  if (status === 'conflicting') return 'error'
  if (status === 'needs_review') return 'warning'
  return 'default'
}

function sourceTypeLabel(value: string) {
  if (value === 'sop') return 'SOP'
  if (value === 'uploaded_document') return 'Uploaded document'
  if (value === 'confluence_page') return 'Confluence page'
  if (value === 'jira_issue') return 'Jira issue'
  if (value === 'website') return 'Website'
  if (value === 'video_link') return 'Video link'
  return sentenceCase(value)
}

function inferPreviewKind(document?: WorkspaceResponse['documents'][number] | null) {
  const mime = (document?.mime_type ?? '').toLowerCase()
  const fileName = (document?.file_name ?? document?.title ?? '').toLowerCase()
  if (mime.startsWith('image/') || /\.(png|jpe?g|gif|webp|bmp|svg)$/.test(fileName)) return 'image'
  if (mime.startsWith('video/') || /\.(mp4|mov|m4v|webm|avi)$/i.test(fileName) || document?.source_type === 'video_link') return 'video'
  if (mime === 'application/pdf' || /\.pdf$/.test(fileName)) return 'pdf'
  if (mime.includes('text') || /\.(txt|md|csv|json)$/.test(fileName)) return 'text'
  return 'file'
}

function sourceTypeBadge(document: WorkspaceResponse['documents'][number]) {
  const candidates = [(document.file_name ?? '').trim(), (document.title ?? '').trim()]
  for (const candidate of candidates) {
    if (candidate.includes('.')) {
      const extension = candidate.split('.').pop()?.trim().toUpperCase()
      if (extension) return extension
    }
  }
  const mime = (document.mime_type ?? '').toLowerCase()
  if (mime.includes('powerpoint') || mime.includes('presentation')) return 'PPTX'
  if (mime.includes('spreadsheet') || mime.includes('excel')) return 'XLSX'
  if (mime.includes('pdf')) return 'PDF'
  if (mime.startsWith('video/')) return mime.split('/')[1]?.toUpperCase() ?? 'VIDEO'
  if (mime.startsWith('image/')) return mime.split('/')[1]?.toUpperCase() ?? 'IMG'
  if (document.source_type === 'uploaded_document') return 'DOC'
  return sourceTypeLabel(document.source_type)
}

function canInlinePreview(kind: string) {
  return kind === 'image' || kind === 'pdf' || kind === 'video'
}

function isInlineTextSource(value: string) {
  return value === 'notes' || value === 'transcript' || value === 'confluence_page' || value === 'jira_issue' || value === 'website'
}

function toEmbeddableVideoUrl(url: string) {
  const trimmed = url.trim()
  if (!trimmed) return ''
  const youtubeWatch = trimmed.match(/^https?:\/\/(?:www\.)?youtube\.com\/watch\?v=([^&]+)/i)
  if (youtubeWatch?.[1]) return `https://www.youtube.com/embed/${youtubeWatch[1]}`
  const youtubeShort = trimmed.match(/^https?:\/\/youtu\.be\/([^?&]+)/i)
  if (youtubeShort?.[1]) return `https://www.youtube.com/embed/${youtubeShort[1]}`
  const vimeo = trimmed.match(/^https?:\/\/(?:www\.)?vimeo\.com\/(\d+)/i)
  if (vimeo?.[1]) return `https://player.vimeo.com/video/${vimeo[1]}`
  return ''
}

function effectiveConfluenceFieldValue(
  projectType: string,
  artifactType: string,
  projectDestination: string,
  artifactTarget: string,
  draftValue: string | undefined,
) {
  if (draftValue !== undefined) return draftValue
  if (artifactTarget.trim()) return artifactTarget
  if (projectType === 'full_discovery' && artifactType === 'prd' && projectDestination.trim()) {
    return projectDestination
  }
  return projectDestination
}

function planTargetUrl(planValue: string, publishedUrl: string) {
  const published = publishedUrl.trim()
  if (published) return published
  const plan = planValue.trim()
  if (plan.startsWith('http://') || plan.startsWith('https://')) return plan
  return ''
}

function formatAuditTimestamp(value?: string | null) {
  if (!value) return 'Unknown time'
  const normalized = value.includes('T') ? value : `${value.replace(' ', 'T')}Z`
  const parsed = new Date(normalized)
  if (Number.isNaN(parsed.getTime())) return value
  return parsed.toLocaleString()
}

function auditLine(label: string, actor?: string, timestamp?: string | null) {
  return `${label}: ${actor || 'Unknown'} · ${formatAuditTimestamp(timestamp)}`
}

export function WorkspacePanel(props: WorkspacePanelProps) {
  const [expandedSourceOpen, setExpandedSourceOpen] = useState(false)
  const [artifactTargetUrls, setArtifactTargetUrls] = useState<Record<number, string>>({})

  if (props.loadingWorkspace) {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Stack direction="row" spacing={1.5} alignItems="center">
            <CircularProgress size={18} />
            <Typography>Loading workspace</Typography>
          </Stack>
        </CardContent>
      </Card>
    )
  }

  if (!props.workspace) {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Alert severity="warning">The workspace could not be loaded.</Alert>
        </CardContent>
      </Card>
    )
  }

  const workspace = props.workspace
  const selectedSme = workspace.smes.find((profile) => profile.id === props.selectedSmeId) ?? workspace.smes[0] ?? null
  const selectedSource = workspace.documents.find((document) => document.id === props.selectedSourceId) ?? workspace.documents[0] ?? null
  const selectedSourceFileUrl = selectedSource?.file_name ? `/api/documents/${selectedSource.id}/file` : ''
  const selectedSourcePreviewKind = inferPreviewKind(selectedSource)
  const selectedSourceTypeBadge = selectedSource ? sourceTypeBadge(selectedSource) : ''
  const visibleArtifactTypes = new Set(standardArtifactSeed(workspace.project.project_type).map((artifact) => artifact.artifact_type))
  const visibleArtifacts = workspace.artifacts.filter((artifact) => visibleArtifactTypes.has(artifact.artifact_type))
  const effectivePlanUrl = planTargetUrl(workspace.project.plan_id ?? '', props.lastPublishedJpdUrl)
  const knowledgeGroups = groupKnowledge(workspace.knowledge)
  const previewArtifact = workspace.artifacts.find((artifact) => artifact.id === props.previewArtifactId) ?? null
  const groupedDocuments = workspace.documents.reduce<Record<string, typeof workspace.documents>>((accumulator, document) => {
    const key = document.source_type
    accumulator[key] = accumulator[key] ?? []
    accumulator[key].push(document)
    return accumulator
  }, {})

  if (props.activeNav === 'overview') {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Box className="panel-heading panel-heading--summary">
            <Box />
            <Button variant="outlined" onClick={props.onToggleProjectEdit}>
              Edit
            </Button>
          </Box>
          <Stack className="summary-list" spacing={1.25}>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Summary</span>
              <Typography>{workspace.project.description || 'No summary added yet.'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Project type</span>
              <Typography>{sentenceCase(workspace.project.project_type)}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Vertical</span>
              <Stack direction="row" spacing={1} alignItems="center">
                {workspace.project.verticals[0] ? (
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
                ) : (
                  <Typography>No vertical selected</Typography>
                )}
              </Stack>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Organizations</span>
              <Typography>{workspace.project.organizations.join(', ') || 'No organizations selected'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Creator</span>
              <Typography>{workspace.project.creator || 'Not specified'}</Typography>
            </Box>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Audit</span>
              <Typography>{auditLine('Created', workspace.project.created_by, workspace.project.created_at)}</Typography>
              <Typography>{auditLine('Updated', workspace.project.updated_by, workspace.project.updated_at)}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Collaborators</span>
              <Typography>{workspace.project.collaborators.join(', ') || 'No collaborators listed'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">PLAN</span>
              <Typography>{workspace.project.plan_id || 'No linked plan yet'}</Typography>
            </Box>
            {workspace.project.project_type === 'full_discovery' ? (
              <Box className="summary-row">
                <span className="summary-label">Confluence destination</span>
                <Typography>{workspace.project.confluence_page_url || 'No Confluence destination captured yet.'}</Typography>
              </Box>
            ) : null}
            <Box className="summary-row">
              <span className="summary-label">Project activity</span>
              <Typography>{props.metrics.map((metric) => `${metric.label}: ${metric.value}`).join(' · ')}</Typography>
            </Box>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Business context</span>
              <Typography>{workspace.project.platform_context || 'No business context captured yet.'}</Typography>
            </Box>
          </Stack>
        </CardContent>
      </Card>
    )
  }

  if (props.activeNav === 'smes') {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Box className="list-detail-layout">
            <Box className="list-column">
              <Box className="section-actions">
                <Button variant="contained" onClick={props.onBeginNewSme}>New</Button>
                <Button variant="outlined" disabled={!selectedSme} onClick={props.onBeginEditSme}>Edit</Button>
                <Button color="error" variant="outlined" disabled={!selectedSme} onClick={props.onDeleteSelectedSme}>Delete</Button>
              </Box>
              {workspace.smes.length === 0 ? (
                <Alert severity="info">No SMEs added to project.</Alert>
              ) : (
                <Box className="session-grid">
                  {workspace.smes.map((profile) => (
                    <button
                      key={profile.id}
                      type="button"
                      className={`session-card session-card--selectable session-card--compact ${selectedSme?.id === profile.id ? 'is-selected' : ''}`}
                      onClick={() => props.onSelectSme(profile.id)}
                    >
                      <strong>{profile.name}</strong>
                      <span>{[profile.organization, profile.title].filter(Boolean).join(' · ') || 'No title or organization yet'}</span>
                      <p className="panel-note">{profile.expertise || 'No expertise summary yet.'}</p>
                    </button>
                  ))}
                </Box>
              )}
            </Box>
            <Box className="session-detail">
              {props.showSmeForm ? (
                <Box className="setup-form setup-form--compact">
                  <Box className="section-actions">
                    <Typography variant="h5">{props.editingSmeId ? 'Edit SME' : 'Add SME'}</Typography>
                    <Button variant="text" onClick={props.onCancelSmeForm}>Cancel</Button>
                  </Box>
                  <TextField label="Name" required value={props.smeName} onChange={(event) => props.onChangeSmeName(event.target.value)} fullWidth />
                  <FormControl fullWidth required>
                    <InputLabel id="sme-org-choice-label">Organization</InputLabel>
                    <Select labelId="sme-org-choice-label" label="Organization" value={props.smeOrganizationChoice} onChange={(event) => props.onChangeSmeOrganizationChoice(String(event.target.value))}>
                      {customerOrganizationOptions.map((option) => (
                        <MenuItem key={option} value={option}>{option}</MenuItem>
                      ))}
                      <MenuItem value="__other__">Other</MenuItem>
                    </Select>
                  </FormControl>
                  {props.smeOrganizationChoice === '__other__' ? (
                    <TextField label="New organization name" value={props.smeOrganization} onChange={(event) => props.onChangeSmeOrganization(event.target.value)} fullWidth />
                  ) : null}
                  <TextField label="Title" value={props.smeTitle} onChange={(event) => props.onChangeSmeTitle(event.target.value)} fullWidth />
                  <TextField label="Email" required type="email" value={props.smeEmail} onChange={(event) => props.onChangeSmeEmail(event.target.value)} fullWidth />
                  <FormControl fullWidth>
                    <InputLabel id="sme-country-label">Country</InputLabel>
                    <Select labelId="sme-country-label" label="Country" value={props.smePhoneCountry} onChange={(event) => props.onChangeSmePhoneCountry(String(event.target.value))}>
                      {phoneCountryOptions.map((option) => (
                        <MenuItem key={option.value} value={option.value}>{option.label}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                  <TextField label="WhatsApp phone" value={props.smeWhatsappPhone} onChange={(event) => props.onChangeSmeWhatsappPhone(event.target.value)} fullWidth />
                  <FormControl fullWidth required>
                    <InputLabel id="sme-vertical-label">Vertical</InputLabel>
                    <Select labelId="sme-vertical-label" label="Vertical" value={props.smeVerticalChoice} onChange={(event) => props.onChangeSmeVerticalChoice(String(event.target.value))}>
                      {verticalOptions.map((option) => (
                        <MenuItem key={option} value={option}>{option}</MenuItem>
                      ))}
                      <MenuItem value="__other__">Other</MenuItem>
                    </Select>
                  </FormControl>
                  {props.smeVerticalChoice === '__other__' ? (
                    <TextField label="Other vertical" value={props.smeVertical} onChange={(event) => props.onChangeSmeVertical(event.target.value)} fullWidth />
                  ) : null}
                  <TextField label="Expertise" required value={props.smeExpertise} onChange={(event) => props.onChangeSmeExpertise(event.target.value)} multiline minRows={2} fullWidth />
                  <TextField label="Project scope" value={props.smeScope} onChange={(event) => props.onChangeSmeScope(event.target.value)} multiline minRows={2} fullWidth />
                  <TextField label="Notes" value={props.smeNotes} onChange={(event) => props.onChangeSmeNotes(event.target.value)} multiline minRows={2} fullWidth />
                  <Button variant="contained" disabled={props.savingSme} onClick={props.onSaveProjectSme}>
                    {props.savingSme ? 'Saving…' : props.editingSmeId ? 'Save SME' : 'Add SME'}
                  </Button>
                </Box>
              ) : selectedSme ? (
                <Stack spacing={1.2}>
                  <Typography variant="h4">{selectedSme.name}</Typography>
                  <Typography className="panel-note">{[selectedSme.organization, selectedSme.title, selectedSme.email].filter(Boolean).join(' · ')}</Typography>
                  <Box className="summary-grid">
                    <Box className="metric-block">
                      <span className="metric-label">Role</span>
                      <Typography>{sentenceCase(selectedSme.role_mode)}</Typography>
                    </Box>
                    <Box className="metric-block">
                      <span className="metric-label">Vertical</span>
                      <Typography>{selectedSme.vertical || 'Not set'}</Typography>
                    </Box>
                    <Box className="metric-block">
                      <span className="metric-label">WhatsApp</span>
                      <Typography>{selectedSme.whatsapp_phone || 'Not provided'}</Typography>
                    </Box>
                  </Box>
                  <Box className="text-block">
                    <Typography className="metric-label">Expertise</Typography>
                    <Typography>{selectedSme.expertise || 'No expertise added.'}</Typography>
                  </Box>
                  <Box className="text-block">
                    <Typography className="metric-label">Project scope</Typography>
                    <Typography>{selectedSme.scope || 'No project scope added.'}</Typography>
                  </Box>
                  <Box className="text-block">
                    <Typography className="metric-label">Notes</Typography>
                    <Typography>{selectedSme.notes || 'No notes added.'}</Typography>
                  </Box>
                  <Box className="text-block">
                    <Typography className="metric-label">Audit</Typography>
                    <Typography>{auditLine('Added to project', selectedSme.created_by, selectedSme.created_at)}</Typography>
                    <Typography>{auditLine('Last updated', selectedSme.updated_by, selectedSme.updated_at)}</Typography>
                  </Box>
                </Stack>
              ) : (
                <Typography className="panel-note">Select an SME to review details.</Typography>
              )}
            </Box>
          </Box>
        </CardContent>
      </Card>
    )
  }

  if (props.activeNav === 'sessions') {
    const groupedSessions = {
      async: workspace.sessions.filter((session) => session.interaction_mode === 'async'),
      facilitated: workspace.sessions.filter((session) => session.interaction_mode === 'facilitated'),
      transcript: workspace.sessions.filter((session) => session.interaction_mode !== 'async' && session.interaction_mode !== 'facilitated'),
    }

    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Box className="list-detail-layout">
            <Box className="list-column">
              <Box className="section-actions">
                <Button variant="contained" onClick={props.onBeginNewSession}>New</Button>
                <Button variant="outlined" disabled={!props.selectedSessionId} onClick={props.onBeginEditSession}>Edit</Button>
                <Button color="error" variant="outlined" disabled={!props.selectedSessionId} onClick={props.onDeleteSelectedSession}>Delete</Button>
              </Box>
              {workspace.sessions.length === 0 ? <Alert severity="info">No sessions have been created yet.</Alert> : null}
              {([
                ['Async', groupedSessions.async],
                ['Facilitated', groupedSessions.facilitated],
                ['Transcript / Other', groupedSessions.transcript],
              ] as const).map(([label, items]) => (
                items.length ? (
                  <Box key={label} className="session-group">
                    <Typography className="eyebrow">{label}</Typography>
                    {items.map((session) => (
                      <button
                        key={session.id}
                        type="button"
                        className={`session-card session-card--selectable session-card--compact ${props.selectedSessionId === session.id ? 'is-selected' : ''}`}
                        onClick={() => props.onSelectSession(session.id)}
                      >
                        <strong>{session.title}</strong>
                        <span>{session.session_timestamp ? session.session_timestamp.replace('T', ' ') : sentenceCase(session.status)}</span>
                        <p className="panel-note">{session.sme_name || 'No SME assigned'}</p>
                      </button>
                    ))}
                  </Box>
                ) : null
              ))}
            </Box>
            <Box className="session-detail">
              {props.showSessionForm ? (
                <Box className="setup-form setup-form--compact">
                  <Box className="section-actions">
                    <Typography variant="h5">{props.editingSessionId ? 'Edit session' : 'Add session'}</Typography>
                    <Button variant="text" onClick={props.onCancelSessionForm}>Cancel</Button>
                  </Box>
                  <TextField label="Session title" value={props.newSessionTitle} onChange={(event) => props.onChangeNewSessionTitle(event.target.value)} fullWidth />
                  <Stack direction={{ xs: 'column', md: 'row' }} spacing={1}>
                    <FormControl fullWidth>
                      <InputLabel id="session-mode-label">Mode</InputLabel>
                      <Select labelId="session-mode-label" label="Mode" value={props.newSessionMode} onChange={(event) => props.onChangeNewSessionMode(String(event.target.value))}>
                        <MenuItem value="async">Async</MenuItem>
                        <MenuItem value="facilitated">Facilitated</MenuItem>
                        <MenuItem value="transcript_ingestion">Transcript ingestion</MenuItem>
                      </Select>
                    </FormControl>
                    <FormControl fullWidth>
                      <InputLabel id="session-sme-label">SME</InputLabel>
                      <Select
                        labelId="session-sme-label"
                        label="SME"
                        value={props.newSessionSmeId === '' ? '' : String(props.newSessionSmeId)}
                        onChange={(event) => props.onChangeNewSessionSmeId(event.target.value ? Number(event.target.value) : '')}
                      >
                        <MenuItem value="">No SME selected</MenuItem>
                        {workspace.smes.map((profile) => (
                          <MenuItem key={profile.id} value={String(profile.id)}>{profile.name}</MenuItem>
                        ))}
                      </Select>
                    </FormControl>
                  </Stack>
                  <TextField
                    label="Session date and time"
                    type="datetime-local"
                    value={props.newSessionTimestamp}
                    onChange={(event) => props.onChangeNewSessionTimestamp(event.target.value)}
                    InputLabelProps={{ shrink: true }}
                    fullWidth
                  />
                  <TextField label="Topic" value={props.newSessionTopic} onChange={(event) => props.onChangeNewSessionTopic(event.target.value)} fullWidth />
                  <Stack direction="row" spacing={1} alignItems="flex-start">
                    <TextField label="Summary" value={props.newSessionSummary} onChange={(event) => props.onChangeNewSessionSummary(event.target.value)} multiline minRows={3} fullWidth />
                    {props.recordingSupported ? (
                      <IconButton color={props.isRecordingTranscript ? 'error' : 'default'} onClick={props.onToggleTranscriptRecording} sx={{ mt: 1 }}>
                        <MicIcon />
                      </IconButton>
                    ) : null}
                  </Stack>
                  <Button variant="contained" disabled={props.creatingSession || !props.newSessionTitle.trim()} onClick={props.onCreateSession}>
                    {props.creatingSession ? 'Saving…' : props.editingSessionId ? 'Save session' : 'Add session'}
                  </Button>
                </Box>
              ) : props.loadingSessionDetail ? (
                <Stack direction="row" spacing={1.5} alignItems="center">
                  <CircularProgress size={18} />
                  <Typography>Loading session detail</Typography>
                </Stack>
              ) : props.selectedSessionDetail ? (
                <>
                  {(() => {
                    const selectedProfile = workspace.smes.find((profile) => profile.id === props.selectedSessionDetail?.sme_profile_id)
                    const hasWhatsAppPhone = Boolean(selectedProfile?.whatsapp_phone && !selectedProfile.whatsapp_phone.startsWith('contact:'))
                    const isAsync = props.selectedSessionDetail.interaction_mode === 'async'
                    const isWhatsAppBound = props.selectedSessionDetail.channel_type === 'whatsapp' && Boolean(props.selectedSessionDetail.channel_key)
                    return (
                      <>
                  <Typography variant="h4">{props.selectedSessionDetail.title}</Typography>
                  <Typography className="panel-note" sx={{ mb: 2 }}>
                    {sentenceCase(props.selectedSessionDetail.interaction_mode)} · {sentenceCase(props.selectedSessionDetail.status)}
                    {props.selectedSessionDetail.topic ? ` · ${props.selectedSessionDetail.topic}` : ''}
                  </Typography>
                  <Typography className="panel-note" sx={{ mb: 1.5 }}>
                    {auditLine('Created', props.selectedSessionDetail.created_by, props.selectedSessionDetail.created_at)}
                  </Typography>
                  <Typography className="panel-note" sx={{ mb: 2 }}>
                    {auditLine('Updated', props.selectedSessionDetail.updated_by, props.selectedSessionDetail.updated_at)}
                  </Typography>
                  <Stack direction="row" spacing={1} sx={{ mb: 1.5, flexWrap: 'wrap' }}>
                    <Chip
                      size="small"
                      variant={isWhatsAppBound ? 'filled' : 'outlined'}
                      color={isWhatsAppBound ? 'success' : 'default'}
                      label={
                        isWhatsAppBound
                          ? `WhatsApp linked${props.selectedSessionDetail.channel_key ? ` · ${props.selectedSessionDetail.channel_key.replace(/^whatsapp:/, '')}` : ''}`
                          : 'Web session'
                      }
                    />
                    {selectedProfile?.name ? <Chip size="small" variant="outlined" label={`SME · ${selectedProfile.name}`} /> : null}
                  </Stack>
                  <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: 'wrap' }}>
                    {props.selectedSessionDetail.status === 'paused' ? (
                      <Button variant="outlined" onClick={props.onResumeSession} disabled={props.updatingSessionStatus}>
                        {props.updatingSessionStatus ? 'Resuming…' : 'Resume'}
                      </Button>
                    ) : (
                      <Button variant="outlined" onClick={props.onPauseSession} disabled={props.updatingSessionStatus}>
                        {props.updatingSessionStatus ? 'Pausing…' : 'Pause'}
                      </Button>
                    )}
                    {isAsync ? (
                      <Button
                        variant="outlined"
                        disabled={props.sendingWhatsAppInvite || !hasWhatsAppPhone}
                        onClick={props.onSendWhatsAppInvite}
                      >
                        {props.sendingWhatsAppInvite ? 'Sending invite…' : isWhatsAppBound ? 'Resend WhatsApp invite' : 'Send WhatsApp invite'}
                      </Button>
                    ) : null}
                    <Button variant="text" onClick={props.onReturnToProjectList}>
                      Back to project list
                    </Button>
                  </Stack>
                  {isAsync && !hasWhatsAppPhone ? (
                    <Alert severity="info" sx={{ mb: 2 }}>
                      Add a WhatsApp phone number to the selected SME before sending an async WhatsApp invite.
                    </Alert>
                  ) : null}
                  <Box className="session-messages">
                    {props.selectedSessionDetail.messages.length === 0 ? (
                      <Stack spacing={1.5}>
                        <Typography className="panel-note">No session messages captured yet.</Typography>
                        <Button
                          variant="contained"
                          onClick={props.onStartInterview}
                          disabled={props.interviewingSession}
                        >
                          {props.interviewingSession ? 'Starting…' : 'Start Interview'}
                        </Button>
                      </Stack>
                    ) : (
                      props.selectedSessionDetail.messages.map((message) => (
                        <Box key={message.id} className={`session-message session-message--${message.role}`}>
                          <Box className="section-actions" sx={{ mb: 0.5 }}>
                            <Typography variant="subtitle2">{message.role === 'assistant' ? 'Agent' : 'SME'}</Typography>
                            {message.role === 'user' ? (
                              <Button size="small" variant="text" onClick={() => props.onBeginEditSessionMessage(message.id, message.content)}>
                                Edit
                              </Button>
                            ) : null}
                          </Box>
                          {props.editingSessionMessageId === message.id ? (
                            <Stack spacing={1}>
                              <TextField
                                value={props.editingSessionMessageContent}
                                onChange={(event) => props.onChangeEditingSessionMessageContent(event.target.value)}
                                multiline
                                minRows={3}
                                fullWidth
                              />
                              <Stack direction="row" spacing={1}>
                                <Button
                                  variant="contained"
                                  size="small"
                                  onClick={props.onSaveSessionMessageEdit}
                                  disabled={props.savingSessionMessage || !props.editingSessionMessageContent.trim()}
                                >
                                  {props.savingSessionMessage ? 'Saving…' : 'Save answer'}
                                </Button>
                                <Button size="small" variant="text" onClick={props.onCancelEditSessionMessage}>
                                  Cancel
                                </Button>
                              </Stack>
                            </Stack>
                          ) : (
                            <Typography>{message.content}</Typography>
                          )}
                        </Box>
                      ))
                    )}
                  </Box>
                  {props.selectedSessionDetail.interaction_mode === 'facilitated' ? (
                    <Stack spacing={1} sx={{ mt: 2 }}>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1}>
                        <TextField
                          label="Respond as the SME"
                          value={props.interviewMessage}
                          onChange={(event) => props.onChangeInterviewMessage(event.target.value)}
                          multiline
                          minRows={2}
                          fullWidth
                        />
                        <Button
                          variant="contained"
                          onClick={props.onSendInterviewMessage}
                          disabled={props.interviewingSession || !props.interviewMessage.trim()}
                        >
                          {props.interviewingSession ? 'Sending…' : 'Send'}
                        </Button>
                      </Stack>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1}>
                        <TextField
                          label="Insert question"
                          value={props.facilitatedQuestion}
                          onChange={(event) => props.onChangeFacilitatedQuestion(event.target.value)}
                          multiline
                          minRows={2}
                          fullWidth
                        />
                        <Button
                          variant="outlined"
                          onClick={props.onInsertFacilitatedQuestion}
                          disabled={props.savingSessionMessage || !props.facilitatedQuestion.trim()}
                        >
                          {props.savingSessionMessage ? 'Saving…' : 'Insert question'}
                        </Button>
                      </Stack>
                    </Stack>
                  ) : (
                  <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ mt: 2 }}>
                    <TextField
                      label="Respond as the SME"
                      value={props.interviewMessage}
                      onChange={(event) => props.onChangeInterviewMessage(event.target.value)}
                      multiline
                      minRows={2}
                      fullWidth
                    />
                    <Button
                      variant="contained"
                      onClick={props.onSendInterviewMessage}
                      disabled={props.interviewingSession || !props.interviewMessage.trim()}
                    >
                      {props.interviewingSession ? 'Sending…' : 'Send'}
                    </Button>
                  </Stack>
                  )}
                  {props.selectedSessionDetail.interaction_mode === 'facilitated' ? (
                    <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
                      <Button
                        variant="text"
                        onClick={props.onSkipInterviewQuestion}
                        disabled={props.interviewingSession}
                      >
                        Skip question
                      </Button>
                    </Stack>
                  ) : null}
                  {props.selectedSessionDetail.status === 'paused' ? (
                    <Alert severity="info" sx={{ mt: 2 }}>
                      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems={{ xs: 'flex-start', sm: 'center' }}>
                        <Typography component="span">This session is paused. Resume it to continue the interview, or return to the project list.</Typography>
                        <Button size="small" variant="outlined" onClick={props.onReturnToProjectList}>
                          Return to project list
                        </Button>
                      </Stack>
                    </Alert>
                  ) : null}
                      </>
                    )
                  })()}
                </>
              ) : (
                <Typography className="panel-note">Select a session to review details.</Typography>
              )}
            </Box>
          </Box>
        </CardContent>
      </Card>
    )
  }

  if (props.activeNav === 'sources') {
    return (
      <>
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="list-detail-layout">
              <Box className="list-column">
                <Box className="section-actions">
                  <Button variant="contained" onClick={props.onBeginNewSource}>New</Button>
                  {workspace.project.project_type === 'full_discovery' ? (
                    <Button variant="outlined" onClick={props.onToggleJiraImportForm}>Import Jira issues</Button>
                  ) : null}
                  <Button variant="outlined" disabled={!selectedSource} onClick={props.onBeginEditSource}>Edit</Button>
                  <Button
                    variant="outlined"
                    disabled={!selectedSource || selectedSource.source_type !== 'jira_issue' || props.refreshingJiraDocumentId === selectedSource.id}
                    onClick={props.onRefreshSelectedJiraSource}
                  >
                    {props.refreshingJiraDocumentId === selectedSource?.id ? 'Refreshing…' : 'Refresh Jira'}
                  </Button>
                  <Button color="error" variant="outlined" disabled={!selectedSource} onClick={props.onDeleteSelectedSource}>Delete</Button>
                </Box>
                {props.showJiraImportForm ? (
                  <Box className="setup-form setup-form--compact" sx={{ mb: 2 }}>
                    <Typography variant="h6">Import Jira issues</Typography>
                    <Typography className="panel-note">
                      Paste one or more Jira issue keys or URLs. Each issue will be saved as a source material record and can be refreshed manually later.
                    </Typography>
                    <TextField
                      label="Jira issues"
                      value={props.jiraIssueImportText}
                      onChange={(event) => props.onChangeJiraIssueImportText(event.target.value)}
                      placeholder="PLAN-1780&#10;PLAN-1781&#10;https://wdtablesystems.atlassian.net/browse/PLAN-1782"
                      multiline
                      minRows={4}
                      fullWidth
                    />
                    <Stack direction="row" spacing={1}>
                      <Button variant="contained" disabled={props.importingJiraIssues || !props.jiraIssueImportText.trim()} onClick={props.onImportJiraIssues}>
                        {props.importingJiraIssues ? 'Importing…' : 'Import'}
                      </Button>
                      <Button variant="text" onClick={props.onCancelJiraImport}>Cancel</Button>
                    </Stack>
                  </Box>
                ) : null}
                {workspace.documents.length === 0 ? <Alert severity="info">No source materials have been added yet.</Alert> : null}
                {Object.entries(groupedDocuments).map(([sourceType, documents]) => (
                  <Box key={sourceType} className="session-group">
                    <Typography className="eyebrow">{sourceTypeLabel(sourceType)}</Typography>
                    {documents.map((document) => (
                      <button
                        key={document.id}
                        type="button"
                        className={`session-card session-card--selectable session-card--compact ${selectedSource?.id === document.id ? 'is-selected' : ''}`}
                        onClick={() => props.onSelectSource(document.id)}
                      >
                        <Box className="session-card__header">
                          <strong>{document.title}</strong>
                          <Chip label={sourceTypeBadge(document)} size="small" variant="outlined" />
                        </Box>
                        <span>{document.updated_at ? document.updated_at.replace('T', ' ').slice(0, 16) : sourceTypeLabel(document.source_type)}</span>
                      </button>
                    ))}
                  </Box>
                ))}
              </Box>
              <Box className="session-detail">
                {props.showSourceForm ? (
                  <Box className="setup-form setup-form--compact">
                    <Box className="section-actions source-form-actions source-form-actions--sticky">
                      <Typography variant="h5">{props.editingSourceId ? 'Edit source material' : 'Add source material'}</Typography>
                      <Stack direction="row" spacing={1}>
                        <Button component="label" variant="outlined" startIcon={<UploadFileOutlinedIcon />}>
                          Upload file
                          <input
                            hidden
                            type="file"
                            accept=".png,.jpg,.jpeg,.gif,.webp,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.md,.csv,.json,.mp4,.mov,.m4v,.webm"
                            onChange={(event) => props.onUploadSourceMaterial(event.target.files?.[0] ?? null)}
                          />
                        </Button>
                        <Button
                          variant="contained"
                          disabled={
                            props.savingSourceMaterial ||
                            !props.sourceTitle.trim() ||
                            (
                              !props.sourceContent.trim() &&
                              !(
                                (props.sourceType === 'website' || props.sourceType === 'confluence_page' || props.sourceType === 'video_link') &&
                                props.sourceReferenceLink.trim()
                              )
                            )
                          }
                          onClick={props.onSaveSourceMaterial}
                        >
                          {props.savingSourceMaterial ? 'Saving…' : 'Save'}
                        </Button>
                        <Button variant="text" onClick={props.onCancelSourceForm}>Cancel</Button>
                      </Stack>
                    </Box>
                    <TextField label="Title" value={props.sourceTitle} onChange={(event) => props.onChangeSourceTitle(event.target.value)} fullWidth />
                    <FormControl fullWidth>
                      <InputLabel id="source-type-label">Source type</InputLabel>
                      <Select labelId="source-type-label" label="Source type" value={props.sourceType} onChange={(event) => props.onChangeSourceType(String(event.target.value))}>
                        <MenuItem value="notes">Notes</MenuItem>
                        <MenuItem value="transcript">Transcript</MenuItem>
                        <MenuItem value="uploaded_document">Uploaded document</MenuItem>
                        <MenuItem value="confluence_page">Confluence page</MenuItem>
                        <MenuItem value="jira_issue">Jira issue</MenuItem>
                        <MenuItem value="website">Website</MenuItem>
                        <MenuItem value="video_link">Video link</MenuItem>
                      </Select>
                    </FormControl>
                    {props.sourceType === 'confluence_page' || props.sourceType === 'website' || props.sourceType === 'video_link' ? (
                      <TextField
                        label={props.sourceType === 'website' ? 'Website URL' : props.sourceType === 'video_link' ? 'Video URL' : 'Confluence page link'}
                        value={props.sourceReferenceLink}
                        onChange={(event) => props.onChangeSourceReferenceLink(event.target.value)}
                        placeholder="https://..."
                        fullWidth
                      />
                    ) : null}
                    <TextField label="Content" value={props.sourceContent} onChange={(event) => props.onChangeSourceContent(event.target.value)} multiline minRows={10} fullWidth />
                    <Typography className="panel-note">
                      Supported uploads: images, PDF, Word, Excel, PowerPoint, video, text, markdown, CSV, and JSON files.
                    </Typography>
                  </Box>
                ) : selectedSource ? (
                  <>
                    <Box className="section-actions">
                      <Typography variant="h4">{selectedSource.title}</Typography>
                      <Button variant="outlined" onClick={() => setExpandedSourceOpen(true)}>
                        {isInlineTextSource(selectedSource.source_type) ? 'Expand' : 'Preview'}
                      </Button>
                    </Box>
                    <Typography className="panel-note" sx={{ mb: 2 }}>{sourceTypeLabel(selectedSource.source_type)}</Typography>
                    <Typography className="panel-note" sx={{ mb: 0.5 }}>
                      {auditLine('Added', selectedSource.created_by, selectedSource.created_at)}
                    </Typography>
                    <Typography className="panel-note" sx={{ mb: 2 }}>
                      {auditLine('Updated', selectedSource.updated_by, selectedSource.updated_at)}
                    </Typography>
                    {selectedSource.reference_link ? (
                      <Typography sx={{ mb: 2 }}>
                        <a href={selectedSource.reference_link} target="_blank" rel="noreferrer">
                          Open linked source
                        </a>
                      </Typography>
                    ) : null}
                    {isInlineTextSource(selectedSource.source_type) ? (
                      <Box className="source-document-frame">
                        <Typography className="source-document-content">{selectedSource.content}</Typography>
                      </Box>
                    ) : (
                      <Alert severity="info">
                        File type: {selectedSourceTypeBadge || 'Document'}. Use Preview to open the original file when available.
                      </Alert>
                    )}
                  </>
                ) : (
                  <Typography className="panel-note">Select a source material record to review details.</Typography>
                )}
              </Box>
            </Box>
          </CardContent>
        </Card>
        <Dialog open={expandedSourceOpen} onClose={() => setExpandedSourceOpen(false)} fullWidth maxWidth="md">
          <DialogTitle>
            <Box className="dialog-title-row">
              <span>{selectedSource?.title ?? 'Source material'}</span>
              <IconButton aria-label="Close preview" onClick={() => setExpandedSourceOpen(false)}>
                <CloseIcon />
              </IconButton>
            </Box>
          </DialogTitle>
          <DialogContent dividers>
            <Stack spacing={2}>
              {selectedSource?.source_type === 'video_link' && selectedSource.reference_link ? (
                  toEmbeddableVideoUrl(selectedSource.reference_link) ? (
                    <Box className="source-preview-media">
                      <iframe src={toEmbeddableVideoUrl(selectedSource.reference_link)} title={selectedSource?.title ?? 'Video preview'} className="source-preview-frame" allowFullScreen />
                    </Box>
                  ) : (
                    <Box className="source-preview-media">
                      <Stack spacing={1.5} sx={{ p: 2 }}>
                        <Typography variant="h6">{selectedSourceTypeBadge || 'Video'} preview</Typography>
                        <Typography color="text.secondary">
                          This video link does not support inline embedding here. Use the link below to open it directly.
                        </Typography>
                        <Button component="a" href={selectedSource.reference_link} target="_blank" rel="noreferrer" variant="contained">
                          Open video
                        </Button>
                      </Stack>
                    </Box>
                  )
              ) : selectedSourceFileUrl ? (
                canInlinePreview(selectedSourcePreviewKind) ? (
                  selectedSourcePreviewKind === 'image' ? (
                    <Box className="source-preview-media">
                      <img src={selectedSourceFileUrl} alt={selectedSource?.title ?? 'Source preview'} className="source-preview-image" />
                    </Box>
                  ) : selectedSourcePreviewKind === 'video' ? (
                    <Box className="source-preview-media">
                      <video controls src={selectedSourceFileUrl} className="source-preview-frame" />
                    </Box>
                  ) : (
                    <Box className="source-preview-media">
                      <iframe src={selectedSourceFileUrl} title={selectedSource?.title ?? 'Source preview'} className="source-preview-frame" />
                    </Box>
                  )
                ) : (
                  <Box className="source-preview-media">
                    <Stack spacing={1.5} sx={{ p: 2 }}>
                      <Typography variant="h6">{selectedSourceTypeBadge || 'Document'} preview</Typography>
                      <Typography color="text.secondary">
                        This file type does not reliably preview inline in the browser. Use the extracted text below for a quick peek.
                      </Typography>
                      <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
                        <Button component="a" href={selectedSourceFileUrl} target="_blank" rel="noreferrer" variant="contained">
                          Open file
                        </Button>
                        <Button component="a" href={selectedSourceFileUrl} download={selectedSource?.file_name ?? true} variant="outlined">
                          Download file
                        </Button>
                      </Stack>
                    </Stack>
                  </Box>
                )
              ) : null}
              {(((isInlineTextSource(selectedSource?.source_type ?? '') && selectedSource?.source_type !== 'video_link') ||
                selectedSourcePreviewKind === 'text' ||
                !selectedSourceFileUrl ||
                (selectedSourceFileUrl && !canInlinePreview(selectedSourcePreviewKind))) &&
                selectedSource?.source_type !== 'video_link') ? (
                <Box className="source-document-frame source-document-frame--expanded">
                  <Typography className="source-document-content">{selectedSource?.content ?? ''}</Typography>
                </Box>
              ) : (
                <Alert severity="info">
                  Preview is showing the original file. Extracted text used for synthesis is hidden for this file type.
                </Alert>
              )}
            </Stack>
          </DialogContent>
        </Dialog>
      </>
    )
  }

  if (props.activeNav === 'outputs') {
    return (
      <>
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mb: 2 }}>
            <Button variant="outlined" disabled={props.generatingDecomposition} onClick={props.onGenerateDecomposition}>
              {props.generatingDecomposition ? 'Generating…' : 'Generate epics + stories + AC'}
            </Button>
            {workspace.project.project_type === 'change_request_discovery' ? (
              <>
                <Button variant="outlined" disabled={props.validatingJpd} onClick={props.onValidateJpd}>
                  {props.validatingJpd ? 'Validating…' : 'Validate PLAN'}
                </Button>
                <Button variant="contained" disabled={props.publishingJpd} onClick={props.onPublishJpd}>
                  {props.publishingJpd ? 'Publishing…' : 'Publish to JPD'}
                </Button>
                {effectivePlanUrl ? (
                  <Button component="a" href={effectivePlanUrl} target="_blank" rel="noreferrer" variant="text">
                    Open PLAN
                  </Button>
                ) : null}
              </>
            ) : null}
          </Stack>
          <Box className="session-grid">
            {visibleArtifacts.map((artifact) => (
              <Card key={artifact.id} className="session-card" elevation={0}>
                <CardContent>
                  {(() => {
                    const supportsConfluencePublish = artifact.artifact_type === 'prd'
                    const fieldValue = effectiveConfluenceFieldValue(
                      workspace.project.project_type,
                      artifact.artifact_type,
                      workspace.project.confluence_page_url ?? '',
                      artifact.target_url ?? '',
                      artifactTargetUrls[artifact.id],
                    )
                    const openLink = (artifact.target_url ?? '').trim() || fieldValue.trim()
                    const useProjectDestinationForPrd =
                      workspace.project.project_type === 'full_discovery' &&
                      artifact.artifact_type === 'prd' &&
                      !(artifact.target_url ?? '').trim() &&
                      (workspace.project.confluence_page_url ?? '').trim() !== ''
                    return (
                      <>
                  <Box className="session-card__header">
                    <Stack direction="row" spacing={1} alignItems="center">
                      {artifact.content?.trim() ? <InsertDriveFileOutlinedIcon fontSize="small" /> : null}
                      <strong>{artifact.title}</strong>
                    </Stack>
                    <Chip label={sentenceCase(artifact.artifact_type)} size="small" color="info" variant="outlined" />
                  </Box>
                  <Stack direction="row" spacing={1} flexWrap="wrap" sx={{ mt: 1, mb: 1 }}>
                    <Chip label={sentenceCase(artifact.generation_status ?? 'stale')} size="small" color={generationChipColor(artifact.generation_status)} variant="outlined" />
                  </Stack>
                  <Typography className="panel-note">
                    {artifact.last_generated_at
                      ? `Last generated ${artifact.last_generated_at.replace('T', ' ').slice(0, 16)}`
                      : 'This artifact is ready to be refreshed from the latest knowledge model.'}
                  </Typography>
                  <Typography className="panel-note" sx={{ mt: 0.5 }}>
                    {auditLine('Created', artifact.created_by, artifact.created_at)}
                  </Typography>
                  <Typography className="panel-note">
                    {auditLine('Updated', artifact.updated_by, artifact.updated_at)}
                  </Typography>
                  {supportsConfluencePublish ? (
                    <>
                      <TextField
                        label="Confluence destination or page URL"
                        value={fieldValue}
                        placeholder="https://..."
                        fullWidth
                        size="small"
                        sx={{ mt: 1.5 }}
                        onChange={(event) => setArtifactTargetUrls((current) => ({ ...current, [artifact.id]: event.target.value }))}
                        onBlur={() => {
                          const targetUrl = fieldValue.trim()
                          const persistedUrl = (artifact.target_url ?? '').trim()
                          if (!useProjectDestinationForPrd && targetUrl !== persistedUrl) {
                            props.onSaveArtifactTargetUrl(artifact.id, targetUrl)
                          }
                        }}
                        disabled={props.savingArtifactTargetUrlId === artifact.id}
                        helperText={
                          useProjectDestinationForPrd
                            ? 'Using the project Confluence destination for first publish.'
                            : artifact.target_url
                              ? 'This PRD is already linked to a Confluence page. Publish updates that same page.'
                              : 'Use a folder or parent page URL for first publish.'
                        }
                      />
                      {openLink ? (
                        <Button
                          component="a"
                          href={openLink}
                          target="_blank"
                          rel="noreferrer"
                          variant="text"
                          sx={{ mt: 0.5, alignSelf: 'flex-start' }}
                        >
                          {artifact.target_url ? 'Open linked Confluence page' : 'Open Confluence destination'}
                        </Button>
                      ) : null}
                    </>
                  ) : null}
                  <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mt: 2 }}>
                    <Button
                      variant="contained"
                      disabled={props.refreshingArtifactId === artifact.id}
                      onClick={() => props.onRefreshArtifact(artifact.id)}
                    >
                      {props.refreshingArtifactId === artifact.id ? 'Refreshing…' : 'Update artifact'}
                    </Button>
                    <Button variant="outlined" disabled={!artifact.content?.trim()} onClick={() => props.onPreviewArtifact(artifact.id)}>
                      Preview
                    </Button>
                    {supportsConfluencePublish ? (
                      <Button
                        variant="outlined"
                        disabled={props.publishingConfluenceArtifactId === artifact.id || !fieldValue.trim()}
                        onClick={() => props.onPublishConfluenceArtifact(artifact.id, fieldValue)}
                      >
                        {props.publishingConfluenceArtifactId === artifact.id ? 'Publishing…' : 'Publish'}
                      </Button>
                    ) : null}
                    <Button
                      variant="outlined"
                      onClick={() => {
                        const blob = new Blob([artifact.content || ''], { type: 'text/plain;charset=utf-8' })
                        const url = URL.createObjectURL(blob)
                        const link = document.createElement('a')
                        link.href = url
                        link.download = `${artifact.title.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'artifact'}.md`
                        link.click()
                        URL.revokeObjectURL(url)
                      }}
                    >
                      Download
                    </Button>
                    <Button color="error" variant="text" onClick={() => props.onDeleteArtifact(artifact.id)}>
                      Delete
                    </Button>
                  </Stack>
                      </>
                    )
                  })()}
                </CardContent>
              </Card>
            ))}
          </Box>
        </CardContent>
      </Card>
      <Dialog open={Boolean(previewArtifact)} onClose={() => props.onPreviewArtifact(null)} fullWidth maxWidth="md">
        <DialogTitle>
          <Box className="dialog-title-row">
            <span>{previewArtifact?.title ?? 'Artifact preview'}</span>
            <IconButton aria-label="Close artifact preview" onClick={() => props.onPreviewArtifact(null)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent dividers>
          <Box className="source-document-frame source-document-frame--expanded">
            <Typography className="source-document-content">{previewArtifact?.content ?? ''}</Typography>
          </Box>
        </DialogContent>
      </Dialog>
      </>
    )
  }

  if (props.activeNav === 'knowledge') {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Box className="knowledge-group">
            <Typography className="eyebrow">Context retrieval</Typography>
            <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions">
              <TextField label="Context query" value={props.contextQuery} onChange={(event) => props.onChangeContextQuery(event.target.value)} fullWidth />
              <Button variant="outlined" disabled={props.loadingContextQuery} onClick={props.onRunContextQuery}>
                {props.loadingContextQuery ? 'Querying…' : 'Run query'}
              </Button>
            </Stack>
            <Box className="knowledge-list">
              {props.contextResults.length === 0 ? <Typography className="panel-note">Run a project context query to inspect retrieval results.</Typography> : null}
              {props.contextResults.map((result) => (
                <Card key={`${result.scope}-${result.item_id}-${result.title}`} className="session-card" elevation={0}>
                  <CardContent>
                    <Box className="session-card__header">
                      <strong>{result.title}</strong>
                      <Chip label={sentenceCase(result.scope)} size="small" variant="outlined" />
                    </Box>
                    <Typography sx={{ mt: 1 }}>{result.snippet}</Typography>
                  </CardContent>
                </Card>
              ))}
            </Box>
          </Box>
          <Box className="knowledge-groups">
            {knowledgeGroups.map(([entryType, entries]) => (
              <Box key={entryType} className="knowledge-group">
                <Typography className="eyebrow">{sentenceCase(entryType)}</Typography>
                <Box className="knowledge-list">
                  {entries.map((entry) => (
                    <Card key={entry.id} className="session-card" elevation={0}>
                      <CardContent>
                        <Box className="session-card__header">
                          <strong>{entry.title}</strong>
                          <Chip label={sentenceCase(entry.review_status ?? 'draft')} size="small" color={reviewChipColor(entry.review_status)} />
                        </Box>
                        {entry.content ? <Typography sx={{ mt: 1 }}>{entry.content}</Typography> : null}
                      </CardContent>
                    </Card>
                  ))}
                </Box>
              </Box>
            ))}
          </Box>
        </CardContent>
      </Card>
    )
  }

  return null
}
