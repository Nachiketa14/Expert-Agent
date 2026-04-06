import SettingsOutlinedIcon from '@mui/icons-material/SettingsOutlined'
import {
  Box,
  Button,
  Chip,
  Drawer,
  FormControl,
  InputLabel,
  Link,
  MenuItem,
  Select,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { useState } from 'react'

import { projectTypeOptions, roleOptions, type Project, type StatusState } from '../types'
import type { IdentityAuditEvent, IdentitySession } from '../types'

type ServiceStatus = { state: StatusState; text: string }

type SettingsDrawerProps = {
  drawerOpen: boolean
  drawerPinned: boolean
  onOpen: () => void
  onCloseIfNotPinned: () => void
  onTogglePinned: () => void
  openAiKey: string
  twilioSid: string
  twilioToken: string
  authEnabled: boolean
  authLoading: boolean
  identitySession: IdentitySession | null
  identityAudit: IdentityAuditEvent[]
  operatorName: string
  openAiStatus: ServiceStatus
  twilioStatus: ServiceStatus
  serverOpenAiAvailable: boolean
  localOpenAiKeyPresent: boolean
  projects: Project[]
  selectedProjectId: number | null
  projectName: string
  projectType: Project['project_type']
  projectDescription: string
  targetIssueId: string
  platformContext: string
  projectOrganizations: string[]
  projectOrganizationOther: string
  projectVerticals: string[]
  roleMode: string
  notes: string
  onChangeOpenAiKey: (value: string) => void
  onChangeTwilioSid: (value: string) => void
  onChangeTwilioToken: (value: string) => void
  onChangeOperatorName: (value: string) => void
  onSelectProject: (projectId: number) => void
  onChangeProjectName: (value: string) => void
  onChangeProjectType: (value: string) => void
  onChangeProjectDescription: (value: string) => void
  onChangeTargetIssueId: (value: string) => void
  onChangePlatformContext: (value: string) => void
  onChangeProjectOrganizations: (value: string[]) => void
  onChangeProjectOrganizationOther: (value: string) => void
  onChangeProjectVerticals: (value: string[]) => void
  onChangeRoleMode: (value: string) => void
  onChangeNotes: (value: string) => void
  onSaveOpenAi: () => void
  onTestOpenAi: () => void
  onSaveTwilio: () => void
  onTestTwilio: () => void
  onSaveOperator: () => void
  onRefreshIdentityAudit: () => void
  onSaveProject: () => void
}

function chipColor(state: StatusState): 'success' | 'warning' | 'error' {
  if (state === 'green') return 'success'
  if (state === 'amber') return 'warning'
  return 'error'
}

export function SettingsDrawer(props: SettingsDrawerProps) {
  const [tab, setTab] = useState(0)

  return (
    <>
      <div className="settings-hotspot" onMouseEnter={props.onOpen} aria-hidden="true" />
      <Drawer
        anchor="right"
        open={props.drawerOpen}
        variant="persistent"
        PaperProps={{
          sx: {
            width: 420,
            top: 48,
            height: 'calc(100vh - 48px)',
            borderTopLeftRadius: 24,
            borderBottomLeftRadius: 24,
            bgcolor: 'background.paper',
            boxShadow: '0 16px 48px rgba(0,0,0,0.14)',
          },
          onMouseEnter: props.onOpen,
          onMouseLeave: props.onCloseIfNotPinned,
        }}
      >
        <Box sx={{ p: 2.5, display: 'grid', gap: 2 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Stack direction="row" spacing={1} alignItems="center">
              <SettingsOutlinedIcon />
              <Typography variant="h6">Settings</Typography>
            </Stack>
            <Button variant={props.drawerPinned ? 'contained' : 'outlined'} size="small" onClick={props.onTogglePinned}>
              {props.drawerPinned ? 'Pinned' : 'Pin'}
            </Button>
          </Stack>
          <Tabs value={tab} onChange={(_, value) => setTab(value)} variant="fullWidth">
            <Tab label="OpenAI" />
            <Tab label="Twilio" />
            <Tab label="Project" />
          </Tabs>

          {tab === 0 ? (
            <Stack spacing={2}>
              <Chip label={props.openAiStatus.text} color={chipColor(props.openAiStatus.state)} size="small" />
              <Stack spacing={0.75}>
                <Typography variant="body2" color="text.secondary">
                  PM/browser key: {props.localOpenAiKeyPresent ? 'Present' : 'Missing'}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Server key: {props.serverOpenAiAvailable ? 'Configured' : 'Not configured'}
                </Typography>
              </Stack>
              <TextField
                label="Secret key"
                type="password"
                value={props.openAiKey}
                onChange={(event) => props.onChangeOpenAiKey(event.target.value)}
                fullWidth
              />
              <Stack direction="row" spacing={1}>
                <Button variant="contained" onClick={props.onSaveOpenAi}>Save</Button>
                <Button variant="outlined" onClick={props.onTestOpenAi}>Test</Button>
              </Stack>
              <Link href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">
                Create or manage OpenAI API keys
              </Link>
            </Stack>
          ) : null}

          {tab === 1 ? (
            <Stack spacing={2}>
              <Chip label={props.twilioStatus.text} color={chipColor(props.twilioStatus.state)} size="small" />
              <TextField label="Account SID" value={props.twilioSid} onChange={(event) => props.onChangeTwilioSid(event.target.value)} fullWidth />
              <TextField
                label="Auth token"
                type="password"
                value={props.twilioToken}
                onChange={(event) => props.onChangeTwilioToken(event.target.value)}
                fullWidth
              />
              <Stack direction="row" spacing={1}>
                <Button variant="contained" onClick={props.onSaveTwilio}>Save</Button>
                <Button variant="outlined" onClick={props.onTestTwilio}>Test</Button>
              </Stack>
              <Link href="https://console.twilio.com/" target="_blank" rel="noreferrer">
                Open Twilio Console
              </Link>
            </Stack>
          ) : null}

          {tab === 2 ? (
            <Stack spacing={2}>
              {props.authEnabled ? (
                <Stack spacing={1.5}>
                  <Chip
                    label={props.authLoading ? 'Connecting to Microsoft Entra ID' : props.identitySession?.actor_name || 'Signed in with Microsoft Entra ID'}
                    color="success"
                    size="small"
                  />
                  <Typography variant="body2" color="text.secondary">
                    Audit identity is taken from the signed-in Microsoft Entra ID account and applied to API mutations automatically.
                  </Typography>
                  <TextField
                    label="Signed-in email"
                    value={props.identitySession?.email || props.identitySession?.username || ''}
                    fullWidth
                    InputProps={{ readOnly: true }}
                  />
                  <Button variant="outlined" onClick={props.onRefreshIdentityAudit}>
                    Refresh identity audit
                  </Button>
                  <Stack spacing={1}>
                    {props.identityAudit.length === 0 ? (
                      <Typography variant="body2" color="text.secondary">
                        No identity audit events have been recorded yet.
                      </Typography>
                    ) : (
                      props.identityAudit.slice(0, 8).map((event) => (
                        <Box key={event.id} sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 2, px: 1.5, py: 1 }}>
                          <Typography variant="body2" fontWeight={600}>
                            {event.event_type.replaceAll('_', ' ')}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {event.method} {event.route} · {event.actor_email || event.actor_name} · {event.created_at}
                          </Typography>
                        </Box>
                      ))
                    )}
                  </Stack>
                </Stack>
              ) : (
                <>
                  <TextField
                    label="Operator name"
                    value={props.operatorName}
                    onChange={(event) => props.onChangeOperatorName(event.target.value)}
                    fullWidth
                    helperText="Used for audit trail entries such as who created sessions, sources, and outputs."
                  />
                  <Button variant="outlined" onClick={props.onSaveOperator}>
                    Save operator
                  </Button>
                </>
              )}
              <FormControl fullWidth>
                <InputLabel id="drawer-project-select-label">Current project</InputLabel>
                <Select
                  labelId="drawer-project-select-label"
                  label="Current project"
                  value={props.selectedProjectId === null ? '' : String(props.selectedProjectId)}
                  onChange={(event) => {
                    const value = Number(event.target.value)
                    if (value) props.onSelectProject(value)
                  }}
                >
                  {props.projects.map((project) => (
                    <MenuItem key={project.id} value={String(project.id)}>
                      {project.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField label="Project name" value={props.projectName} onChange={(event) => props.onChangeProjectName(event.target.value)} fullWidth />
              <FormControl fullWidth>
                <InputLabel id="drawer-project-type-label">Project type</InputLabel>
                <Select
                  labelId="drawer-project-type-label"
                  label="Project type"
                  value={props.projectType}
                  onChange={(event) => props.onChangeProjectType(String(event.target.value))}
                >
                  {projectTypeOptions.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {option.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                label="Discovery scope"
                value={props.projectDescription}
                onChange={(event) => props.onChangeProjectDescription(event.target.value)}
                fullWidth
                multiline
                minRows={4}
              />
              {props.projectType === 'change_request_discovery' ? (
                <TextField
                  label="Target Jira issue ID"
                  value={props.targetIssueId}
                  onChange={(event) => props.onChangeTargetIssueId(event.target.value)}
                  fullWidth
                />
              ) : null}
              <TextField
                label="Platform context"
                value={props.platformContext}
                onChange={(event) => props.onChangePlatformContext(event.target.value)}
                fullWidth
                multiline
                minRows={4}
              />
              <FormControl fullWidth>
                <InputLabel id="drawer-role-label">Primary interview role</InputLabel>
                <Select
                  labelId="drawer-role-label"
                  label="Primary interview role"
                  value={props.roleMode}
                  onChange={(event) => props.onChangeRoleMode(String(event.target.value))}
                >
                  {roleOptions.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {option.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                label="Interview guidance"
                value={props.notes}
                onChange={(event) => props.onChangeNotes(event.target.value)}
                fullWidth
                multiline
                minRows={4}
              />
              <Button variant="contained" onClick={props.onSaveProject}>
                Save Project
              </Button>
            </Stack>
          ) : null}
        </Box>
      </Drawer>
    </>
  )
}
