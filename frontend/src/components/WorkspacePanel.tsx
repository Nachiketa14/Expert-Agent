import ChatOutlinedIcon from '@mui/icons-material/ChatOutlined'
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined'
import FolderOutlinedIcon from '@mui/icons-material/FolderOutlined'
import HubOutlinedIcon from '@mui/icons-material/HubOutlined'
import PersonOutlineOutlinedIcon from '@mui/icons-material/PersonOutlineOutlined'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'

import {
  projectTypeLabel,
  sentenceCase,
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
  selectedSessionId: number | null
  selectedSessionDetail: DiscoverySessionDetail | null
  loadingSessionDetail: boolean
  refreshingArtifactId: number | null
  reviewingArtifactId: number | null
  savingArtifactReviewId: number | null
  contextQuery: string
  contextResults: ContextQueryResult[]
  loadingContextQuery: boolean
  generatingDecomposition: boolean
  generatingTestingPackage: boolean
  artifactReviewRubric: RubricPayload | null
  artifactReviewFeedback: Record<number, ArtifactReviewFeedback | null>
  sourceTitle: string
  sourceType: string
  sourceContent: string
  sourceReferenceLink: string
  savingSourceMaterial: boolean
  onSelectSession: (sessionId: number) => void
  onRefreshArtifact: (artifactId: number) => void
  onReviewArtifact: (artifactId: number, reviewStatus: string) => void
  onChangeContextQuery: (value: string) => void
  onRunContextQuery: () => void
  onGenerateDecomposition: () => void
  onGenerateTestingPackage: () => void
  onSaveArtifactReview: (artifactId: number, feedback: Omit<ArtifactReviewFeedback, 'artifact_id'>) => void
  onChangeSourceTitle: (value: string) => void
  onChangeSourceType: (value: string) => void
  onChangeSourceContent: (value: string) => void
  onChangeSourceReferenceLink: (value: string) => void
  onUploadSourceMaterial: (file: File | null) => void
  onSaveSourceMaterial: () => void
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

function reviewChipColor(status?: string): 'default' | 'success' | 'error' | 'warning' {
  if (status === 'confirmed') return 'success'
  if (status === 'conflicting') return 'error'
  if (status === 'needs_review') return 'warning'
  return 'default'
}

function generationChipColor(status?: string): 'default' | 'success' | 'info' {
  if (status === 'current') return 'success'
  if (status === 'refreshing') return 'info'
  return 'default'
}

function artifactFeedbackDraft(feedback: ArtifactReviewFeedback | null | undefined) {
  return {
    reviewer_name: feedback?.reviewer_name ?? '',
    business_clarity: feedback?.business_clarity ?? 0,
    completeness: feedback?.completeness ?? 0,
    granularity: feedback?.granularity ?? 0,
    ambiguity: feedback?.ambiguity ?? 0,
    traceability: feedback?.traceability ?? 0,
    delivery_usefulness: feedback?.delivery_usefulness ?? 0,
    qe_automation_readiness: feedback?.qe_automation_readiness ?? 0,
    notes: feedback?.notes ?? '',
  }
}

export function WorkspacePanel({
  activeNav,
  workspace,
  loadingWorkspace,
  metrics,
  selectedSessionId,
  selectedSessionDetail,
  loadingSessionDetail,
  refreshingArtifactId,
  reviewingArtifactId,
  savingArtifactReviewId,
  contextQuery,
  contextResults,
  loadingContextQuery,
  generatingDecomposition,
  generatingTestingPackage,
  artifactReviewRubric,
  artifactReviewFeedback,
  sourceTitle,
  sourceType,
  sourceContent,
  sourceReferenceLink,
  savingSourceMaterial,
  onSelectSession,
  onRefreshArtifact,
  onReviewArtifact,
  onChangeContextQuery,
  onRunContextQuery,
  onGenerateDecomposition,
  onGenerateTestingPackage,
  onSaveArtifactReview,
  onChangeSourceTitle,
  onChangeSourceType,
  onChangeSourceContent,
  onChangeSourceReferenceLink,
  onUploadSourceMaterial,
  onSaveSourceMaterial,
}: WorkspacePanelProps) {
  if (loadingWorkspace) {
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

  if (!workspace) {
    return (
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Alert severity="warning">The workspace could not be loaded.</Alert>
        </CardContent>
      </Card>
    )
  }

  const knowledgeGroups = groupKnowledge(workspace.knowledge)

  switch (activeNav) {
    case 'overview':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">Project overview</Typography>
                <Typography variant="h4">{workspace.project.name}</Typography>
              </Box>
              <Chip label={workspace.project.default_agent} variant="outlined" />
            </Box>
            <Box className="overview-grid">
              {metrics.map((metric) => (
                <Box key={metric.label} className="metric-block">
                  <span className="metric-label">{metric.label}</span>
                  <Typography variant="h5">{metric.value}</Typography>
                </Box>
              ))}
            </Box>
            <Box className="text-block">
              <Typography className="eyebrow">Project type</Typography>
              <Typography>{projectTypeLabel(workspace.project.project_type)}</Typography>
            </Box>
            <Box className="text-block">
              <Typography className="eyebrow">Discovery focus</Typography>
              <Typography>{workspace.project.description || 'No project focus has been captured yet.'}</Typography>
            </Box>
            {workspace.project.project_type === 'change_request_discovery' && workspace.project.target_issue_id ? (
              <Box className="text-block">
                <Typography className="eyebrow">Target Jira issue</Typography>
                <Typography>{workspace.project.target_issue_id}</Typography>
              </Box>
            ) : null}
            <Box className="text-block">
              <Typography className="eyebrow">Platform context</Typography>
              <Typography>{workspace.project.platform_context || 'No platform context has been added yet.'}</Typography>
            </Box>
            <Box className="text-block">
              <Typography className="eyebrow">Navigation model</Typography>
              <Typography>
                {workspace.project.project_type === 'change_request_discovery'
                  ? 'Use the same discovery system in a tighter intake mode focused on clarifying the request, capturing missing business context, and preparing structured development intake content.'
                  : 'Move between SMEs, sessions, knowledge, outputs, and source materials without forcing a rigid workflow path.'}
              </Typography>
            </Box>
          </CardContent>
        </Card>
      )
    case 'smes':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">SMEs</Typography>
                <Typography variant="h4">Contributor roster</Typography>
              </Box>
              <PersonOutlineOutlinedIcon />
            </Box>
            <Stack spacing={1.25}>
              {workspace.smes.length === 0 ? (
                <Alert severity="info">No SME profiles have been assigned to this project yet.</Alert>
              ) : (
                workspace.smes.map((profile) => (
                  <Card key={profile.id} className="session-card" elevation={0}>
                    <CardContent>
                      <Stack spacing={0.75}>
                        <Stack direction="row" justifyContent="space-between" gap={1} flexWrap="wrap">
                          <Typography variant="h6">{profile.name}</Typography>
                          <Chip label={sentenceCase(profile.role_mode)} size="small" variant="outlined" />
                        </Stack>
                        <Typography variant="body2">
                          {profile.title || sentenceCase(profile.role_mode)}
                          {profile.vertical ? ` · ${profile.vertical}` : ''}
                        </Typography>
                        <Typography variant="body2" className="panel-note">
                          {profile.expertise || profile.whatsapp_phone || 'No expertise summary added yet.'}
                        </Typography>
                        {profile.scope ? <Typography variant="body2">Scope: {profile.scope}</Typography> : null}
                      </Stack>
                    </CardContent>
                  </Card>
                ))
              )}
            </Stack>
            <Typography className="panel-note" sx={{ mt: 2 }}>
              SME context shapes questioning, helps route topics, and keeps sessions grounded in the right business lens.
            </Typography>
          </CardContent>
        </Card>
      )
    case 'sessions':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">Sessions</Typography>
                <Typography variant="h4">Persistent session visibility</Typography>
              </Box>
              <ChatOutlinedIcon />
            </Box>
            <Box className="session-layout">
              <Box className="session-grid">
                {workspace.sessions.map((session) => (
                  <button
                    key={session.id}
                    type="button"
                    className={`session-card session-card--selectable ${selectedSessionId === session.id ? 'is-selected' : ''}`}
                    onClick={() => onSelectSession(session.id)}
                  >
                    <div className="session-card__header">
                      <strong>{session.title}</strong>
                      <Chip
                        label={sentenceCase(session.status)}
                        size="small"
                        color={session.status === 'submitted' ? 'success' : session.status === 'paused' ? 'warning' : 'info'}
                      />
                    </div>
                    <span>{sentenceCase(session.interaction_mode)} mode</span>
                    <p>{session.summary || 'No summary yet.'}</p>
                    <p className="panel-note">
                      {session.sme_name ? `${session.sme_name} · ` : ''}
                      {session.sme_role ? sentenceCase(session.sme_role) : 'Awaiting SME assignment'}
                    </p>
                  </button>
                ))}
              </Box>
              <Box className="session-detail">
                {loadingSessionDetail ? (
                  <Stack direction="row" spacing={1.5} alignItems="center">
                    <CircularProgress size={18} />
                    <Typography>Loading session detail</Typography>
                  </Stack>
                ) : selectedSessionDetail ? (
                  <>
                    <Box className="panel-heading">
                      <Box>
                        <Typography className="eyebrow">Session detail</Typography>
                        <Typography variant="h4">{selectedSessionDetail.title}</Typography>
                      </Box>
                      <Chip label={sentenceCase(selectedSessionDetail.channel_type ?? 'web')} size="small" variant="outlined" />
                    </Box>
                    <Typography className="panel-note" sx={{ mb: 2 }}>
                      {sentenceCase(selectedSessionDetail.interaction_mode)} · {sentenceCase(selectedSessionDetail.status)}
                      {selectedSessionDetail.topic ? ` · ${selectedSessionDetail.topic}` : ''}
                    </Typography>
                    <Box className="session-messages">
                      {selectedSessionDetail.messages.length === 0 ? (
                        <Typography className="panel-note">No session messages captured yet.</Typography>
                      ) : (
                        selectedSessionDetail.messages.map((message, index) => (
                          <Box key={`${message.role}-${index}`} className={`session-message session-message--${message.role}`}>
                            <Typography variant="subtitle2">{message.role === 'assistant' ? 'Agent' : 'SME'}</Typography>
                            <Typography>{message.content}</Typography>
                          </Box>
                        ))
                      )}
                    </Box>
                  </>
                ) : (
                  <Typography className="panel-note">Select a session to review its messages and channel detail.</Typography>
                )}
              </Box>
            </Box>
          </CardContent>
        </Card>
      )
    case 'knowledge':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">Knowledge model</Typography>
                <Typography variant="h4">Structured and conversational understanding</Typography>
              </Box>
              <HubOutlinedIcon />
            </Box>
            <Box className="knowledge-groups">
              <Box className="knowledge-group">
                <Typography className="eyebrow">Context retrieval</Typography>
                <Typography className="panel-note" sx={{ mb: 2 }}>
                  Query the current project context the same way a future MCP consumer would: project-scoped, structured, and tied to sessions, knowledge, artifacts, and source materials.
                </Typography>
                <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions">
                  <TextField
                    label="Context query"
                    placeholder="Find workflows, rules, constraints, or related source evidence"
                    value={contextQuery}
                    onChange={(event) => onChangeContextQuery(event.target.value)}
                    fullWidth
                  />
                  <Button variant="outlined" disabled={loadingContextQuery} onClick={onRunContextQuery}>
                    {loadingContextQuery ? 'Querying…' : 'Run query'}
                  </Button>
                </Stack>
                <Box className="knowledge-list">
                  {contextResults.length === 0 ? (
                    <Typography className="panel-note">Run a project context query to inspect what the retrieval layer would return.</Typography>
                  ) : (
                    contextResults.map((result) => (
                      <Card key={`${result.scope}-${result.item_id}-${result.title}`} className="session-card" elevation={0}>
                        <CardContent>
                          <Box className="session-card__header">
                            <strong>{result.title}</strong>
                            <Chip label={sentenceCase(result.scope)} size="small" variant="outlined" />
                          </Box>
                          <Typography sx={{ mt: 1 }}>{result.snippet}</Typography>
                          <Typography className="knowledge-entry__meta">
                            {result.source_label ? `${sentenceCase(result.source_label)} · ` : ''}
                            Match score: {result.score}
                          </Typography>
                        </CardContent>
                      </Card>
                    ))
                  )}
                </Box>
              </Box>
              {knowledgeGroups.map(([entryType, entries]) => (
                <Box key={entryType} className="knowledge-group">
                  <Typography className="eyebrow">{sentenceCase(entryType)}</Typography>
                  <Box className="knowledge-list">
                    {entries.map((entry) => (
                      <Card key={entry.id} className="session-card" elevation={0}>
                        <CardContent>
                          <Box className="knowledge-entry__header">
                            <strong>{entry.title}</strong>
                            <Chip
                              label={sentenceCase(entry.review_status ?? 'draft')}
                              size="small"
                              color={reviewChipColor(entry.review_status)}
                            />
                          </Box>
                          {entry.content ? <Typography sx={{ mt: 1 }}>{entry.content}</Typography> : null}
                          {entry.source_session_title || entry.source_document_title || entry.source_sme_name || entry.provenance_note ? (
                            <Typography className="knowledge-entry__meta">
                              {entry.source_session_title ? `Session: ${entry.source_session_title}` : ''}
                              {entry.source_document_title ? `${entry.source_session_title ? ' · ' : ''}Source: ${entry.source_document_title}` : ''}
                              {entry.source_sme_name ? `${entry.source_session_title || entry.source_document_title ? ' · ' : ''}SME: ${entry.source_sme_name}` : ''}
                              {entry.provenance_note ? `${entry.source_session_title || entry.source_document_title || entry.source_sme_name ? ' · ' : ''}${entry.provenance_note}` : ''}
                            </Typography>
                          ) : null}
                        </CardContent>
                      </Card>
                    ))}
                  </Box>
                </Box>
              ))}
            </Box>
            <Typography className="panel-note" sx={{ mt: 2 }}>
              This view should keep evolving as new sessions, transcripts, and uploaded materials add evidence to the project model.
            </Typography>
          </CardContent>
        </Card>
      )
    case 'outputs':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">Outputs</Typography>
                <Typography variant="h4">PM-controlled artifact generation</Typography>
              </Box>
              <DescriptionOutlinedIcon />
            </Box>
            <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mb: 2 }}>
              <Button variant="outlined" disabled={generatingDecomposition} onClick={onGenerateDecomposition}>
                {generatingDecomposition ? 'Generating…' : 'Generate stories and acceptance criteria'}
              </Button>
              <Button variant="outlined" disabled={generatingTestingPackage} onClick={onGenerateTestingPackage}>
                {generatingTestingPackage ? 'Generating…' : 'Generate test package'}
              </Button>
            </Stack>
            <Box className="session-grid">
              {workspace.artifacts.map((artifact) => (
                <Card key={artifact.id} className="session-card" elevation={0}>
                  <CardContent>
                    <Box className="session-card__header">
                      <strong>{artifact.title}</strong>
                      <Chip label={sentenceCase(artifact.artifact_type)} size="small" color="info" variant="outlined" />
                    </Box>
                    <Stack direction="row" spacing={1} flexWrap="wrap" sx={{ mt: 1, mb: 1 }}>
                      <Chip
                        label={sentenceCase(artifact.review_status ?? 'draft')}
                        size="small"
                        color={reviewChipColor(artifact.review_status)}
                      />
                      <Chip
                        label={sentenceCase(artifact.generation_status ?? 'stale')}
                        size="small"
                        color={generationChipColor(artifact.generation_status)}
                        variant="outlined"
                      />
                    </Stack>
                    <Typography>{artifact.content || 'This artifact is ready to be refreshed from the latest knowledge model.'}</Typography>
                    {artifact.refresh_note ? <Typography className="panel-note" sx={{ mt: 1 }}>{artifact.refresh_note}</Typography> : null}
                    <Typography className="panel-note" sx={{ mt: 1 }}>
                      {artifact.last_generated_at
                        ? `Last updated: ${artifact.last_generated_at}`
                        : 'This output has not been generated from the current knowledge model yet.'}
                    </Typography>
                    <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mt: 2 }}>
                      <Button
                        variant="contained"
                        disabled={refreshingArtifactId === artifact.id}
                        onClick={() => onRefreshArtifact(artifact.id)}
                      >
                        {refreshingArtifactId === artifact.id ? 'Refreshing…' : 'Update artifact'}
                      </Button>
                      <Button
                        variant="outlined"
                        disabled={reviewingArtifactId === artifact.id}
                        onClick={() => onReviewArtifact(artifact.id, 'confirmed')}
                      >
                        Confirm
                      </Button>
                      <Button
                        variant="text"
                        disabled={reviewingArtifactId === artifact.id}
                        onClick={() => onReviewArtifact(artifact.id, 'needs_review')}
                      >
                        Needs review
                      </Button>
                    </Stack>
                    {artifactReviewRubric ? (
                      <Box className="artifact-review">
                        <Typography className="eyebrow">Rubric review aid</Typography>
                        {artifactReviewRubric.artifact_guidance[artifact.artifact_type]?.length ? (
                          <Box className="knowledge-list" component="ul" sx={{ pl: 2 }}>
                            {artifactReviewRubric.artifact_guidance[artifact.artifact_type].map((line) => (
                              <li key={line}>
                                <Typography>{line}</Typography>
                              </li>
                            ))}
                          </Box>
                        ) : (
                          <Typography className="panel-note">
                            Use the shared rubric dimensions to capture structure, content, and granularity feedback.
                          </Typography>
                        )}
                        <TextField
                          label="Reviewer"
                          value={artifactReviewFeedback[artifact.id]?.reviewer_name ?? ''}
                          onChange={(event) =>
                            onSaveArtifactReview(artifact.id, {
                              ...artifactFeedbackDraft(artifactReviewFeedback[artifact.id]),
                              reviewer_name: event.target.value,
                            })
                          }
                          fullWidth
                          sx={{ mt: 1.5 }}
                        />
                        <Box className="artifact-review-grid">
                          {artifactReviewRubric.dimensions.map((dimension) => (
                            <FormControl key={`${artifact.id}-${dimension.key}`} fullWidth size="small">
                              <InputLabel id={`${artifact.id}-${dimension.key}-label`}>{dimension.label}</InputLabel>
                              <Select
                                labelId={`${artifact.id}-${dimension.key}-label`}
                                label={dimension.label}
                                value={String((artifactReviewFeedback[artifact.id]?.[dimension.key as keyof ArtifactReviewFeedback] as number | undefined) ?? 0)}
                                onChange={(event) =>
                                  onSaveArtifactReview(artifact.id, {
                                    ...artifactFeedbackDraft(artifactReviewFeedback[artifact.id]),
                                    [dimension.key]: Number(event.target.value),
                                  } as Omit<ArtifactReviewFeedback, 'artifact_id'>)
                                }
                              >
                                <MenuItem value="0">Not scored</MenuItem>
                                {Object.entries(artifactReviewRubric.scale).map(([score, label]) => (
                                  <MenuItem key={score} value={score}>
                                    {score} - {label}
                                  </MenuItem>
                                ))}
                              </Select>
                            </FormControl>
                          ))}
                        </Box>
                        <TextField
                          label="Review notes"
                          value={artifactReviewFeedback[artifact.id]?.notes ?? ''}
                          onChange={(event) =>
                            onSaveArtifactReview(artifact.id, {
                              ...artifactFeedbackDraft(artifactReviewFeedback[artifact.id]),
                              notes: event.target.value,
                            })
                          }
                          fullWidth
                          multiline
                          minRows={4}
                          sx={{ mt: 1.5 }}
                        />
                        <Typography className="panel-note" sx={{ mt: 1 }}>
                          {savingArtifactReviewId === artifact.id
                            ? 'Saving review feedback…'
                            : 'Review scores and notes are saved to this artifact.'}
                        </Typography>
                      </Box>
                    ) : null}
                  </CardContent>
                </Card>
              ))}
            </Box>
          </CardContent>
        </Card>
      )
    case 'sources':
      return (
        <Card className="workspace-panel" elevation={0}>
          <CardContent>
            <Box className="panel-heading">
              <Box>
                <Typography className="eyebrow">Source materials</Typography>
                <Typography variant="h4">Shared evidence base</Typography>
              </Box>
              <FolderOutlinedIcon />
            </Box>
            <Box className="setup-grid" sx={{ mb: 2 }}>
              <Card className="setup-card" elevation={0}>
                <CardContent className="setup-form">
                  <Typography className="eyebrow">Add source material</Typography>
                  <TextField
                    label="Source title"
                    value={sourceTitle}
                    onChange={(event) => onChangeSourceTitle(event.target.value)}
                    fullWidth
                  />
                  <FormControl fullWidth>
                    <InputLabel id="source-type-label">Source type</InputLabel>
                    <Select
                      labelId="source-type-label"
                      label="Source type"
                      value={sourceType}
                      onChange={(event) => onChangeSourceType(String(event.target.value))}
                    >
                      <MenuItem value="notes">Notes</MenuItem>
                      <MenuItem value="transcript">Transcript</MenuItem>
                      <MenuItem value="sop">SOP</MenuItem>
                      <MenuItem value="report">Report</MenuItem>
                      <MenuItem value="confluence_page">Confluence page</MenuItem>
                    </Select>
                  </FormControl>
                  {sourceType === 'confluence_page' ? (
                    <TextField
                      label="Confluence page link"
                      value={sourceReferenceLink}
                      onChange={(event) => onChangeSourceReferenceLink(event.target.value)}
                      fullWidth
                    />
                  ) : null}
                  <TextField
                    label={sourceType === 'transcript' ? 'Transcript or extracted content' : 'Source content'}
                    value={sourceContent}
                    onChange={(event) => onChangeSourceContent(event.target.value)}
                    multiline
                    minRows={8}
                    fullWidth
                  />
                  <Button component="label" variant="outlined" startIcon={<UploadFileOutlinedIcon />}>
                    Upload file or transcript
                    <input hidden type="file" onChange={(event) => onUploadSourceMaterial(event.target.files?.[0] ?? null)} />
                  </Button>
                  <Button variant="contained" disabled={savingSourceMaterial} onClick={onSaveSourceMaterial}>
                    {savingSourceMaterial ? 'Saving…' : 'Save source material'}
                  </Button>
                </CardContent>
              </Card>
              <Card className="setup-card" elevation={0}>
                <CardContent>
                  <Typography className="eyebrow">How to use sources</Typography>
                  <Typography className="panel-note">
                    Add meeting transcripts, SOP excerpts, report samples, raw notes, or a Confluence page link. Everything saved here becomes reusable project evidence for questioning, synthesis, and outputs.
                  </Typography>
                </CardContent>
              </Card>
            </Box>
            <Box className="session-grid">
              {workspace.documents.length === 0 ? (
                <Alert severity="info">No source materials have been added to this project yet.</Alert>
              ) : (
                workspace.documents.map((document) => (
                  <Card key={document.id} className="session-card" elevation={0}>
                    <CardContent>
                      <Box className="session-card__header">
                        <strong>{document.title}</strong>
                        <Chip label={sentenceCase(document.source_type)} size="small" color="secondary" variant="outlined" />
                      </Box>
                      <Typography sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>{document.content}</Typography>
                    </CardContent>
                  </Card>
                ))
              )}
            </Box>
          </CardContent>
        </Card>
      )
  }
}
