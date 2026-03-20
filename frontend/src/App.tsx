import { useEffect, useState } from 'react'
import {
  Button,
  Column,
  Content,
  FlexGrid,
  Header,
  HeaderName,
  InlineLoading,
  Select,
  SelectItem,
  StructuredListBody,
  StructuredListCell,
  StructuredListRow,
  StructuredListWrapper,
  Tab,
  TabList,
  TabPanel,
  TabPanels,
  Tabs,
  Tag,
  TextArea,
  TextInput,
  Theme,
  Tile,
} from '@carbon/react'
import {
  ChatLaunch,
  Document,
  IbmWatsonxAssistant,
  SettingsAdjust,
  UserAvatar,
} from '@carbon/icons-react'
import './App.css'

type HealthResponse = {
  status: string
}

type ConfigResponse = {
  manifest: {
    roles: string[]
    source_types: string[]
    templates: string[]
  }
}

type SMEProfile = {
  id: number
  name: string
  title: string
  team: string
  role_mode: string
  vertical: string
  expertise: string
  whatsapp_phone: string
}

type StatusState = 'red' | 'amber' | 'green'

const OPENAI_STORAGE_KEY = 'expert-agent-openai-api-key'
const TWILIO_SID_STORAGE_KEY = 'expert-agent-twilio-account-sid'
const TWILIO_TOKEN_STORAGE_KEY = 'expert-agent-twilio-auth-token'

const roleOptions = [
  { value: 'product', label: 'Product' },
  { value: 'game_designer', label: 'Game Designer' },
  { value: 'table_games', label: 'Table Games' },
  { value: 'cage_operations', label: 'Cage Operations' },
  { value: 'finance', label: 'Finance / Accounting' },
  { value: 'compliance', label: 'Compliance / Risk' },
  { value: 'marketing', label: 'Marketing / Player Experience' },
  { value: 'analytics', label: 'Analytics' },
  { value: 'architecture', label: 'Engineering / Architecture' },
  { value: 'qe', label: 'QE / Support' },
]

function statusTagType(status: StatusState) {
  if (status === 'green') return 'green'
  if (status === 'amber') return 'warm-gray'
  return 'red'
}

