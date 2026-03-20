import { Button, Select, SelectItem, Tab, TabList, TabPanel, TabPanels, Tabs, Tag, TextArea, TextInput } from '@carbon/react'
import { SettingsAdjust } from '@carbon/icons-react'

import { projectTypeOptions, roleOptions, statusTagType, type Project, type StatusState } from '../types'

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
  openAiStatus: ServiceStatus
  twilioStatus: ServiceStatus
  projects: Project[]
  selectedProjectId: number | null
  projectName: string
  projectType: Project['project_type']
  projectDescription: string
  targetIssueId: string
  platformContext: string
  roleMode: string
  notes: string
  onChangeOpenAiKey: (value: string) => void
  onChangeTwilioSid: (value: string) => void
  onChangeTwilioToken: (value: string) => void
  onSelectProject: (projectId: number) => void
  onChangeProjectName: (value: string) => void
  onChangeProjectType: (value: string) => void
  onChangeProjectDescription: (value: string) => void
  onChangeTargetIssueId: (value: string) => void
  onChangePlatformContext: (value: string) => void
  onChangeRoleMode: (value: string) => void
  onChangeNotes: (value: string) => void
  onSaveOpenAi: () => void
  onTestOpenAi: () => void
  onSaveTwilio: () => void
  onTestTwilio: () => void
  onSaveProject: () => void
}

export function SettingsDrawer(props: SettingsDrawerProps) {
  return (
    <>
      <div className="settings-hotspot" onMouseEnter={props.onOpen} aria-hidden="true" />
      <div
        className={`settings-drawer ${props.drawerOpen ? 'is-open' : ''}`}
        onMouseEnter={props.onOpen}
        onMouseLeave={props.onCloseIfNotPinned}
      >
        <div className="settings-drawer__header">
          <div className="settings-drawer__title">
            <SettingsAdjust size={20} />
            <span>Settings</span>
          </div>
          <Button kind={props.drawerPinned ? 'primary' : 'ghost'} size="sm" onClick={props.onTogglePinned}>
            {props.drawerPinned ? 'Pinned' : 'Pin'}
          </Button>
        </div>
        <Tabs>
          <TabList aria-label="Settings tabs" contained>
            <Tab>OpenAI</Tab>
            <Tab>Twilio</Tab>
            <Tab>Project</Tab>
          </TabList>
          <TabPanels>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(props.openAiStatus.state)}>{props.openAiStatus.text}</Tag>
                </div>
                <TextInput id="drawer-openai-key" labelText="Secret key" type="password" value={props.openAiKey} onChange={(e) => props.onChangeOpenAiKey(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={props.onSaveOpenAi}>Save</Button>
                  <Button size="sm" kind="secondary" onClick={props.onTestOpenAi}>Test</Button>
                </div>
                <a href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">Create or manage OpenAI API keys</a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(props.twilioStatus.state)}>{props.twilioStatus.text}</Tag>
                </div>
                <TextInput id="drawer-twilio-sid" labelText="Account SID" value={props.twilioSid} onChange={(e) => props.onChangeTwilioSid(e.target.value)} />
                <TextInput id="drawer-twilio-token" labelText="Auth token" type="password" value={props.twilioToken} onChange={(e) => props.onChangeTwilioToken(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={props.onSaveTwilio}>Save</Button>
                  <Button size="sm" kind="secondary" onClick={props.onTestTwilio}>Test</Button>
                </div>
                <a href="https://console.twilio.com/" target="_blank" rel="noreferrer">Open Twilio Console</a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <Select
                  id="project-selector"
                  labelText="Current project"
                  value={props.selectedProjectId === null ? '' : String(props.selectedProjectId)}
                  onChange={(e) => {
                    const value = Number(e.target.value)
                    if (value) props.onSelectProject(value)
                  }}
                >
                  <SelectItem text="Select a project" value="" />
                  {props.projects.map((project) => (
                    <SelectItem key={project.id} text={project.name} value={String(project.id)} />
                  ))}
                </Select>
                <TextInput id="project-name" labelText="Project name" value={props.projectName} onChange={(e) => props.onChangeProjectName(e.target.value)} />
                <Select id="project-type" labelText="Project type" value={props.projectType} onChange={(e) => props.onChangeProjectType(e.target.value)}>
                  {projectTypeOptions.map((option) => <SelectItem key={option.value} text={option.label} value={option.value} />)}
                </Select>
                <TextArea id="project-description" labelText="Discovery scope" rows={4} value={props.projectDescription} onChange={(e) => props.onChangeProjectDescription(e.target.value)} />
                {props.projectType === 'change_request_discovery' ? (
                  <TextInput id="target-issue-id" labelText="Target Jira issue ID" value={props.targetIssueId} onChange={(e) => props.onChangeTargetIssueId(e.target.value)} />
                ) : null}
                <TextArea id="platform-context" labelText="Platform context" rows={5} value={props.platformContext} onChange={(e) => props.onChangePlatformContext(e.target.value)} />
                <Select id="role-mode" labelText="Primary interview role" value={props.roleMode} onChange={(e) => props.onChangeRoleMode(e.target.value)}>
                  {roleOptions.map((option) => <SelectItem key={option.value} text={option.label} value={option.value} />)}
                </Select>
                <TextArea id="notes" labelText="Interview guidance" rows={5} value={props.notes} onChange={(e) => props.onChangeNotes(e.target.value)} />
                <div className="drawer-actions">
                  <Button size="sm" onClick={props.onSaveProject}>Save Project</Button>
                </div>
              </div>
            </TabPanel>
          </TabPanels>
        </Tabs>
      </div>
    </>
  )
}
