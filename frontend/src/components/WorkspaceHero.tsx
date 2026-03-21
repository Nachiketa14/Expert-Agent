import AddCircleOutlineIcon from '@mui/icons-material/AddCircleOutline'
import ChatBubbleOutlineIcon from '@mui/icons-material/ChatBubbleOutline'
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined'
import HubOutlinedIcon from '@mui/icons-material/HubOutlined'
import { Button, Stack, Typography } from '@mui/material'

type WorkspaceHeroProps = {
  onCreateProject?: () => void
  onCreateSampleProject?: () => void
  onContinueDiscovery?: () => void
  onUpdateArtifacts?: () => void
  onReviewSessions?: () => void
}

export function WorkspaceHero({
  onCreateProject,
  onCreateSampleProject,
  onContinueDiscovery,
  onUpdateArtifacts,
  onReviewSessions,
}: WorkspaceHeroProps) {
  return (
    <section className="workspace-hero">
      <Typography className="eyebrow">Material 3 workspace</Typography>
      <Typography variant="h3" component="h1" gutterBottom>
        Use one workspace to set up projects, manage SME sessions, review knowledge, and update outputs as discovery evolves.
      </Typography>
      <Typography variant="body1" className="hero-copy">
        The interface is now running on a Material 3 stack with the same project workflow underneath: project setup,
        source capture, stateful sessions, structured knowledge, and PM-controlled outputs.
      </Typography>
      <Stack direction="row" spacing={1.5} useFlexGap flexWrap="wrap" className="hero-actions">
        <Button variant="contained" startIcon={<AddCircleOutlineIcon />} onClick={onCreateProject}>
          Create New Project
        </Button>
        <Button variant="outlined" startIcon={<HubOutlinedIcon />} onClick={onCreateSampleProject}>
          Load Sample Project
        </Button>
        <Button variant="outlined" startIcon={<ChatBubbleOutlineIcon />} onClick={onContinueDiscovery}>
          Continue Discovery
        </Button>
        <Button variant="text" startIcon={<DescriptionOutlinedIcon />} onClick={onUpdateArtifacts}>
          Update Artifacts
        </Button>
        <Button variant="text" onClick={onReviewSessions}>
          Review Sessions
        </Button>
      </Stack>
    </section>
  )
}