function App() {
  const [health, setHealth] = useState<string>('checking')
  const [roleCount, setRoleCount] = useState<number>(0)
  const [smeCount, setSmeCount] = useState<number>(0)
  const [profiles, setProfiles] = useState<SMEProfile[]>([])
  const [projectName, setProjectName] = useState('Progressive Application Refresh')
  const [topic, setTopic] = useState('Next iteration of the progressive application')
  const [roleMode, setRoleMode] = useState('game_designer')
  const [notes, setNotes] = useState(
    'Use casino-native language. Focus on operator flow, configuration rules, exceptions, dependencies, and what a live environment needs to run cleanly.',
  )
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [drawerPinned, setDrawerPinned] = useState(false)

  const [openAiKey, setOpenAiKey] = useState('')
  const [twilioSid, setTwilioSid] = useState('')
  const [twilioToken, setTwilioToken] = useState('')

  const [openAiStatus, setOpenAiStatus] = useState<{ state: StatusState; text: string }>({
    state: 'red',
    text: 'Not configured',
  })
  const [twilioStatus, setTwilioStatus] = useState<{ state: StatusState; text: string }>({
    state: 'red',
    text: 'Not configured',
  })

  useEffect(() => {
    const load = async () => {
      try {
        const [healthResponse, configResponse, smeResponse] = await Promise.all([
          fetch('/health'),
          fetch('/api/config'),
          fetch('/api/smes'),
        ])

        const healthData = (await healthResponse.json()) as HealthResponse
        const configData = (await configResponse.json()) as ConfigResponse
        const smeData = (await smeResponse.json()) as { profiles: SMEProfile[] }

        setHealth(healthData.status)
        setRoleCount(configData.manifest.roles.length)
        setProfiles(smeData.profiles)
        setSmeCount(smeData.profiles.length)
      } catch {
        setHealth('offline')
      }
    }

    setOpenAiKey(localStorage.getItem(OPENAI_STORAGE_KEY) ?? '')
    setTwilioSid(localStorage.getItem(TWILIO_SID_STORAGE_KEY) ?? '')
    setTwilioToken(localStorage.getItem(TWILIO_TOKEN_STORAGE_KEY) ?? '')

    void load()
  }, [])

  useEffect(() => {
    if (openAiKey) {
      setOpenAiStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
    }
  }, [openAiKey])

  useEffect(() => {
    if (twilioSid && twilioToken) {
      setTwilioStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      setTwilioStatus({ state: 'red', text: 'Not configured' })
    }
  }, [twilioSid, twilioToken])

  const saveOpenAi = () => {
    if (openAiKey.trim()) {
      localStorage.setItem(OPENAI_STORAGE_KEY, openAiKey.trim())
      setOpenAiStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      localStorage.removeItem(OPENAI_STORAGE_KEY)
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
    }
  }

  const saveTwilio = () => {
    if (twilioSid.trim() && twilioToken.trim()) {
      localStorage.setItem(TWILIO_SID_STORAGE_KEY, twilioSid.trim())
      localStorage.setItem(TWILIO_TOKEN_STORAGE_KEY, twilioToken.trim())
      setTwilioStatus({ state: 'amber', text: 'Configured, not tested' })
    } else {
      localStorage.removeItem(TWILIO_SID_STORAGE_KEY)
      localStorage.removeItem(TWILIO_TOKEN_STORAGE_KEY)
      setTwilioStatus({ state: 'red', text: 'Not configured' })
    }
  }

  const testOpenAi = async () => {
    if (!openAiKey.trim()) {
      setOpenAiStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setOpenAiStatus({ state: 'amber', text: 'Testing connection' })
    const response = await fetch('/api/test-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: openAiKey.trim() }),
    })
    const data = (await response.json()) as { detail?: string }
    if (response.ok) {
      setOpenAiStatus({ state: 'green', text: 'Connected' })
    } else {
      setOpenAiStatus({ state: 'red', text: data.detail ?? 'Connection failed' })
    }
  }

  const testTwilio = async () => {
    if (!twilioSid.trim() || !twilioToken.trim()) {
      setTwilioStatus({ state: 'red', text: 'Not configured' })
      return
    }
    setTwilioStatus({ state: 'amber', text: 'Testing connection' })
    const response = await fetch('/api/test-twilio', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        account_sid: twilioSid.trim(),
        auth_token: twilioToken.trim(),
      }),
    })
    const data = (await response.json()) as { detail?: string; message?: string }
    if (response.ok) {
      setTwilioStatus({ state: 'green', text: data.message ?? 'Connected' })
    } else {
      setTwilioStatus({ state: 'red', text: data.detail ?? 'Connection failed' })
    }
  }

  const closeDrawerIfNotPinned = () => {
    if (!drawerPinned) {
      setDrawerOpen(false)
    }
  }

  return (
    <Theme theme="g100">
      <div
        className="settings-hotspot"
        onMouseEnter={() => setDrawerOpen(true)}
        aria-hidden="true"
      />
      <div
        className={`settings-drawer ${drawerOpen ? 'is-open' : ''}`}
        onMouseEnter={() => setDrawerOpen(true)}
        onMouseLeave={closeDrawerIfNotPinned}
      >
        <div className="settings-drawer__header">
          <div className="settings-drawer__title">
            <SettingsAdjust size={20} />
            <span>Settings</span>
          </div>
          <Button
            kind={drawerPinned ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setDrawerPinned((current) => !current)}
          >
            {drawerPinned ? 'Pinned' : 'Pin'}
          </Button>
        </div>

        <Tabs>
          <TabList aria-label="Settings tabs" contained>
            <Tab>OpenAI</Tab>
            <Tab>Twilio</Tab>
            <Tab>Session</Tab>
          </TabList>
          <TabPanels>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(openAiStatus.state)}>{openAiStatus.text}</Tag>
                </div>
                <TextInput
                  id="drawer-openai-key"
                  labelText="Secret key"
                  type="password"
                  value={openAiKey}
                  onChange={(event) => setOpenAiKey(event.target.value)}
                />
                <div className="drawer-actions">
                  <Button size="sm" onClick={saveOpenAi}>
                    Save
                  </Button>
                  <Button size="sm" kind="secondary" onClick={testOpenAi}>
                    Test
                  </Button>
                </div>
                <a href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">
                  Create or manage OpenAI API keys
                </a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <div className="drawer-status">
                  <Tag type={statusTagType(twilioStatus.state)}>{twilioStatus.text}</Tag>
                </div>
                <TextInput
                  id="drawer-twilio-sid"
                  labelText="Account SID"
                  value={twilioSid}
                  onChange={(event) => setTwilioSid(event.target.value)}
                />
                <TextInput
                  id="drawer-twilio-token"
                  labelText="Auth token"
                  type="password"
                  value={twilioToken}
                  onChange={(event) => setTwilioToken(event.target.value)}
                />
                <div className="drawer-actions">
                  <Button size="sm" onClick={saveTwilio}>
                    Save
                  </Button>
                  <Button size="sm" kind="secondary" onClick={testTwilio}>
                    Test
                  </Button>
                </div>
                <a href="https://console.twilio.com/" target="_blank" rel="noreferrer">
                  Open Twilio Console
                </a>
              </div>
            </TabPanel>
            <TabPanel>
              <div className="drawer-panel">
                <TextInput
                  id="project-name"
                  labelText="Project"
                  value={projectName}
                  onChange={(event) => setProjectName(event.target.value)}
                />
                <TextInput
                  id="topic"
                  labelText="Topic"
                  value={topic}
                  onChange={(event) => setTopic(event.target.value)}
                />
                <Select
                  id="role-mode"
                  labelText="Primary interview role"
                  value={roleMode}
                  onChange={(event) => setRoleMode(event.target.value)}
                >
                  {roleOptions.map((option) => (
                    <SelectItem key={option.value} text={option.label} value={option.value} />
                  ))}
                </Select>
                <TextArea
                  id="notes"
                  labelText="Interview guidance"
                  rows={6}
                  value={notes}
                  onChange={(event) => setNotes(event.target.value)}
                />
              </div>
            </TabPanel>
          </TabPanels>
        </Tabs>
      </div>

      <Header aria-label="Expert Agent">
        <HeaderName href="#" prefix="WDTS">
          Expert Agent
        </HeaderName>
      </Header>
      <Content className="app-content">
        <section className="hero">
          <p className="eyebrow">AI-assisted product discovery</p>
          <h1>Carbon-powered workspace for SME interviews, project setup, and delivery-ready output.</h1>
          <p className="hero-copy">
            This frontend gives the FastAPI backend a proper design system foundation using IBM Carbon.
            Settings now live in a tabbed drawer on the right edge so the main workspace can stay focused on
            projects, SME intake, and interview orchestration.
          </p>
          <div className="hero-actions">
            <Button renderIcon={ChatLaunch}>Start Interview UI Buildout</Button>
            <Button kind="tertiary" renderIcon={Document}>
              Review Project Context
            </Button>
          </div>
        </section>

        <FlexGrid fullWidth className="dashboard-grid">
          <Column sm={4} md={8} lg={4}>
            <Tile className="status-tile">
              <span className="tile-kicker">Backend</span>
              <div className="status-row">
                <IbmWatsonxAssistant size={24} />
                <div>
                  <h3>API status</h3>
                  {health === 'checking' ? (
                    <InlineLoading description="Checking backend" status="active" />
                  ) : (
                    <Tag type={health === 'ok' ? 'green' : 'red'}>
                      {health === 'ok' ? 'Connected' : 'Offline'}
                    </Tag>
                  )}
                </div>
              </div>
            </Tile>
          </Column>
          <Column sm={4} md={8} lg={4}>
            <Tile className="status-tile">
              <span className="tile-kicker">Interview modes</span>
              <h3>{roleCount}</h3>
              <p>Role-aware interview tracks already available from the backend skill package.</p>
            </Tile>
          </Column>
          <Column sm={4} md={8} lg={4}>
            <Tile className="status-tile">
              <span className="tile-kicker">SME roster</span>
              <h3>{smeCount}</h3>
              <p>Stored subject matter expert profiles available for reuse and recommendation.</p>
            </Tile>
          </Column>
        </FlexGrid>

        <FlexGrid fullWidth className="workspace-grid">
          <Column sm={4} md={8} lg={7}>
            <Tile className="panel">
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">Project frame</p>
                  <h2>{projectName}</h2>
                </div>
                <Tag type="cool-gray">{roleOptions.find((role) => role.value === roleMode)?.label}</Tag>
              </div>
              <div className="field-stack">
                <div>
                  <p className="eyebrow">Topic</p>
                  <p>{topic}</p>
                </div>
                <div>
                  <p className="eyebrow">Guidance</p>
                  <p>{notes}</p>
                </div>
              </div>
            </Tile>
          </Column>

          <Column sm={4} md={8} lg={9}>
            <Tile className="panel">
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">SME roster</p>
                  <h2>Current profiles</h2>
                </div>
                <UserAvatar size={20} />
              </div>
              <StructuredListWrapper aria-label="SME roster">
                <StructuredListBody>
                  {profiles.length === 0 ? (
                    <StructuredListRow>
                      <StructuredListCell>
                        No SME profiles yet. Use the backend SME intake flow to start building the roster.
                      </StructuredListCell>
                    </StructuredListRow>
                  ) : (
                    profiles.slice(0, 6).map((profile) => (
                      <StructuredListRow key={profile.id}>
                        <StructuredListCell>
                          <div className="roster-entry">
                            <strong>{profile.name}</strong>
                            <span>
                              {profile.title || profile.role_mode}
                              {profile.vertical ? ` · ${profile.vertical}` : ''}
                            </span>
                            <span>{profile.expertise || profile.whatsapp_phone}</span>
                          </div>
                        </StructuredListCell>
                      </StructuredListRow>
                    ))
                  )}
                </StructuredListBody>
              </StructuredListWrapper>
            </Tile>
          </Column>
        </FlexGrid>
      </Content>
    </Theme>
  )
}

export default App
