import AddIcon from '@mui/icons-material/Add'
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import SaveOutlinedIcon from '@mui/icons-material/SaveOutlined'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import {
  Box,
  Button,
  Card,
  CardContent,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'

import {
  customerOrganizationOptions,
  phoneCountryOptions,
  projectTypeLabel,
  projectTypeOptions,
  roleOptions,
  sentenceCase,
  verticalOptions,
  type Project,
  type SMEProfile,
} from '../types'

type ProjectSetupPanelProps = {
  workspaceProjectName?: string
  hasWorkspace: boolean
  isCreatingProject: boolean
  projectName: string
  projectType: Project['project_type']
  projectDescription: string
  targetIssueId: string
  platformContext: string
  projectOrganizations: string[]
  projectOrganizationOther: string
  projectVerticals: string[]
  savingProject: boolean
  savingSme: boolean
  projectSmes: SMEProfile[]
  smeName: string
  smePhoneCountry: string
  smeWhatsappPhone: string
  smeEmail: string
  smeLinkedinContent: string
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
  onStartNewProject: () => void
  onChangeProjectName: (value: string) => void
  onChangeProjectType: (value: Project['project_type']) => void
  onChangeProjectDescription: (value: string) => void
  onChangeTargetIssueId: (value: string) => void
  onChangePlatformContext: (value: string) => void
  onChangeProjectOrganizations: (value: string[]) => void
  onChangeProjectOrganizationOther: (value: string) => void
  onChangeProjectVerticals: (value: string[]) => void
  onSaveProject: () => void
  onDeleteProject: () => void
  onChangeSmeName: (value: string) => void
  onChangeSmePhoneCountry: (value: string) => void
  onChangeSmeWhatsappPhone: (value: string) => void
  onChangeSmeEmail: (value: string) => void
  onChangeSmeLinkedinContent: (value: string) => void
  onUploadSmeLinkedinContent: (file: File | null) => void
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
}

export function ProjectSetupPanel(props: ProjectSetupPanelProps) {
  const projectTitle = props.hasWorkspace && !props.isCreatingProject ? 'Project setup and intake' : 'Create a new project'
  const organizationReady =
    props.smeOrganizationChoice !== '__other__' ? Boolean(props.smeOrganizationChoice) : Boolean(props.smeOrganization.trim())
  const verticalReady =
    props.smeVerticalChoice !== '__other__' ? Boolean(props.smeVerticalChoice) : Boolean(props.smeVertical.trim())
  const canSaveSme =
    props.hasWorkspace &&
    !props.savingSme &&
    Boolean(props.smeName.trim()) &&
    organizationReady &&
    Boolean(props.smeEmail.trim()) &&
    verticalReady &&
    Boolean(props.smeExpertise.trim())

  return (
    <Box className="workspace-panel">
      <Box className="panel-heading">
        <Box>
          <Typography className="eyebrow">Project setup</Typography>
          <Typography variant="h4">{projectTitle}</Typography>
        </Box>
        <Button variant="outlined" startIcon={<AddIcon />} onClick={props.onStartNewProject}>
          Create new project
        </Button>
      </Box>

      <Box className="setup-grid">
        <Card className="setup-card" elevation={0}>
          <CardContent className="setup-form">
            <Typography className="eyebrow">Project information</Typography>
            <Typography variant="body2" className="panel-note">
              Start here. Define the project, save it, then add SMEs and their scoped context directly below.
            </Typography>
            {props.hasWorkspace && !props.isCreatingProject && props.workspaceProjectName ? (
              <Typography variant="body2" className="panel-note">
                Currently editing: {props.workspaceProjectName}
              </Typography>
            ) : null}
            <TextField
              label="Project name"
              value={props.projectName}
              onChange={(event) => props.onChangeProjectName(event.target.value)}
              fullWidth
            />
            <FormControl fullWidth>
              <InputLabel id="setup-project-type-label">Project type</InputLabel>
              <Select
                labelId="setup-project-type-label"
                label="Project type"
                value={props.projectType}
                onChange={(event) => props.onChangeProjectType(event.target.value as Project['project_type'])}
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
              multiline
              minRows={4}
              fullWidth
            />
            <FormControl fullWidth>
              <InputLabel id="setup-project-organizations-label">Organizations</InputLabel>
              <Select
                labelId="setup-project-organizations-label"
                label="Organizations"
                multiple
                value={props.projectOrganizations}
                onChange={(event) => props.onChangeProjectOrganizations(event.target.value as string[])}
                renderValue={(selected) => (selected as string[]).join(', ')}
              >
                {customerOrganizationOptions.map((option) => (
                  <MenuItem key={option} value={option}>
                    {option}
                  </MenuItem>
                ))}
                <MenuItem value="Other">Other</MenuItem>
              </Select>
            </FormControl>
            {props.projectOrganizations.includes('Other') ? (
              <TextField
                label="Other organizations"
                value={props.projectOrganizationOther}
                onChange={(event) => props.onChangeProjectOrganizationOther(event.target.value)}
                placeholder="Comma-separated organizations"
                fullWidth
              />
            ) : null}
            <FormControl fullWidth>
              <InputLabel id="setup-project-verticals-label">Project verticals</InputLabel>
              <Select
                labelId="setup-project-verticals-label"
                label="Project verticals"
                multiple
                value={props.projectVerticals}
                onChange={(event) => props.onChangeProjectVerticals(event.target.value as string[])}
                renderValue={(selected) => (selected as string[]).join(', ')}
              >
                {verticalOptions.map((option) => (
                  <MenuItem key={option} value={option}>
                    {option}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            {props.projectType === 'change_request_discovery' ? (
              <TextField
                label="Target Jira issue ID"
                value={props.targetIssueId}
                onChange={(event) => props.onChangeTargetIssueId(event.target.value)}
                fullWidth
              />
            ) : null}
            <TextField
              label="Platform or business context"
              value={props.platformContext}
              onChange={(event) => props.onChangePlatformContext(event.target.value)}
              multiline
              minRows={5}
              fullWidth
            />
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
              <Button variant="contained" startIcon={<SaveOutlinedIcon />} disabled={props.savingProject} onClick={props.onSaveProject}>
                {props.savingProject ? 'Saving…' : props.hasWorkspace && !props.isCreatingProject ? 'Save project' : 'Create project'}
              </Button>
              {props.hasWorkspace && !props.isCreatingProject ? (
                <Button color="error" variant="outlined" startIcon={<DeleteOutlineIcon />} onClick={props.onDeleteProject}>
                  Delete project
                </Button>
              ) : null}
            </Stack>
          </CardContent>
        </Card>

        <Card className="setup-card" elevation={0}>
          <CardContent className="setup-form">
            <Typography className="eyebrow">Project SMEs</Typography>
            <Typography variant="body2" className="panel-note">
              Add SMEs with the full profile data you want the system to use when it interviews them and routes discovery.
            </Typography>
            <Typography variant="body2" className="panel-note">
              Required: name, organization, email, vertical, and expertise.
            </Typography>
            {!props.hasWorkspace && props.isCreatingProject ? (
              <Typography variant="body2" className="panel-note">
                Save the project first, then add SMEs associated to it.
              </Typography>
            ) : null}
            <Typography variant="subtitle2">Required profile</Typography>
            <TextField
              label="SME name"
              required
              value={props.smeName}
              onChange={(event) => props.onChangeSmeName(event.target.value)}
              fullWidth
            />
            <FormControl fullWidth required>
              <InputLabel id="setup-sme-organization-label">Organization</InputLabel>
              <Select
                labelId="setup-sme-organization-label"
                label="Organization"
                value={props.smeOrganizationChoice}
                onChange={(event) => props.onChangeSmeOrganizationChoice(String(event.target.value))}
              >
                {customerOrganizationOptions.map((option) => (
                  <MenuItem key={option} value={option}>
                    {option}
                  </MenuItem>
                ))}
                <MenuItem value="__other__">Other</MenuItem>
              </Select>
            </FormControl>
            {props.smeOrganizationChoice === '__other__' ? (
              <TextField
                label="New organization name"
                required
                value={props.smeOrganization}
                onChange={(event) => props.onChangeSmeOrganization(event.target.value)}
                fullWidth
              />
            ) : null}
            <TextField
              label="Email"
              required
              type="email"
              value={props.smeEmail}
              onChange={(event) => props.onChangeSmeEmail(event.target.value)}
              placeholder="name@example.com"
              fullWidth
            />
            <FormControl fullWidth required>
              <InputLabel id="setup-sme-vertical-label">Vertical</InputLabel>
              <Select
                labelId="setup-sme-vertical-label"
                label="Vertical"
                value={props.smeVerticalChoice}
                onChange={(event) => props.onChangeSmeVerticalChoice(String(event.target.value))}
              >
                {verticalOptions.map((option) => (
                  <MenuItem key={option} value={option}>
                    {option}
                  </MenuItem>
                ))}
                <MenuItem value="__other__">Other</MenuItem>
              </Select>
            </FormControl>
            {props.smeVerticalChoice === '__other__' ? (
              <TextField
                label="Other vertical"
                required
                value={props.smeVertical}
                onChange={(event) => props.onChangeSmeVertical(event.target.value)}
                fullWidth
              />
            ) : null}
            <TextField
              label="Expertise"
              required
              value={props.smeExpertise}
              onChange={(event) => props.onChangeSmeExpertise(event.target.value)}
              multiline
              minRows={2}
              fullWidth
            />

            <Typography variant="subtitle2" sx={{ pt: 0.5 }}>
              Contact and role context
            </Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
              <FormControl fullWidth>
                <InputLabel id="setup-sme-country-label">WhatsApp country</InputLabel>
                <Select
                  labelId="setup-sme-country-label"
                  label="WhatsApp country"
                  value={props.smePhoneCountry}
                  onChange={(event) => props.onChangeSmePhoneCountry(String(event.target.value))}
                >
                  {phoneCountryOptions.map((option) => (
                    <MenuItem key={option.value} value={option.value}>
                      {option.label} ({option.dialCode})
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                label="WhatsApp phone"
                value={props.smeWhatsappPhone}
                onChange={(event) => props.onChangeSmeWhatsappPhone(event.target.value)}
                placeholder={props.smePhoneCountry === 'us' || props.smePhoneCountry === 'ca' ? '(555) 123-4567' : '+44 770 090 0123'}
                fullWidth
              />
            </Stack>
            <TextField label="Title" value={props.smeTitle} onChange={(event) => props.onChangeSmeTitle(event.target.value)} fullWidth />
            <TextField
              label="LinkedIn content"
              value={props.smeLinkedinContent}
              onChange={(event) => props.onChangeSmeLinkedinContent(event.target.value)}
              multiline
              minRows={4}
              fullWidth
            />
            <Button component="label" variant="outlined" startIcon={<UploadFileOutlinedIcon />}>
              Upload LinkedIn content
              <input hidden type="file" onChange={(event) => props.onUploadSmeLinkedinContent(event.target.files?.[0] ?? null)} />
            </Button>
            <TextField label="Team" value={props.smeTeam} onChange={(event) => props.onChangeSmeTeam(event.target.value)} fullWidth />
            <FormControl fullWidth>
              <InputLabel id="setup-sme-role-label">Role</InputLabel>
              <Select
                labelId="setup-sme-role-label"
                label="Role"
                value={props.smeRoleMode}
                onChange={(event) => props.onChangeSmeRoleMode(String(event.target.value))}
              >
                {roleOptions.map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    {option.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Typography variant="subtitle2" sx={{ pt: 0.5 }}>
              Discovery guidance
            </Typography>
            <TextField
              label="Project scope for this SME"
              value={props.smeScope}
              onChange={(event) => props.onChangeSmeScope(event.target.value)}
              multiline
              minRows={2}
              fullWidth
            />
            <TextField
              label="Notes"
              value={props.smeNotes}
              onChange={(event) => props.onChangeSmeNotes(event.target.value)}
              multiline
              minRows={2}
              fullWidth
            />
            <Button variant="contained" disabled={!canSaveSme} onClick={props.onSaveProjectSme}>
              {props.savingSme ? 'Saving…' : 'Add SME to project'}
            </Button>

            <Box className="project-sme-roster">
              {props.projectSmes.length === 0 ? (
                <Typography variant="body2" className="panel-note">
                  No SMEs have been attached to this project yet.
                </Typography>
              ) : (
                props.projectSmes.map((profile) => (
                  <Card key={profile.id} className="session-card" elevation={0}>
                    <CardContent>
                      <Box className="session-card__header">
                        <strong>{profile.name}</strong>
                        <span>{projectTypeLabel(props.projectType)}</span>
                      </Box>
                      <Typography variant="body2">
                        {profile.title || sentenceCase(profile.role_mode)}
                        {profile.organization ? ` · ${profile.organization}` : ''}
                        {profile.team ? ` · ${profile.team}` : ''}
                        {profile.vertical ? ` · ${profile.vertical}` : ''}
                      </Typography>
                      {profile.email ? <Typography variant="body2">Email: {profile.email}</Typography> : null}
                      {profile.scope ? <Typography variant="body2">Scope: {profile.scope}</Typography> : null}
                      {profile.expertise ? <Typography variant="body2">Expertise: {profile.expertise}</Typography> : null}
                      {profile.linkedin_content ? <Typography variant="body2">LinkedIn content: {profile.linkedin_content}</Typography> : null}
                      {profile.whatsapp_phone ? <Typography variant="body2">WhatsApp: {profile.whatsapp_phone}</Typography> : null}
                      {profile.notes ? <Typography variant="body2" className="panel-note">{profile.notes}</Typography> : null}
                    </CardContent>
                  </Card>
                ))
              )}
            </Box>
          </CardContent>
        </Card>
      </Box>
    </Box>
  )
}
