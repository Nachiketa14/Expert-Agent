import CloseIcon from '@mui/icons-material/Close'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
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
import { useEffect, useState } from 'react'

import { FieldExample } from '../help/FieldExample'
import { HelpPopover } from '../help/HelpPopover'
import { fetchAuthorizedBlob } from '../../api'
import { type WorkspaceResponse } from '../../types'
import {
  auditLine,
  canInlinePreview,
  inferPreviewKind,
  isInlineTextSource,
  sourceTypeBadge,
  sourceTypeLabel,
  toEmbeddableVideoUrl,
  type WorkspacePanelProps,
} from './shared'

type SourcesTabProps = WorkspacePanelProps & {
  workspace: WorkspaceResponse
}

export default function SourcesTab(props: SourcesTabProps) {
  const [expandedSourceOpen, setExpandedSourceOpen] = useState(false)
  const [selectedSourceObjectUrl, setSelectedSourceObjectUrl] = useState('')
  const [selectedSourceBlobError, setSelectedSourceBlobError] = useState('')
  const workspace = props.workspace
  const selectedSource = workspace.documents.find((document) => document.id === props.selectedSourceId) ?? workspace.documents[0] ?? null
  const selectedSourceFileApiUrl = selectedSource?.file_name ? `/api/documents/${selectedSource.id}/file` : ''
  const selectedSourcePreviewKind = inferPreviewKind(selectedSource)
  const selectedSourceTypeBadge = selectedSource ? sourceTypeBadge(selectedSource) : ''
  const groupedDocuments = workspace.documents.reduce<Record<string, typeof workspace.documents>>((accumulator, document) => {
    const key = document.source_type
    accumulator[key] = accumulator[key] ?? []
    accumulator[key].push(document)
    return accumulator
  }, {})

  useEffect(() => {
    if (!expandedSourceOpen || !selectedSourceFileApiUrl) {
      setSelectedSourceBlobError('')
      setSelectedSourceObjectUrl((current) => {
        if (current) URL.revokeObjectURL(current)
        return ''
      })
      return
    }

    let cancelled = false
    setSelectedSourceBlobError('')
    setSelectedSourceObjectUrl((current) => {
      if (current) URL.revokeObjectURL(current)
      return ''
    })

    void (async () => {
      try {
        const blob = await fetchAuthorizedBlob(selectedSourceFileApiUrl)
        if (cancelled) return
        setSelectedSourceObjectUrl(URL.createObjectURL(blob))
      } catch (error) {
        if (cancelled) return
        setSelectedSourceBlobError(error instanceof Error ? error.message : 'Unable to load source preview.')
      }
    })()

    return () => {
      cancelled = true
      setSelectedSourceObjectUrl((current) => {
        if (current) URL.revokeObjectURL(current)
        return ''
      })
    }
  }, [expandedSourceOpen, selectedSourceFileApiUrl])

  return (
    <>
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Box className="list-detail-layout">
            <Box className="list-column">
              <Box className="section-actions">
              <HelpPopover
                title="Source materials"
                body="Source materials are the evidence base for interviews and outputs. The stronger the source set, the less the agent has to infer."
                bullets={[
                  'Use Jira issues, websites, notes, uploads, and linked pages as grounding material.',
                  'Choose the source type that best matches the evidence you are adding so the project stays reviewable later.',
                  'Use Jira import when existing issue context already contains useful discovery input.',
                  'Preview lets you inspect the original source or extracted text before relying on it in discovery.',
                ]}
              />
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
                  <FieldExample
                    label="View source note example"
                    example={`Current operator workflow requires manual handling of racetrack bets during live roulette play. Supervisors want the same audit and reporting behavior used by existing side-bet exceptions.`}
                  />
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
            ) : selectedSourceFileApiUrl ? (
              selectedSourceBlobError ? (
                <Alert severity="error">{selectedSourceBlobError}</Alert>
              ) : !selectedSourceObjectUrl ? (
                <Alert severity="info">Loading source preview…</Alert>
              ) : (
              canInlinePreview(selectedSourcePreviewKind) ? (
                selectedSourcePreviewKind === 'image' ? (
                  <Box className="source-preview-media">
                    <img src={selectedSourceObjectUrl} alt={selectedSource?.title ?? 'Source preview'} className="source-preview-image" />
                  </Box>
                ) : selectedSourcePreviewKind === 'video' ? (
                  <Box className="source-preview-media">
                    <video controls src={selectedSourceObjectUrl} className="source-preview-frame" />
                  </Box>
                ) : (
                  <Box className="source-preview-media">
                    <iframe src={selectedSourceObjectUrl} title={selectedSource?.title ?? 'Source preview'} className="source-preview-frame" />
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
                      <Button component="a" href={selectedSourceObjectUrl} target="_blank" rel="noreferrer" variant="contained">
                        Open file
                      </Button>
                      <Button component="a" href={selectedSourceObjectUrl} download={selectedSource?.file_name ?? true} variant="outlined">
                        Download file
                      </Button>
                    </Stack>
                  </Stack>
                </Box>
              ))
            ) : null}
            {(((isInlineTextSource(selectedSource?.source_type ?? '') && selectedSource?.source_type !== 'video_link') ||
              selectedSourcePreviewKind === 'text' ||
              !selectedSourceFileApiUrl ||
              (selectedSourceFileApiUrl && !canInlinePreview(selectedSourcePreviewKind))) &&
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
