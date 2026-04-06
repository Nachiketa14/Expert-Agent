import { Box, Button, Chip, Stack, Typography } from '@mui/material'

import wdtsWhiteLogo from '../assets/wdts-white-logo.png'

type HeaderProps = {
  appVersion?: string
  authEnabled?: boolean
  authLoading?: boolean
  identityLabel?: string
  onOpenFeedback?: () => void
  onSignIn?: () => void
  onSignOut?: () => void
}

export function Header({ appVersion = '', authEnabled = false, authLoading = false, identityLabel = '', onOpenFeedback, onSignIn, onSignOut }: HeaderProps) {
  return (
    <Box
      component="header"
      sx={{
        width: '100%',
        backgroundColor: '#A32136',
        px: 3,
        py: 2,
        boxShadow: '0 10px 24px rgba(22, 22, 22, 0.18)',
      }}
    >
      <Box
        sx={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 2,
        }}
      >
        <Stack direction="row" spacing={2} alignItems="center">
          <Box
            component="img"
            src={wdtsWhiteLogo}
            alt="Company Logo"
            sx={{
              height: 72,
              width: 'auto',
              display: 'block',
            }}
          />

          <Box>
            <Typography
              variant="h4"
              component="h1"
              sx={{
                color: '#ffffff',
                fontWeight: 700,
                lineHeight: 1.05,
                letterSpacing: '-0.01em',
              }}
            >
              Expert Agent
            </Typography>
            <Typography
              variant="body2"
              sx={{
                color: 'rgba(255,255,255,0.9)',
                fontWeight: 500,
              }}
            >
              {appVersion ? `Discovery Workspace • v${appVersion}` : 'Discovery Workspace'}
            </Typography>
          </Box>
        </Stack>
        <Box sx={{ display: 'flex', justifyContent: 'flex-end', flex: '1 1 auto' }}>
          <Stack direction="row" spacing={1} alignItems="center">
            <Button
              variant="contained"
              color="inherit"
              onClick={onOpenFeedback}
              sx={{ color: '#A32136' }}
            >
              Submit feedback
            </Button>
            {authEnabled ? (
              <>
              {identityLabel ? (
                <Chip
                  label={authLoading ? 'Connecting to Microsoft Entra ID' : identityLabel}
                  color="default"
                  sx={{ color: '#ffffff', borderColor: 'rgba(255,255,255,0.32)' }}
                  variant="outlined"
                />
              ) : null}
              {identityLabel ? (
                <Button
                  variant="outlined"
                  color="inherit"
                  onClick={onSignOut}
                  sx={{
                    borderColor: 'rgba(255,255,255,0.5)',
                    color: '#ffffff',
                    '&:hover': {
                      borderColor: '#ffffff',
                      backgroundColor: 'rgba(255,255,255,0.08)',
                    },
                  }}
                >
                  Sign out
                </Button>
              ) : (
                <Button
                  variant="contained"
                  color="inherit"
                  onClick={onSignIn}
                  disabled={authLoading}
                  sx={{ color: '#A32136' }}
                >
                  Sign in
                </Button>
              )}
              </>
            ) : null}
          </Stack>
        </Box>
      </Box>
    </Box>
  )
}
