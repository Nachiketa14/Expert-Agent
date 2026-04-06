import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Collapse,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useState } from 'react'

import { HelpPopover } from '../help/HelpPopover'
import { getSmePersonaTemplate, smePersonaLibrary } from '../../personas'
import {
  customerOrganizationOptions,
  phoneCountryOptions,
  type WorkspaceResponse,
} from '../../types'
import { auditLine, type WorkspacePanelProps } from './shared'

type SmesTabProps = WorkspacePanelProps & {
  workspace: WorkspaceResponse
}

function DetailList({ label, items }: { label: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <Box className="text-block">
      <Typography className="metric-label">{label}</Typography>
      <Typography>{items.join(' · ')}</Typography>
    </Box>
  )
}

function normalizeUrl(value: string) {
  const trimmed = value.trim()
  if (!trimmed) return ''
  return /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`
}

export default function SmesTab(props: SmesTabProps) {
  const [personaDetailsOpen, setPersonaDetailsOpen] = useState(false)
  const [selectedPersonaDetailsOpen, setSelectedPersonaDetailsOpen] = useState(false)
  const workspace = props.workspace
  const selectedSme = workspace.smes.find((profile) => profile.id === props.selectedSmeId) ?? workspace.smes[0] ?? null
  const selectedPersona = getSmePersonaTemplate(props.smePersonaKey)
  const selectedSmePersona = getSmePersonaTemplate(selectedSme?.persona_key)

  return (
    <Card className="workspace-panel" elevation={0}>
      <CardContent>
        <Box className="list-detail-layout">
          <Box className="list-column">
            <Box className="section-actions">
              <HelpPopover
                title="SME personas"
                body="Personas give you reusable SME starting points so discovery stays grounded in the right domain and operating language."
                bullets={[
                  'Choose a persona when you want title, expertise, scope, and workflow guidance to start from a shared template.',
                  'Apply persona defaults copies template values into the editable SME fields below. If you do not apply them, the persona remains guidance only.',
                  'Project SMEs stay editable after the persona is applied, but the shared persona template is not edited from this screen.',
                ]}
              />
              <Button variant="contained" onClick={props.onBeginNewSme}>New</Button>
              <Button variant="outlined" disabled={!selectedSme} onClick={props.onBeginEditSme}>Edit</Button>
              <Button color="error" variant="outlined" disabled={!selectedSme} onClick={props.onDeleteSelectedSme}>Delete</Button>
            </Box>
            {workspace.smes.length === 0 ? (
              <Alert severity="info">No SMEs added to project.</Alert>
            ) : (
              <Box className="session-grid">
                {workspace.smes.map((profile) => {
                  const persona = getSmePersonaTemplate(profile.persona_key)
                  return (
                    <button
                      key={profile.id}
                      type="button"
                      className={`session-card session-card--selectable session-card--compact ${selectedSme?.id === profile.id ? 'is-selected' : ''}`}
                      onClick={() => props.onSelectSme(profile.id)}
                    >
                      <Stack spacing={1}>
                        <Box className="session-card__header">
                          <Stack direction="row" spacing={1} alignItems="center">
                            <strong>{profile.name}</strong>
                            {persona ? <Chip size="small" color="warning" variant="outlined" label={persona.name} /> : null}
                          </Stack>
                        </Box>
                        <span>{[profile.title, profile.organization].filter(Boolean).join(' · ') || 'No title or organization yet'}</span>
                      </Stack>
                    </button>
                  )
                })}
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
                <FormControl fullWidth>
                  <InputLabel id="sme-persona-label">Persona</InputLabel>
                  <Select
                    labelId="sme-persona-label"
                    label="Persona"
                    value={props.smePersonaKey}
                    onChange={(event) => props.onChangeSmePersonaKey(String(event.target.value))}
                  >
                    <MenuItem value="">Custom / none</MenuItem>
                    {smePersonaLibrary.map((persona) => (
                      <MenuItem key={persona.id} value={persona.id}>{persona.name}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
                {selectedPersona ? (
                  <Card variant="outlined" sx={{ backgroundColor: '#fff8f1', borderColor: '#f1c21b' }}>
                    <CardContent>
                      <Stack spacing={1.25}>
                        <Box className="session-card__header">
                          <strong>{selectedPersona.name}</strong>
                          <Stack direction="row" spacing={1}>
                            <Button size="small" variant="text" onClick={() => setPersonaDetailsOpen((current) => !current)}>
                              {personaDetailsOpen ? 'Collapse details' : 'Expand details'}
                            </Button>
                            <Button size="small" variant="outlined" onClick={props.onApplySmePersonaPreset}>Apply persona defaults</Button>
                          </Stack>
                        </Box>
                        <Typography className="panel-note">{selectedPersona.summary}</Typography>
                        <Typography className="panel-note">{[selectedPersona.domain, selectedPersona.applications.join(', ')].filter(Boolean).join(' · ')}</Typography>
                        <Alert severity="info">
                          Applying persona defaults copies the template into the editable SME fields below. If you do not apply them, the persona remains guidance only. Persona templates are shared and cannot be edited or saved from this screen.
                        </Alert>
                        <Collapse in={personaDetailsOpen}>
                          <Stack spacing={1.25}>
                            <DetailList label="Systems touched" items={selectedPersona.systems} />
                            <DetailList label="Workflows owned" items={selectedPersona.workflows} />
                            <DetailList label="Controls and approvals" items={selectedPersona.controls} />
                            <DetailList label="Common pain points" items={selectedPersona.painPoints ?? []} />
                            <DetailList label="Out of scope" items={selectedPersona.outOfScope} />
                          </Stack>
                        </Collapse>
                      </Stack>
                    </CardContent>
                  </Card>
                ) : null}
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
                <TextField label="LinkedIn URL" value={props.smeLinkedinUrl} onChange={(event) => props.onChangeSmeLinkedinUrl(event.target.value)} fullWidth />
                <FormControl fullWidth>
                  <InputLabel id="sme-country-label">Country</InputLabel>
                  <Select labelId="sme-country-label" label="Country" value={props.smePhoneCountry} onChange={(event) => props.onChangeSmePhoneCountry(String(event.target.value))}>
                    {phoneCountryOptions.map((option) => (
                      <MenuItem key={option.value} value={option.value}>{option.label}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <TextField label="WhatsApp phone" value={props.smeWhatsappPhone} onChange={(event) => props.onChangeSmeWhatsappPhone(event.target.value)} fullWidth />
                <TextField
                  label="Teams sign-in name"
                  helperText="Use the Microsoft 365 user sign-in name from your tenant, for example jane.doe@yourtenant.com."
                  value={props.smeTeamsUpn}
                  onChange={(event) => props.onChangeSmeTeamsUpn(event.target.value)}
                  fullWidth
                />
                <TextField label="Expertise" required value={props.smeExpertise} onChange={(event) => props.onChangeSmeExpertise(event.target.value)} multiline minRows={2} fullWidth />
                <TextField label="Project scope" value={props.smeScope} onChange={(event) => props.onChangeSmeScope(event.target.value)} multiline minRows={2} fullWidth />
                <TextField label="Notes" value={props.smeNotes} onChange={(event) => props.onChangeSmeNotes(event.target.value)} multiline minRows={3} fullWidth />
                <Button variant="contained" disabled={props.savingSme} onClick={props.onSaveProjectSme}>
                  {props.savingSme ? 'Saving…' : props.editingSmeId ? 'Save SME' : 'Add SME'}
                </Button>
              </Box>
            ) : selectedSme ? (
              <Stack spacing={1.25}>
                <Stack direction="row" spacing={1} alignItems="center" useFlexGap flexWrap="wrap">
                  <Typography variant="h4">{selectedSme.name}</Typography>
                  {selectedSmePersona ? <Chip size="small" color="warning" variant="outlined" label={selectedSmePersona.name} /> : null}
                </Stack>
                <Typography className="panel-note">{[selectedSme.title, selectedSme.organization].filter(Boolean).join(' · ')}</Typography>
                {selectedSmePersona ? (
                  <Card variant="outlined" sx={{ backgroundColor: '#fdf4f4' }}>
                    <CardContent>
                      <Stack spacing={1}>
                        <Box className="session-card__header">
                          <Typography variant="subtitle1">{selectedSmePersona.name}</Typography>
                          <Button size="small" variant="text" onClick={() => setSelectedPersonaDetailsOpen((current) => !current)}>
                            {selectedPersonaDetailsOpen ? 'Collapse details' : 'Expand details'}
                          </Button>
                        </Box>
                        <Typography className="panel-note">{selectedSmePersona.summary}</Typography>
                        <Collapse in={selectedPersonaDetailsOpen}>
                          <Stack spacing={1}>
                            <DetailList label="Systems touched" items={selectedSmePersona.systems} />
                            <DetailList label="Workflows owned" items={selectedSmePersona.workflows} />
                            <DetailList label="Controls and approvals" items={selectedSmePersona.controls} />
                            <DetailList label="Reporting and audit" items={selectedSmePersona.auditResponsibilities} />
                            <DetailList label="Preferred vocabulary" items={selectedSmePersona.vocabulary} />
                          </Stack>
                        </Collapse>
                      </Stack>
                    </CardContent>
                  </Card>
                ) : null}
                <Box className="summary-grid">
                  <Box className="metric-block">
                    <span className="metric-label">WhatsApp</span>
                    <Typography>{selectedSme.whatsapp_phone || 'Not provided'}</Typography>
                  </Box>
                  <Box className="metric-block">
                    <span className="metric-label">Teams</span>
                    <Typography>{selectedSme.teams_upn || 'Not provided'}</Typography>
                  </Box>
                  <Box className="metric-block">
                    <span className="metric-label">Persona</span>
                    <Typography>{selectedSmePersona?.name || 'Custom / none'}</Typography>
                  </Box>
                </Box>
                <Box className="text-block">
                  <Typography className="metric-label">LinkedIn</Typography>
                  {selectedSme.linkedin_url?.trim() ? (
                    <Typography component="a" href={normalizeUrl(selectedSme.linkedin_url)} target="_blank" rel="noreferrer" sx={{ color: '#0f62fe', textDecoration: 'none' }}>
                      {selectedSme.linkedin_url}
                    </Typography>
                  ) : (
                    <Typography>No LinkedIn URL added.</Typography>
                  )}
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
