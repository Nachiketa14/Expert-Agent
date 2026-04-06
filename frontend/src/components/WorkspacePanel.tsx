import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { Suspense, lazy } from 'react'

import {
  sentenceCase,
  verticalToneMap,
} from '../types'
import { auditLine, groupKnowledge, type WorkspacePanelProps } from './workspace/shared'

const SmesTab = lazy(async () => import('./workspace/SmesTab'))
const SessionsTab = lazy(async () => import('./workspace/SessionsTab'))
const SourcesTab = lazy(async () => import('./workspace/SourcesTab'))
const OutputsTab = lazy(async () => import('./workspace/OutputsTab'))

function reviewChipColor(status?: string): 'default' | 'success' | 'error' | 'warning' {
  if (status === 'confirmed') return 'success'
  if (status === 'conflicting') return 'error'
  if (status === 'needs_review') return 'warning'
  return 'default'
}

export function WorkspacePanel(props: WorkspacePanelProps) {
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
  const knowledgeGroups = groupKnowledge(workspace.knowledge)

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
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Novel features</span>
              <Typography>{workspace.project.novel_features || 'No novel features called out yet.'}</Typography>
            </Box>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Potential Later Phase Features</span>
              <Typography>{workspace.project.potential_later_phase_features || 'No later phase features called out yet.'}</Typography>
            </Box>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Business context</span>
              <Typography>{workspace.project.platform_context || 'No business context captured yet.'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Project type</span>
              <Typography>{sentenceCase(workspace.project.project_type)}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Jira project key</span>
              <Typography>{workspace.project.jira_project_key || 'Not set'}</Typography>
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
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Operating areas impacted</span>
              <Typography>{workspace.project.operating_areas.join(', ') || 'No operating areas selected'}</Typography>
              {workspace.project.primary_operating_area ? <Typography>Primary: {workspace.project.primary_operating_area}</Typography> : null}
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Creator</span>
              <Typography>{workspace.project.creator || 'Not specified'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Collaborators</span>
              <Typography>{workspace.project.collaborators.join(', ') || 'No collaborators listed'}</Typography>
            </Box>
            <Box className="summary-row">
              <span className="summary-label">Project activity</span>
              <Typography>{props.metrics.map((metric) => `${metric.label}: ${metric.value}`).join(' · ')}</Typography>
            </Box>
            <Box className="summary-row summary-row--stacked">
              <span className="summary-label">Audit</span>
              <Typography>{auditLine('Created', workspace.project.created_by, workspace.project.created_at)}</Typography>
              <Typography>{auditLine('Updated', workspace.project.updated_by, workspace.project.updated_at)}</Typography>
            </Box>
          </Stack>
        </CardContent>
      </Card>
    )
  }

  if (props.activeNav === 'smes') {
    return (
      <Suspense fallback={<Card className="workspace-panel" elevation={0}><CardContent><Typography className="panel-note">Loading SMEs…</Typography></CardContent></Card>}>
        <SmesTab {...props} workspace={workspace} />
      </Suspense>
    )
  }

  if (props.activeNav === 'sessions') {
    return (
      <Suspense fallback={<Card className="workspace-panel" elevation={0}><CardContent><Typography className="panel-note">Loading sessions…</Typography></CardContent></Card>}>
        <SessionsTab {...props} workspace={workspace} />
      </Suspense>
    )
  }

  if (props.activeNav === 'sources') {
    return (
      <Suspense fallback={<Card className="workspace-panel" elevation={0}><CardContent><Typography className="panel-note">Loading source materials…</Typography></CardContent></Card>}>
        <SourcesTab {...props} workspace={workspace} />
      </Suspense>
    )
  }

  if (props.activeNav === 'outputs') {
    return (
      <Suspense fallback={<Card className="workspace-panel" elevation={0}><CardContent><Typography className="panel-note">Loading outputs…</Typography></CardContent></Card>}>
        <OutputsTab {...props} workspace={workspace} />
      </Suspense>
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
