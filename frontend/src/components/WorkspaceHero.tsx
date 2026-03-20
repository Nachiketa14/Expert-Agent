import { Button } from '@carbon/react'
import { ChatLaunch, Document, IbmWatsonxAssistant } from '@carbon/icons-react'

type WorkspaceHeroProps = {
  onContinueDiscovery?: () => void
  onUpdateArtifacts?: () => void
  onReviewSessions?: () => void
}

export function WorkspaceHero({ onContinueDiscovery, onUpdateArtifacts, onReviewSessions }: WorkspaceHeroProps) {
  return (
    <section className="workspace-hero">
      <p className="eyebrow">Structured but flexible discovery</p>
      <h1>Use one workspace to set up projects, manage SME sessions, review knowledge, and update outputs as discovery evolves.</h1>
      <p className="hero-copy">
        The interface follows the system specification more closely: a split-view PM workspace, session-aware discovery,
        persistent project knowledge, and outputs tied back to the current state of the knowledge model.
      </p>
      <div className="hero-actions">
        <Button renderIcon={ChatLaunch} onClick={onContinueDiscovery}>Continue Discovery</Button>
        <Button kind="tertiary" renderIcon={Document} onClick={onUpdateArtifacts}>Update Artifacts</Button>
        <Button kind="ghost" renderIcon={IbmWatsonxAssistant} onClick={onReviewSessions}>Review Sessions</Button>
      </div>
    </section>
  )
}
