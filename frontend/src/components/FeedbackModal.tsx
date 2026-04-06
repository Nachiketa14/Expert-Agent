import { useEffect, useMemo, useState } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormControlLabel, FormLabel, Link, Radio, RadioGroup, Stack, TextField, Typography } from '@mui/material'

type FeedbackType = 'Feedback or Observation' | 'Defect (test case fail)'

type FeedbackModalProps = {
  open: boolean
  actorName: string
  actorEmail?: string
  appVersion: string
  projectName?: string
  activeNavLabel: string
  onSubmit: (payload: { issueType: FeedbackType; summary: string; details: string }) => Promise<{ issue_url?: string; issue_key?: string }>
  onClose: () => void
}

function buildFeedbackDetails({
  details,
  projectName,
  activeNavLabel,
}: {
  details: string
  projectName?: string
  activeNavLabel: string
}) {
  const currentUrl = typeof window === 'undefined' ? '' : window.location.href
  const normalizedDetails = details.trim() || 'No additional details provided.'

  return [
    `Project: ${projectName || 'No project selected'}`,
    `Area in app: ${activeNavLabel}`,
    `URL: ${currentUrl || 'Unavailable'}`,
    '',
    'Details:',
    normalizedDetails,
  ].join('\n')
}

export function FeedbackModal({ open, actorName, actorEmail = '', projectName, activeNavLabel, onSubmit, onClose }: FeedbackModalProps) {
  const [issueType, setIssueType] = useState<FeedbackType>('Feedback or Observation')
  const [summary, setSummary] = useState('')
  const [details, setDetails] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [submitSuccess, setSubmitSuccess] = useState<{ issue_url?: string; issue_key?: string } | null>(null)

  const defaultSummary = useMemo(() => `${projectName || 'Expert Agent'} - ${issueType}`, [issueType, projectName])

  useEffect(() => {
    if (!open) return
    setIssueType('Feedback or Observation')
    setSummary(projectName ? `${projectName} - Feedback or Observation` : 'Expert Agent - Feedback or Observation')
    setDetails('')
    setSubmitting(false)
    setSubmitError('')
    setSubmitSuccess(null)
  }, [open, projectName])

  const generatedDetails = useMemo(
    () =>
      buildFeedbackDetails({
        details,
        projectName,
        activeNavLabel,
      }),
    [activeNavLabel, details, issueType, projectName, summary],
  )

  async function handleSubmit() {
    setSubmitting(true)
    setSubmitError('')
    try {
      const created = await onSubmit({
        issueType,
        summary: summary.trim() || defaultSummary,
        details: generatedDetails,
      })
      setSubmitSuccess(created)
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : 'Feedback submission failed.')
    } finally {
      setSubmitting(false)
    }
  }

  function handleClose() {
    setSubmitError('')
    onClose()
  }

  return (
    <Dialog open={open} onClose={handleClose} fullWidth maxWidth="md">
      <DialogTitle>Submit Feedback</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={3}>
          <Typography variant="body2" color="text.secondary">
            This submits the UAT issue directly into Jira Service Management using the required Expert Agent defaults.
          </Typography>

          <TextField label="Raise this request on behalf of" value={actorName || actorEmail || 'Unknown user'} fullWidth slotProps={{ input: { readOnly: true } }} />

          <FormControl>
            <FormLabel id="feedback-issue-type-label">This issue describes a</FormLabel>
            <RadioGroup
              aria-labelledby="feedback-issue-type-label"
              value={issueType}
              onChange={(event) => {
                const nextType = event.target.value as FeedbackType
                setIssueType(nextType)
                if (!summary.trim() || summary === defaultSummary) {
                  setSummary(`${projectName || 'Expert Agent'} - ${nextType}`)
                }
              }}
            >
              <FormControlLabel value="Feedback or Observation" control={<Radio />} label="Feedback or Observation" />
              <FormControlLabel value="Defect (test case fail)" control={<Radio />} label="Defect (test case fail)" />
            </RadioGroup>
          </FormControl>

          <TextField
            label="Summary"
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
            placeholder={defaultSummary}
            fullWidth
          />

          <TextField
            label="What happened?"
            value={details}
            onChange={(event) => setDetails(event.target.value)}
            multiline
            minRows={5}
            placeholder="Describe the observation, test failure, expected result, and any other helpful notes."
            fullWidth
          />

          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Description preview
            </Typography>
            <TextField value={generatedDetails} multiline minRows={12} fullWidth slotProps={{ input: { readOnly: true } }} />
          </Box>

          {submitSuccess ? (
            <Alert severity="success">
              Submitted to Jira{submitSuccess.issue_key ? ` as ${submitSuccess.issue_key}` : ''}.
              {submitSuccess.issue_url ? (
                <>
                  {' '}
                  <Link href={submitSuccess.issue_url} target="_blank" rel="noreferrer">
                    Open issue
                  </Link>
                </>
              ) : null}
            </Alert>
          ) : null}
          {submitError ? <Alert severity="error">{submitError}</Alert> : null}
        </Stack>
      </DialogContent>
      <DialogActions>
        {submitSuccess ? (
          <Button variant="contained" onClick={handleClose}>
            Close
          </Button>
        ) : (
          <>
            <Button onClick={handleClose}>Cancel</Button>
            <Button variant="contained" onClick={() => void handleSubmit()} disabled={submitting || !details.trim()}>
              {submitting ? 'Submitting…' : 'Submit to Jira'}
            </Button>
          </>
        )}
      </DialogActions>
    </Dialog>
  )
}
