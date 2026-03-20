import { Button } from '@carbon/react'
import { ChatLaunch, Document, IbmWatsonxAssistant } from '@carbon/icons-react'

export function WorkspaceHero() {
  return (
    <section className="workspace-hero">
      <p className="eyebrow">Structured but flexible discovery</p>
      <h1>Use one workspace to set up projects, manage SME sessions, review knowledge, and update outputs as discovery evolves.</h1>
      <p className="hero-copy">
        The interface follows the system specification more closely: a split-view PM workspace, session-aware discovery,
        persistent project knowledge, and outputs tied back to the current state of the knowledge model.
      </p>
      <div className="hero-actions">
        <Button renderIcon={ChatLaunch}>Continue Discovery</Button>
        <Button kind="tertiary" renderIcon={Document}>Update Artifacts</Button>
        <Button kind="ghost" renderIcon={IbmWatsonxAssistant}>Review Sessions</Button>
      </div>
    </section>
  )
}
