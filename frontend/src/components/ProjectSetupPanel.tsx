import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import SaveOutlinedIcon from '@mui/icons-material/SaveOutlined'
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'

import { customerOrganizationOptions, projectTypeOptions, verticalOptions, type Project } from '../types'

type ProjectSetupPanelProps = {
  workspaceProjectName?: string
  hasWorkspace: boolean
  isCreatingProject: boolean
  projectName: string
  projectType: Project['project_type']
  projectDescription: string
  projectCreator: string
  projectCollaborators: string
  projectPlanId: string
  projectConfluencePageUrl: string
  platformContext: string
  projectOrganizations: string[]
  projectOrganizationOther: string
  projectVerticals: string[]
  projectDirty: boolean
  savingProject: boolean
  onStartNewProject: () => void
  onCancelCreate: () => void
  onExitEdit: () => void
  onChangeProjectName: (value: string) => void
  onChangeProjectType: (value: Project['project_type']) => void
  onChangeProjectDescription: (value: string) => void
  onChangeProjectCreator: (value: string) => void
  onChangeProjectCollaborators: (value: string) => void
  onChangeProjectPlanId: (value: string) => void
  onChangeProjectConfluencePageUrl: (value: string) => void
  onChangePlatformContext: (value: string) => void
  onChangeProjectOrganizations: (value: string[]) => void
  onChangeProjectOrganizationOther: (value: string) => void
  onChangeProjectVertical: (value: string) => void
  onSaveProject: () => void
  onDeleteProject: () => void
}

export function ProjectSetupPanel(props: ProjectSetupPanelProps) {
  const projectTitle = props.isCreatingProject ? 'Create new project' : props.workspaceProjectName || props.projectName || 'Edit project'
  const validOrganizationSet = new Set<string>(customerOrganizationOptions)
  const invalidOrganizations = props.projectOrganizations.filter((organization) => !validOrganizationSet.has(organization))

  function removeOrganization(organizationToRemove: string) {
    props.onChangeProjectOrganizations(props.projectOrganizations.filter((organization) => organization !== organizationToRemove))
  }

  return (
    <Box className="workspace-panel">
      <Box className="panel-heading">
        <Box>
          <Typography variant="h4">{projectTitle}</Typography>
          {props.isCreatingProject ? (
            <Typography className="panel-note">Set up the project summary, ownership, and linked references before you start sessions.</Typography>
          ) : null}
        </Box>
      </Box>

      <Card className="setup-card" elevation={0}>
        <CardContent className="setup-form">
          <Typography className="eyebrow">Project details</Typography>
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
          <TextField label="Project name" value={props.projectName} onChange={(event) => props.onChangeProjectName(event.target.value)} fullWidth />
          <TextField
            label="Summary"
            value={props.projectDescription}
            onChange={(event) => props.onChangeProjectDescription(event.target.value)}
            multiline
            minRows={4}
            fullWidth
          />
          <TextField label="Creator" value={props.projectCreator} onChange={(event) => props.onChangeProjectCreator(event.target.value)} fullWidth />
          <TextField
            label="Collaborators"
            value={props.projectCollaborators}
            onChange={(event) => props.onChangeProjectCollaborators(event.target.value)}
            placeholder="Comma-separated names"
            fullWidth
          />
          <TextField
            label={props.projectType === 'change_request_discovery' ? 'PLAN' : 'Plan ID or URL'}
            value={props.projectPlanId}
            onChange={(event) => props.onChangeProjectPlanId(event.target.value)}
            helperText={props.projectType === 'change_request_discovery' ? 'Use the Jira Product Discovery issue key or URL you want this project to publish to.' : undefined}
            fullWidth
          />
          {!props.isCreatingProject && props.projectType === 'full_discovery' ? (
            <TextField
              label="Confluence destination URL"
              value={props.projectConfluencePageUrl}
              onChange={(event) => props.onChangeProjectConfluencePageUrl(event.target.value)}
              helperText="Parent page or folder URL for creating the PRD page on first publish."
              fullWidth
            />
          ) : null}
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
            </Select>
          </FormControl>
          {props.projectOrganizations.length > 0 ? (
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
              {props.projectOrganizations.map((organization) => (
                <Chip
                  key={organization}
                  label={organization}
                  onDelete={() => removeOrganization(organization)}
                  color={invalidOrganizations.includes(organization) ? 'warning' : 'default'}
                  variant="outlined"
                />
              ))}
            </Stack>
          ) : null}
          {invalidOrganizations.length > 0 ? (
            <Typography className="panel-note">
              Remove outdated organization values before saving. Highlighted items are not valid Jira options.
            </Typography>
          ) : null}
          <FormControl fullWidth>
            <InputLabel id="setup-project-vertical-label">Vertical</InputLabel>
            <Select
              labelId="setup-project-vertical-label"
              label="Vertical"
              value={props.projectVerticals[0] ?? ''}
              onChange={(event) => props.onChangeProjectVertical(String(event.target.value))}
            >
              <MenuItem value="">No vertical selected</MenuItem>
              {verticalOptions.map((option) => (
                <MenuItem key={option} value={option}>
                  {option}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <TextField
            label="Business context and constraints"
            helperText="Use this for the operating context, business rules, or constraints the project should stay grounded in."
            value={props.platformContext}
            onChange={(event) => props.onChangePlatformContext(event.target.value)}
            multiline
            minRows={5}
            fullWidth
          />
          <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
            <Button
              variant="contained"
              startIcon={<SaveOutlinedIcon />}
              disabled={props.savingProject || !props.projectDirty || !props.projectName.trim()}
              onClick={props.onSaveProject}
            >
              {props.savingProject ? 'Saving…' : props.isCreatingProject ? 'Create project' : 'Save changes'}
            </Button>
            {props.isCreatingProject ? (
              <Button variant="outlined" onClick={props.onCancelCreate}>
                Cancel
              </Button>
            ) : (
              <>
                <Button variant="outlined" onClick={props.onExitEdit}>
                  Cancel
                </Button>
                <Button color="error" variant="outlined" startIcon={<DeleteOutlineIcon />} onClick={props.onDeleteProject}>
                  Delete project
                </Button>
              </>
            )}
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
