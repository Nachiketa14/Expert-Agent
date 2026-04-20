import MicIcon from '@mui/icons-material/Mic'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  FormHelperText,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useEffect, useRef } from 'react'

import { FieldExample } from '../help/FieldExample'
import { HelpPopover } from '../help/HelpPopover'
import { sentenceCase, type WorkspaceResponse } from '../../types'
import { auditLine, type WorkspacePanelProps } from './shared'

type SessionsTabProps = WorkspacePanelProps & {
  workspace: WorkspaceResponse
}

export default function SessionsTab(props: SessionsTabProps) {
  const responseComposerRef = useRef<HTMLDivElement | null>(null)
  const previousMessageSignatureRef = useRef('')
  const workspace = props.workspace
  const groupedSessions = {
    architect: workspace.sessions.filter((session) => session.session_type === 'architect_input'),
    async: workspace.sessions.filter((session) => session.interaction_mode === 'async' && session.session_type !== 'architect_input'),
    facilitated: workspace.sessions.filter((session) => session.interaction_mode === 'facilitated' && session.session_type !== 'architect_input'),
    transcript: workspace.sessions.filter((session) => session.interaction_mode !== 'async' && session.interaction_mode !== 'facilitated'),
  }
  const prdArtifacts = workspace.artifacts.filter((artifact) => artifact.artifact_type === 'prd')
  const messageSignature = props.selectedSessionDetail?.messages.map((message) => `${message.id}:${message.role}`).join('|') ?? ''

  useEffect(() => {
    const messages = props.selectedSessionDetail?.messages ?? []
    const previousSignature = previousMessageSignatureRef.current
    previousMessageSignatureRef.current = messageSignature
    if (!messages.length || !previousSignature || previousSignature === messageSignature) return
    const latestMessage = messages[messages.length - 1]
    if (latestMessage?.role !== 'assistant') return
    const target = responseComposerRef.current
    if (!target) return
    window.requestAnimationFrame(() => {
      target.scrollIntoView({ behavior: 'smooth', block: 'center' })
      const input = target.querySelector('textarea, input') as HTMLTextAreaElement | HTMLInputElement | null
      input?.focus({ preventScroll: true })
    })
  }, [messageSignature, props.selectedSessionDetail?.messages])

  return (
    <Card className="workspace-panel" elevation={0}>
      <CardContent>
        <Box className="list-detail-layout">
          <Box className="list-column">
            <Box className="section-actions">
              <HelpPopover
                title="Sessions"
                body="Sessions are where interviews, transcript capture, and structured follow-up happen. Use them to move discovery forward over time instead of relying on one-off conversations."
                bullets={[
                  'Async can run in the app over Web or through linked channels such as WhatsApp or Teams.',
                  'Facilitated keeps the PM in control of the live session flow.',
                  'Use the Summary field as a short working brief for the session, not as a transcript or full notes field.',
                  'Architect input sessions are the best place to push on constraints, dependencies, risks, and edge cases.',
                ]}
              />
              <Button variant="contained" onClick={props.onBeginNewSession}>New</Button>
              <Button variant="outlined" disabled={!props.selectedSessionId} onClick={props.onBeginEditSession}>Edit</Button>
              <Button color="error" variant="outlined" disabled={!props.selectedSessionId} onClick={props.onDeleteSelectedSession}>Delete</Button>
            </Box>
            {workspace.sessions.length === 0 ? <Alert severity="info">No sessions have been created yet.</Alert> : null}
            {([
              ['Architect Input', groupedSessions.architect],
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
                      <p className="panel-note">{session.session_type === 'architect_input' ? 'Architect input collection' : session.sme_name || 'No SME assigned'}</p>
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
                    <InputLabel id="session-type-label">Workflow</InputLabel>
                    <Select labelId="session-type-label" label="Workflow" value={props.newSessionType} onChange={(event) => props.onChangeNewSessionType(String(event.target.value))}>
                      <MenuItem value="discovery">Discovery session</MenuItem>
                      <MenuItem value="architect_input">Architect input session</MenuItem>
                    </Select>
                  </FormControl>
                  <FormControl fullWidth>
                    <InputLabel id="session-mode-label">Mode</InputLabel>
                    <Select labelId="session-mode-label" label="Mode" value={props.newSessionMode} onChange={(event) => props.onChangeNewSessionMode(String(event.target.value))}>
                      <MenuItem value="async">Async</MenuItem>
                      <MenuItem value="facilitated">Facilitated</MenuItem>
                      <MenuItem value="transcript_ingestion">Transcript ingestion</MenuItem>
                    </Select>
                  </FormControl>
                  <FormControl fullWidth>
                    <InputLabel id="session-channel-label">Channel</InputLabel>
                    <Select
                      labelId="session-channel-label"
                      label="Channel"
                      value={props.newSessionChannelType}
                      onChange={(event) => props.onChangeNewSessionChannelType(String(event.target.value))}
                    >
                      <MenuItem value="web">Web</MenuItem>
                      {props.newSessionMode === 'async' ? <MenuItem value="whatsapp">WhatsApp</MenuItem> : null}
                      {props.newSessionMode === 'async' ? <MenuItem value="teams">Teams</MenuItem> : null}
                    </Select>
                    <FormHelperText>
                      Web means the session happens inside the Expert Agent app. WhatsApp and Teams are async external-channel options.
                    </FormHelperText>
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
                {props.newSessionMode === 'async' && props.newSessionChannelType !== 'web' ? (
                  <Alert severity="info">
                    {props.newSessionChannelType === 'whatsapp'
                      ? 'Saving this session with WhatsApp selected sets it up for a WhatsApp invite after creation.'
                      : 'Saving this session with Teams selected sets it up for a Teams invite after creation.'}
                  </Alert>
                ) : null}
                {props.newSessionType === 'architect_input' ? (
                  <FormControl fullWidth>
                    <InputLabel id="session-prd-label">PRD pre-read</InputLabel>
                    <Select
                      labelId="session-prd-label"
                      label="PRD pre-read"
                      value={props.newSessionPreReadArtifactId === '' ? '' : String(props.newSessionPreReadArtifactId)}
                      onChange={(event) => props.onChangeNewSessionPreReadArtifactId(event.target.value ? Number(event.target.value) : '')}
                    >
                      <MenuItem value="">Latest PRD in workspace</MenuItem>
                      {prdArtifacts.map((artifact) => (
                        <MenuItem key={artifact.id} value={String(artifact.id)}>{artifact.title}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                ) : null}
                <TextField
                  label="Session date and time"
                  type="datetime-local"
                  value={props.newSessionTimestamp}
                  onChange={(event) => props.onChangeNewSessionTimestamp(event.target.value)}
                  InputLabelProps={{ shrink: true }}
                  fullWidth
                />
                <TextField label="Topic" value={props.newSessionTopic} onChange={(event) => props.onChangeNewSessionTopic(event.target.value)} fullWidth />
                <FieldExample
                  label="View session topic example"
                  example={props.newSessionType === 'architect_input'
                    ? `Architecture alignment for PRD handoff\nor\nArchitect input capture for junket controls`
                    : `Racetrack bets in live roulette play\nor\nJunket assignment controls for cage supervisors`}
                />
                <Stack direction="row" spacing={1} alignItems="flex-start">
                  <TextField
                    label="Summary"
                    helperText="Use 2-5 sentences on why this session exists, what it should clarify, and what outcome you want."
                    value={props.newSessionSummary}
                    onChange={(event) => props.onChangeNewSessionSummary(event.target.value)}
                    multiline
                    minRows={3}
                    fullWidth
                  />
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
                  const hasTeamsIdentity = Boolean(selectedProfile?.teams_chat_id || selectedProfile?.teams_user_id || selectedProfile?.teams_upn)
                  const hasTeamsProactiveIdentity = Boolean(selectedProfile?.teams_chat_id || selectedProfile?.teams_user_id)
                  const hasTeamsUpnOnly = Boolean(selectedProfile?.teams_upn) && !hasTeamsProactiveIdentity
                  const isAsync = props.selectedSessionDetail.interaction_mode === 'async'
                  const selectedChannel = props.selectedSessionDetail.channel_type ?? 'web'
                  const isWhatsAppBound = props.selectedSessionDetail.channel_type === 'whatsapp' && Boolean(props.selectedSessionDetail.channel_key)
                  const isTeamsBound = props.selectedSessionDetail.channel_type === 'teams' && Boolean(props.selectedSessionDetail.channel_key)
                  const teamsConfigured = props.serverTeamsAvailable
                  const canStartTeamsSession = teamsConfigured && hasTeamsProactiveIdentity
                  const hasAsyncConversationStarted = Boolean(props.selectedSessionDetail.async_started_at || props.selectedSessionDetail.messages.length > 0)
                  const showWhatsAppSetupWarning = isAsync && selectedChannel === 'whatsapp' && !isWhatsAppBound && !hasWhatsAppPhone
                  const showTeamsServerWarning = isAsync && selectedChannel === 'teams' && !isTeamsBound && !teamsConfigured
                  const showTeamsIdentityWarning = isAsync && selectedChannel === 'teams' && !isTeamsBound && !hasTeamsIdentity
                  const showTeamsLookupWarning = isAsync && selectedChannel === 'teams' && !isTeamsBound && hasTeamsUpnOnly
                  const showWebInterviewStart = !isAsync || selectedChannel === 'web'
                  const showWhatsAppInviteAction = isAsync && selectedChannel === 'whatsapp' && props.selectedSessionDetail.status !== 'completed'
                  const showTeamsInviteAction = isAsync && selectedChannel === 'teams' && props.selectedSessionDetail.status !== 'completed'
                  const showInAppResponseComposer = props.selectedSessionDetail.messages.length > 0 || showWebInterviewStart
                  return (
                    <>
                      <Typography variant="h4">{props.selectedSessionDetail.title}</Typography>
                      <Typography className="panel-note" sx={{ mb: 2 }}>
                        {sentenceCase(props.selectedSessionDetail.interaction_mode)} · {sentenceCase(props.selectedSessionDetail.status)}
                        {props.selectedSessionDetail.session_type ? ` · ${sentenceCase(props.selectedSessionDetail.session_type)}` : ''}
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
                              : isTeamsBound
                                ? 'Teams session'
                                : 'Web session'
                          }
                        />
                        {isTeamsBound ? <Chip size="small" variant="filled" color="success" label="Teams chat connected" /> : null}
                        {isWhatsAppBound ? <Chip size="small" variant="filled" color="success" label="WhatsApp connected" /> : null}
                        {!isTeamsBound && isAsync && teamsConfigured && hasTeamsProactiveIdentity ? <Chip size="small" variant="outlined" label="Teams available" /> : null}
                        {!isTeamsBound && isAsync && !teamsConfigured ? <Chip size="small" variant="outlined" color="warning" label="Teams unavailable" /> : null}
                        {!isTeamsBound && isAsync && hasTeamsUpnOnly ? <Chip size="small" variant="outlined" color="warning" label="Teams needs ID" /> : null}
                        {selectedProfile?.name ? <Chip size="small" variant="outlined" label={`SME · ${selectedProfile.name}`} /> : null}
                        {props.selectedSessionDetail.session_type === 'architect_input' ? <Chip size="small" variant="outlined" color="info" label="Structured architect input" /> : null}
                        {props.selectedSessionDetail.pre_read_artifact_title ? <Chip size="small" variant="outlined" label={`PRD pre-read · ${props.selectedSessionDetail.pre_read_artifact_title}`} /> : null}
                      </Stack>
                      <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: 'wrap' }}>
                        <Button variant="outlined" onClick={props.onBeginEditSession}>
                          Rename session
                        </Button>
                        {props.selectedSessionDetail.status === 'paused' ? (
                          <Button variant="outlined" onClick={props.onResumeSession} disabled={props.updatingSessionStatus}>
                            {props.updatingSessionStatus ? 'Resuming…' : 'Resume'}
                          </Button>
                        ) : (
                          <Button variant="outlined" onClick={props.onPauseSession} disabled={props.updatingSessionStatus}>
                            {props.updatingSessionStatus ? 'Pausing…' : 'Pause'}
                          </Button>
                        )}
                        {showWhatsAppInviteAction ? (
                          <Button
                            variant="outlined"
                            disabled={props.sendingWhatsAppInvite || !hasWhatsAppPhone}
                            onClick={props.onSendWhatsAppInvite}
                          >
                            {props.sendingWhatsAppInvite ? 'Sending invite…' : hasAsyncConversationStarted ? 'Resend WhatsApp invite' : 'Send WhatsApp invite'}
                          </Button>
                        ) : null}
                        {showTeamsInviteAction ? (
                          <Button
                            variant="outlined"
                            disabled={props.sendingTeamsInvite || !canStartTeamsSession}
                            onClick={props.onSendTeamsInvite}
                          >
                            {props.sendingTeamsInvite ? 'Starting Teams session…' : hasAsyncConversationStarted ? 'Restart Teams session' : 'Start Teams session'}
                          </Button>
                        ) : null}
                        <Button
                          variant="outlined"
                          disabled={props.selectedSessionDetail.messages.length === 0}
                          onClick={props.onExportSessionTranscript}
                        >
                          Export transcript
                        </Button>
                        <Button variant="text" onClick={props.onReturnToProjectList}>
                          Back to project list
                        </Button>
                      </Stack>
                      {showWhatsAppSetupWarning ? (
                        <Alert severity="info" sx={{ mb: 2 }}>
                          Add a WhatsApp phone number to the selected SME before sending an async WhatsApp invite.
                        </Alert>
                      ) : null}
                      {showTeamsServerWarning ? (
                        <Alert severity="warning" sx={{ mb: 2 }}>
                          Teams bot messaging is not configured on this server yet, so the interview agent cannot start a Teams session from the UI.
                        </Alert>
                      ) : null}
                      {showTeamsIdentityWarning ? (
                        <Alert severity="info" sx={{ mb: 2 }}>
                          Add the SME's Teams chat ID, Teams user ID, or Teams sign-in name before the interview agent can start a Teams session.
                        </Alert>
                      ) : null}
                      {showTeamsLookupWarning ? (
                        <Alert severity="warning" sx={{ mb: 2 }}>
                          This environment cannot proactively start a Teams session from sign-in name alone. Add the SME's Teams chat ID or Teams user ID, or configure Microsoft Graph lookup in the relay.
                        </Alert>
                      ) : null}
                      <Box className="session-messages">
                        {props.selectedSessionDetail.messages.length === 0 ? (
                          <Stack spacing={1.5}>
                            <Typography className="panel-note">No session messages captured yet.</Typography>
                            {showWebInterviewStart ? (
                              <Button variant="contained" onClick={props.onStartInterview} disabled={props.interviewingSession}>
                                {props.interviewingSession ? 'Starting…' : props.selectedSessionDetail.session_type === 'architect_input' ? 'Start architect input session' : 'Start Interview'}
                              </Button>
                            ) : selectedChannel === 'teams' ? (
                              <>
                                <Alert severity="info">
                                  Start this async session from Microsoft Teams so the opening message and first question land in the SME chat instead of the in-app web flow.
                                </Alert>
                                <Button
                                  variant="contained"
                                  disabled={props.sendingTeamsInvite || !canStartTeamsSession}
                                  onClick={props.onSendTeamsInvite}
                                >
                                  {props.sendingTeamsInvite ? 'Starting Teams session…' : hasAsyncConversationStarted ? 'Restart Teams session' : 'Start Teams session'}
                                </Button>
                              </>
                            ) : selectedChannel === 'whatsapp' ? (
                              <>
                                <Alert severity="info">
                                  Start this async session from WhatsApp so the opening message and first question go to the SME chat instead of the in-app web flow.
                                </Alert>
                                <Button
                                  variant="contained"
                                  disabled={props.sendingWhatsAppInvite || !hasWhatsAppPhone}
                                  onClick={props.onSendWhatsAppInvite}
                                >
                                  {props.sendingWhatsAppInvite ? 'Sending invite…' : hasAsyncConversationStarted ? 'Resend WhatsApp invite' : 'Send WhatsApp invite'}
                                </Button>
                              </>
                            ) : null}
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
                        <Stack spacing={1} sx={{ mt: 2 }} ref={responseComposerRef}>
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
                        <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ mt: 2 }} ref={responseComposerRef}>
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
                          <Button variant="text" onClick={props.onSkipInterviewQuestion} disabled={props.interviewingSession}>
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
