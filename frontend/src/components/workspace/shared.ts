import {
  sentenceCase,
  type ArtifactReviewFeedback,
  type ContextQueryResult,
  type DiscoverySessionDetail,
  type KnowledgeEntry,
  type NavKey,
  type RubricPayload,
  type WorkspaceResponse,
} from '../../types'

export type WorkspacePanelProps = {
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
  creatingJiraArtifactId: number | null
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
  serverTeamsAvailable: boolean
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
  sendingTeamsInvite: boolean
  newSessionTitle: string
  newSessionType: string
  newSessionPreReadArtifactId: number | ''
  newSessionMode: string
  newSessionChannelType: string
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
  smePersonaKey: string
  smePhoneCountry: string
  smeWhatsappPhone: string
  smeTeamsUpn: string
  smeEmail: string
  smeLinkedinUrl: string
  smeTitle: string
  smeOrganization: string
  smeOrganizationChoice: string
  smeTeam: string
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
  onChangeNewSessionType: (value: string) => void
  onChangeNewSessionPreReadArtifactId: (value: number | '') => void
  onChangeNewSessionMode: (value: string) => void
  onChangeNewSessionChannelType: (value: string) => void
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
  onSendTeamsInvite: () => void
  onExportSessionTranscript: () => void
  onReturnToProjectList: () => void
  onChangeSmeName: (value: string) => void
  onChangeSmePersonaKey: (value: string) => void
  onApplySmePersonaPreset: () => void
  onChangeSmePhoneCountry: (value: string) => void
  onChangeSmeWhatsappPhone: (value: string) => void
  onChangeSmeTeamsUpn: (value: string) => void
  onChangeSmeEmail: (value: string) => void
  onChangeSmeLinkedinUrl: (value: string) => void
  onChangeSmeTitle: (value: string) => void
  onChangeSmeOrganization: (value: string) => void
  onChangeSmeOrganizationChoice: (value: string) => void
  onChangeSmeTeam: (value: string) => void
  onChangeSmeRoleMode: (value: string) => void
  onChangeSmeVertical: (value: string) => void
  onChangeSmeVerticalChoice: (value: string) => void
  onChangeSmeExpertise: (value: string) => void
  onChangeSmeNotes: (value: string) => void
  onChangeSmeScope: (value: string) => void
  onSaveProjectSme: () => void
  onRefreshArtifact: (artifactId: number, targetUrl?: string) => void
  onPublishConfluenceArtifact: (artifactId: number, pageUrl: string) => void
  onCreateJiraArtifact: (artifactId: number) => void
  onPreviewArtifact: (artifactId: number | null) => void
  onSaveArtifactTargetUrl: (artifactId: number, targetUrl: string) => void
  onSaveProjectPlanId: (planId: string) => void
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

export function groupKnowledge(entries: KnowledgeEntry[]) {
  const grouped = new Map<string, KnowledgeEntry[]>()
  for (const entry of entries) {
    const items = grouped.get(entry.entry_type) ?? []
    items.push(entry)
    grouped.set(entry.entry_type, items)
  }
  return Array.from(grouped.entries())
}

export function generationChipColor(status?: string): 'default' | 'success' | 'info' {
  if (status === 'current') return 'success'
  if (status === 'refreshing') return 'info'
  return 'default'
}

export function sourceTypeLabel(value: string) {
  if (value === 'sop') return 'SOP'
  if (value === 'uploaded_document') return 'Uploaded document'
  if (value === 'confluence_page') return 'Confluence page'
  if (value === 'jira_issue') return 'Jira issue'
  if (value === 'website') return 'Website'
  if (value === 'video_link') return 'Video link'
  return sentenceCase(value)
}

export function inferPreviewKind(document?: WorkspaceResponse['documents'][number] | null) {
  const mime = (document?.mime_type ?? '').toLowerCase()
  const fileName = (document?.file_name ?? document?.title ?? '').toLowerCase()
  if (mime.startsWith('image/') || /\.(png|jpe?g|gif|webp|bmp|svg)$/.test(fileName)) return 'image'
  if (mime.startsWith('video/') || /\.(mp4|mov|m4v|webm|avi)$/i.test(fileName) || document?.source_type === 'video_link') return 'video'
  if (mime === 'application/pdf' || /\.pdf$/.test(fileName)) return 'pdf'
  if (mime.includes('text') || /\.(txt|md|csv|json)$/.test(fileName)) return 'text'
  return 'file'
}

export function sourceTypeBadge(document: WorkspaceResponse['documents'][number]) {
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

export function canInlinePreview(kind: string) {
  return kind === 'image' || kind === 'pdf' || kind === 'video'
}

export function isInlineTextSource(value: string) {
  return value === 'notes' || value === 'transcript' || value === 'confluence_page' || value === 'jira_issue' || value === 'website'
}

export function toEmbeddableVideoUrl(url: string) {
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

export function effectiveConfluenceFieldValue(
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

export function planTargetUrl(planValue: string, publishedUrl: string) {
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

function formatAuditActor(actor?: string) {
  const trimmed = (actor ?? '').trim()
  if (!trimmed) return 'Unknown'
  const match = trimmed.match(/^(.*?)\s*\([^()]+@[^()]+\)\s*$/)
  if (match?.[1]?.trim()) return match[1].trim()
  return trimmed
}

export function auditLine(label: string, actor?: string, timestamp?: string | null) {
  return `${label}: ${formatAuditActor(actor)} · ${formatAuditTimestamp(timestamp)}`
}
