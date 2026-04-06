import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import SaveOutlinedIcon from '@mui/icons-material/SaveOutlined'
import {
  Alert,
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

import { FieldExample } from './help/FieldExample'
import { HelpPopover } from './help/HelpPopover'
import { customerOrganizationOptions, operatingAreaOptions, projectTypeOptions, verticalOptions, type Project } from '../types'
import { smePersonaLibrary } from '../personas'

type ProjectSetupPanelProps = {
  workspaceProjectName?: string
  hasWorkspace: boolean
  isCreatingProject: boolean
  projectName: string
  projectType: Project['project_type']
  projectJiraProjectKey: string
  projectDescription: string
  projectNovelFeatures: string
  projectPotentialLaterPhaseFeatures: string
  projectCreator: string
  projectCollaborators: string
  platformContext: string
  projectOrganizations: string[]
  projectOrganizationOther: string
  projectVerticals: string[]
  projectOperatingAreas: string[]
  projectAffectedPersonas: string[]
  primaryOperatingArea: string
  projectDirty: boolean
  savingProject: boolean
  onStartNewProject: () => void
  onCancelCreate: () => void
  onExitEdit: () => void
  onChangeProjectName: (value: string) => void
  onChangeProjectType: (value: Project['project_type']) => void
  onChangeProjectJiraProjectKey: (value: string) => void
  onChangeProjectDescription: (value: string) => void
  onChangeProjectNovelFeatures: (value: string) => void
  onChangeProjectPotentialLaterPhaseFeatures: (value: string) => void
  onChangeProjectCreator: (value: string) => void
  onChangeProjectCollaborators: (value: string) => void
  onChangePlatformContext: (value: string) => void
  onChangeProjectOrganizations: (value: string[]) => void
  onChangeProjectOrganizationOther: (value: string) => void
  onChangeProjectVertical: (value: string) => void
  onChangeProjectOperatingAreas: (value: string[]) => void
  onChangeProjectAffectedPersonas: (value: string[]) => void
  onChangePrimaryOperatingArea: (value: string) => void
  onSaveProject: () => void
  onDeleteProject: () => void
}

export function ProjectSetupPanel(props: ProjectSetupPanelProps) {
  const validOrganizationSet = new Set<string>(customerOrganizationOptions)
  const invalidOrganizations = props.projectOrganizations.filter((organization) => !validOrganizationSet.has(organization))

  function removeOrganization(organizationToRemove: string) {
    props.onChangeProjectOrganizations(props.projectOrganizations.filter((organization) => organization !== organizationToRemove))
  }

  function removeOperatingArea(areaToRemove: string) {
    props.onChangeProjectOperatingAreas(props.projectOperatingAreas.filter((area) => area !== areaToRemove))
  }

  function removeAffectedPersona(personaIdToRemove: string) {
    props.onChangeProjectAffectedPersonas(props.projectAffectedPersonas.filter((personaId) => personaId !== personaIdToRemove))
  }

  return (
    <Box className="workspace-panel">
      {props.isCreatingProject ? (
        <Box className="panel-heading">
          <Box>
            <Typography variant="h4">Create new project</Typography>
            <Typography className="panel-note">Set up the project summary, ownership, and linked references before you start sessions.</Typography>
          </Box>
        </Box>
      ) : null}

      <Card className="setup-card" elevation={0}>
        <CardContent className="setup-form">
          <Stack direction="row" spacing={0.75} alignItems="center">
            <Typography className="eyebrow">Project details</Typography>
            <HelpPopover
              title="Project setup"
              body="Use this screen to define the project identity, business framing, and operating context before you start discovery work."
              bullets={[
                'Project type changes what outputs and publish actions the app supports.',
                'Jira Project Key is used to generate the Jira hierarchy CSV for Initiative, Epic, and Story import.',
                'Summary should describe the change or problem, who it affects, and why it matters now, not the full solution design.',
                'Business context captures the platform assumptions, terminology, and constraints the agent should stay grounded in.',
                'Novel features should focus attention on the real delta, while later-phase features keep future ideas visible without expanding the current scope.',
              ]}
            />
          </Stack>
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
            label="Jira Project Key"
            helperText="Required for Jira hierarchy CSV generation. The export uses this key and placeholder Issue Id values for Jira import."
            value={props.projectJiraProjectKey}
            onChange={(event) => props.onChangeProjectJiraProjectKey(event.target.value.toUpperCase())}
            fullWidth
          />
          <TextField
            label="Summary"
            value={props.projectDescription}
            onChange={(event) => props.onChangeProjectDescription(event.target.value)}
            multiline
            minRows={4}
            fullWidth
          />
          <TextField
            label="Novel features"
            helperText="Call out what is genuinely new, unique, or non-standard in this project so the agent and reviewers can focus on the delta."
            value={props.projectNovelFeatures}
            onChange={(event) => props.onChangeProjectNovelFeatures(event.target.value)}
            multiline
            minRows={4}
            fullWidth
          />
          <TextField
            label="Potential Later Phase Features"
            helperText="Capture worthwhile future additions that are not part of the current phase so they are visible without polluting the core scope."
            value={props.projectPotentialLaterPhaseFeatures}
            onChange={(event) => props.onChangeProjectPotentialLaterPhaseFeatures(event.target.value)}
            multiline
            minRows={4}
            fullWidth
          />
          <FieldExample
            label="View summary example"
            example={`Add racetrack bets to Perfect Payout Roulette so operators can support neighbours, tiers, and voisins workflows without manual workaround handling in live play.`}
          />
          <FieldExample
            label="View novel features example"
            example={`Introduces racetrack bet handling directly in the live roulette workflow.\nRequires non-standard validation for neighbours, tiers, and voisins selections.\nNeeds operator-visible handling that matches existing table-game patterns without creating a separate flow.`}
          />
          <FieldExample
            label="View later phase example"
            example={`Add analytics for racetrack bet selection trends.\nSupport configurable property-level racetrack presets.\nConsider training aids or guided prompts for infrequent operators in a later release.`}
          />
          <TextField label="Creator" value={props.projectCreator} onChange={(event) => props.onChangeProjectCreator(event.target.value)} fullWidth />
          <TextField
            label="Collaborators"
            value={props.projectCollaborators}
            onChange={(event) => props.onChangeProjectCollaborators(event.target.value)}
            placeholder="Comma-separated names"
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
          <FormControl fullWidth>
            <InputLabel id="setup-project-operating-areas-label">Operating areas impacted</InputLabel>
            <Select
              labelId="setup-project-operating-areas-label"
              label="Operating areas impacted"
              multiple
              value={props.projectOperatingAreas}
              onChange={(event) => props.onChangeProjectOperatingAreas(event.target.value as string[])}
              renderValue={(selected) => (selected as string[]).join(', ')}
            >
              {operatingAreaOptions.map((option) => (
                <MenuItem key={option} value={option}>
                  {option}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          {props.projectOperatingAreas.length > 0 ? (
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
              {props.projectOperatingAreas.map((area) => (
                <Chip
                  key={area}
                  label={area === props.primaryOperatingArea ? `${area} · Primary` : area}
                  onDelete={() => removeOperatingArea(area)}
                  color={area === props.primaryOperatingArea ? 'primary' : 'default'}
                  variant="outlined"
                />
              ))}
            </Stack>
          ) : null}
          <FormControl fullWidth disabled={props.projectOperatingAreas.length === 0}>
            <InputLabel id="setup-project-primary-operating-area-label">Primary operating area</InputLabel>
            <Select
              labelId="setup-project-primary-operating-area-label"
              label="Primary operating area"
              value={props.primaryOperatingArea}
              onChange={(event) => props.onChangePrimaryOperatingArea(String(event.target.value))}
            >
              {props.projectOperatingAreas.map((area) => (
                <MenuItem key={area} value={area}>
                  {area}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <Stack direction="row" spacing={0.75} alignItems="center">
            <Typography className="eyebrow">Affected user personas</Typography>
            <HelpPopover
              title="Affected personas"
              body="Call out which user personas are directly affected so discovery, outputs, and review stay grounded in the right user groups."
              bullets={[
                'Choose the personas who will use, approve, monitor, or feel the impact of this change.',
                'Use this to keep the project scoped to real users instead of abstract stakeholders.',
                'If multiple personas are affected, include all meaningful roles rather than only the primary actor.',
              ]}
            />
          </Stack>
          <FormControl fullWidth>
            <InputLabel id="setup-project-affected-personas-label">Affected user personas</InputLabel>
            <Select
              labelId="setup-project-affected-personas-label"
              label="Affected user personas"
              multiple
              value={props.projectAffectedPersonas}
              onChange={(event) => props.onChangeProjectAffectedPersonas(event.target.value as string[])}
              renderValue={(selected) => (
                (selected as string[])
                  .map((personaId) => smePersonaLibrary.find((persona) => persona.id === personaId)?.name ?? personaId)
                  .join(', ')
              )}
            >
              {smePersonaLibrary.map((persona) => (
                <MenuItem key={persona.id} value={persona.id}>
                  {persona.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          {props.projectAffectedPersonas.length > 0 ? (
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
              {props.projectAffectedPersonas.map((personaId) => {
                const persona = smePersonaLibrary.find((entry) => entry.id === personaId)
                return (
                  <Chip
                    key={personaId}
                    label={persona?.name ?? personaId}
                    onDelete={() => removeAffectedPersona(personaId)}
                    variant="outlined"
                  />
                )
              })}
            </Stack>
          ) : null}
          <FieldExample
            label="View affected personas example"
            example={`Table Games Supervisor / Floor Supervisor\nPit Boss / Casino Manager\nCasino Analyst`}
          />
          <Alert severity="info">
            If IDs or terms differ across Perfect Pay, CMS, BI, or local operating language, the agent should flag those inconsistencies for SME review during discovery.
          </Alert>
          <TextField
            label="Business context and constraints"
            helperText="Use this for the operating context, business rules, or constraints the project should stay grounded in."
            value={props.platformContext}
            onChange={(event) => props.onChangePlatformContext(event.target.value)}
            multiline
            minRows={5}
            fullWidth
          />
          <FieldExample
            label="View business context example"
            example={`Stay aligned to current Perfect Payout Roulette operator workflow. Existing audit and reporting patterns remain unless explicitly changed. Focus discovery on the racetrack-bet delta, not a full redesign of roulette operations.`}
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
