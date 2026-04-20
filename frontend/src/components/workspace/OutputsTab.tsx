import CloseIcon from '@mui/icons-material/Close'
import InsertDriveFileOutlinedIcon from '@mui/icons-material/InsertDriveFileOutlined'
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Collapse,
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useState } from 'react'

import { HelpPopover } from '../help/HelpPopover'
import { sentenceCase, standardArtifactSeed, type WorkspaceResponse } from '../../types'
import {
  auditLine,
  effectiveConfluenceFieldValue,
  generationChipColor,
  planTargetUrl,
  type WorkspacePanelProps,
} from './shared'

type OutputsTabProps = WorkspacePanelProps & {
  workspace: WorkspaceResponse
}

export default function OutputsTab(props: OutputsTabProps) {
  const [artifactTargetUrls, setArtifactTargetUrls] = useState<Record<number, string>>({})
  const [expandedDescriptions, setExpandedDescriptions] = useState<Record<number, boolean>>({})
  const [planDraft, setPlanDraft] = useState<{ projectId: number; value: string } | null>(null)
  const workspace = props.workspace
  const artifactDefinitions = standardArtifactSeed(workspace.project.project_type)
  const visibleArtifactTypes = new Set(artifactDefinitions.map((artifact) => artifact.artifact_type))
  const artifactDescriptions = new Map(artifactDefinitions.map((artifact) => [artifact.artifact_type, artifact.content]))
  const visibleArtifacts = workspace.artifacts.filter((artifact) => visibleArtifactTypes.has(artifact.artifact_type))
  const planValue = planDraft?.projectId === workspace.project.id ? planDraft.value : workspace.project.plan_id ?? ''
  const effectivePlanUrl = planTargetUrl(workspace.project.plan_id ?? '', props.lastPublishedJpdUrl)
  const previewArtifact = workspace.artifacts.find((artifact) => artifact.id === props.previewArtifactId) ?? null

  return (
    <>
      <Card className="workspace-panel" elevation={0}>
        <CardContent>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mb: 2 }}>
            <HelpPopover
              title="Outputs"
              body="Outputs are structured artifacts generated from sources, sessions, and the current project knowledge model. Update refreshes content in the app; publish pushes the current artifact to an external system."
              bullets={[
                  'Use Preview to inspect content before publishing.',
                  'For full discovery, PRD publish goes to Confluence.',
                  'For change projects, publish sends the current JPD description content to the target PLAN item.',
                  'Epics and stories output is Jira-ready planning content, but not currently a native Jira bulk-import file.',
              ]}
            />
            <Button variant="outlined" disabled={props.generatingDecomposition} onClick={props.onGenerateDecomposition}>
              {props.generatingDecomposition ? 'Generating…' : 'Generate business case + epics'}
            </Button>
            {workspace.project.project_type === 'change_request_discovery' ? (
              <>
                <TextField
                  label="PLAN ID or URL"
                  value={planValue}
                  placeholder="PLAN-1795"
                  size="small"
                  onChange={(event) => setPlanDraft({ projectId: workspace.project.id, value: event.target.value })}
                  onBlur={() => {
                    if (planValue.trim() !== (workspace.project.plan_id ?? '').trim()) {
                      props.onSaveProjectPlanId(planValue)
                    }
                    setPlanDraft(null)
                  }}
                  helperText="Use the Jira Product Discovery issue key or full URL you want Publish to JPD to target."
                  sx={{ minWidth: { xs: '100%', md: 320 } }}
                />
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
            {visibleArtifacts.map((artifact) => {
              const supportsConfluencePublish = artifact.artifact_type === 'prd'
              const supportsJiraDirectCreate = artifact.artifact_type === 'jira_hierarchy_csv'
              const artifactDescription = artifactDescriptions.get(artifact.artifact_type)?.trim() ?? ''
              const isDescriptionExpanded = Boolean(expandedDescriptions[artifact.id])
              const createdBy = artifact.created_by?.trim() || workspace.project.created_by?.trim() || workspace.project.updated_by?.trim() || ''
              const updatedBy = artifact.updated_by?.trim() || workspace.project.updated_by?.trim() || workspace.project.created_by?.trim() || ''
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
                <Card key={artifact.id} className="session-card" elevation={0}>
                  <CardContent>
                    <Box className="session-card__header">
                      <Stack direction="row" spacing={1} alignItems="center">
                        {artifact.content?.trim() ? <InsertDriveFileOutlinedIcon fontSize="small" /> : null}
                        <strong>{artifact.title}</strong>
                      </Stack>
                      <Chip label={sentenceCase(artifact.artifact_type)} size="small" color="info" variant="outlined" />
                    </Box>
                    <Stack direction="row" spacing={1} flexWrap="wrap" sx={{ mt: 1, mb: 1 }}>
                      <Chip label={sentenceCase(artifact.generation_status ?? 'stale')} size="small" color={generationChipColor(artifact.generation_status)} variant="outlined" />
                      {props.refreshingArtifactId === artifact.id ? <Chip label="Refresh in progress" size="small" color="warning" variant="outlined" /> : null}
                    </Stack>
                    {artifactDescription ? (
                      <Box sx={{ mb: 1.5 }}>
                        <Button
                          variant="text"
                          size="small"
                          sx={{ px: 0, minWidth: 0 }}
                          onClick={() =>
                            setExpandedDescriptions((current) => ({
                              ...current,
                              [artifact.id]: !current[artifact.id],
                            }))
                          }
                        >
                          {isDescriptionExpanded ? 'Hide description' : 'Show description'}
                        </Button>
                        <Collapse in={isDescriptionExpanded}>
                          <Typography className="panel-note" sx={{ mt: 0.5 }}>
                            {artifactDescription}
                          </Typography>
                        </Collapse>
                      </Box>
                    ) : null}
                    <Typography className="panel-note">
                      {artifact.last_generated_at
                        ? `Last generated ${artifact.last_generated_at.replace('T', ' ').slice(0, 16)}`
                        : 'This artifact is ready to be refreshed from the latest knowledge model.'}
                    </Typography>
                    <Typography className="panel-note" sx={{ mt: 0.5 }}>
                      {auditLine('Created', createdBy, artifact.created_at)}
                    </Typography>
                    <Typography className="panel-note">
                      {auditLine('Updated', updatedBy, artifact.updated_at)}
                    </Typography>
                    {supportsJiraDirectCreate ? (
                      <Typography className="panel-note" sx={{ mt: 1 }}>
                        Direct Jira create is a separate integration flow. It is enabled only after this CSV artifact has been refreshed and a Jira Project Key is present on the project.
                      </Typography>
                    ) : null}
                    {supportsJiraDirectCreate && artifact.target_url ? (
                      <Button
                        component="a"
                        href={artifact.target_url}
                        target="_blank"
                        rel="noreferrer"
                        variant="text"
                        sx={{ mt: 0.5, alignSelf: 'flex-start' }}
                      >
                        Open Initiative Link
                      </Button>
                    ) : null}
                    {supportsConfluencePublish ? (
                      <>
                        <TextField
                          label="Confluence folder or linked page URL"
                          value={fieldValue}
                          placeholder="https://..."
                          fullWidth
                          size="small"
                          sx={{ mt: 1.5 }}
                          onChange={(event) => setArtifactTargetUrls((current) => ({ ...current, [artifact.id]: event.target.value }))}
                          onBlur={() => {
                            const targetUrl = fieldValue.trim()
                            const persistedUrl = (artifact.target_url ?? '').trim()
                            if (targetUrl !== persistedUrl) {
                              props.onSaveArtifactTargetUrl(artifact.id, targetUrl)
                            }
                          }}
                          disabled={props.savingArtifactTargetUrlId === artifact.id}
                          helperText={
                            useProjectDestinationForPrd
                              ? 'Using the saved Confluence folder for first publish.'
                              : artifact.target_url
                                ? 'This PRD is already linked to a Confluence page. Publish updates that same page.'
                                : 'Use a Confluence folder URL for first publish. After publish, this field keeps the linked page URL.'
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
                            {artifact.target_url ? 'Open linked Confluence page' : 'Open Confluence folder'}
                          </Button>
                        ) : null}
                      </>
                    ) : null}
                    <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} className="artifact-actions" sx={{ mt: 2 }}>
                      <Button variant="contained" disabled={props.refreshingArtifactId === artifact.id} onClick={() => props.onRefreshArtifact(artifact.id)}>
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
                      {supportsJiraDirectCreate ? (
                        <Button
                          variant="outlined"
                          disabled={
                            props.creatingJiraArtifactId === artifact.id ||
                            props.refreshingArtifactId === artifact.id ||
                            artifact.generation_status !== 'current' ||
                            !artifact.content?.trim() ||
                            !workspace.project.jira_project_key.trim()
                          }
                          onClick={() => props.onCreateJiraArtifact(artifact.id)}
                        >
                          {props.creatingJiraArtifactId === artifact.id ? 'Creating…' : 'Create in Jira'}
                        </Button>
                      ) : null}
                      <Button
                        variant="outlined"
                        onClick={() => {
                          const isCsvArtifact = artifact.artifact_type.endsWith('_csv')
                          const blob = new Blob(
                            [artifact.content || ''],
                            { type: isCsvArtifact ? 'text/csv;charset=utf-8' : 'text/plain;charset=utf-8' },
                          )
                          const url = URL.createObjectURL(blob)
                          const link = document.createElement('a')
                          link.href = url
                          const extension = isCsvArtifact ? 'csv' : 'md'
                          link.download = `${artifact.title.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'artifact'}.${extension}`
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
                  </CardContent>
                </Card>
              )
            })}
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
