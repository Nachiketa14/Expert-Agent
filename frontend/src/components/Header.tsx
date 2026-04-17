import { Box, Button, Chip, Menu, MenuItem, Stack, Typography } from '@mui/material'
import { useState } from 'react'
import AccountCircleIcon from '@mui/icons-material/AccountCircle'
import LogoutIcon from '@mui/icons-material/Logout'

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
  const [userMenuAnchor, setUserMenuAnchor] = useState<null | HTMLElement>(null)
  const userMenuOpen = Boolean(userMenuAnchor)

  const handleUserMenuClick = (event: React.MouseEvent<HTMLElement>) => {
    setUserMenuAnchor(event.currentTarget)
  }

  const handleUserMenuClose = () => {
    setUserMenuAnchor(null)
  }

  const handleLogout = () => {
    handleUserMenuClose()
    onSignOut?.()
  }

  const showAuthControls = authEnabled || identityLabel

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
          <Stack direction="row" spacing={1.5} alignItems="center">
            <Button
              variant="contained"
              color="inherit"
              onClick={onOpenFeedback}
              sx={{ color: '#A32136' }}
            >
              Submit feedback
            </Button>
            
            {showAuthControls && identityLabel ? (
              <>
                <Chip
                  icon={<AccountCircleIcon sx={{ color: 'rgba(255,255,255,0.9) !important' }} />}
                  label={authLoading ? 'Connecting...' : identityLabel}
                  onClick={handleUserMenuClick}
                  sx={{
                    color: '#ffffff',
                    borderColor: 'rgba(255,255,255,0.4)',
                    backgroundColor: 'rgba(255,255,255,0.1)',
                    cursor: 'pointer',
                    '&:hover': {
                      backgroundColor: 'rgba(255,255,255,0.2)',
                    },
                    '& .MuiChip-label': {
                      fontWeight: 500,
                    },
                  }}
                  variant="outlined"
                />
                <Menu
                  anchorEl={userMenuAnchor}
                  open={userMenuOpen}
                  onClose={handleUserMenuClose}
                  anchorOrigin={{
                    vertical: 'bottom',
                    horizontal: 'right',
                  }}
                  transformOrigin={{
                    vertical: 'top',
                    horizontal: 'right',
                  }}
                  PaperProps={{
                    sx: {
                      mt: 1,
                      minWidth: 180,
                      boxShadow: '0 4px 20px rgba(0,0,0,0.15)',
                    },
                  }}
                >
                  <MenuItem disabled sx={{ opacity: 1 }}>
                    <Stack>
                      <Typography variant="body2" fontWeight={600}>
                        Signed in as
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ wordBreak: 'break-all' }}>
                        {identityLabel}
                      </Typography>
                    </Stack>
                  </MenuItem>
                  <MenuItem onClick={handleLogout} sx={{ color: '#A32136' }}>
                    <LogoutIcon sx={{ mr: 1, fontSize: 20 }} />
                    Sign out
                  </MenuItem>
                </Menu>
              </>
            ) : showAuthControls ? (
              <Button
                variant="contained"
                color="inherit"
                onClick={onSignIn}
                disabled={authLoading}
                sx={{ color: '#A32136' }}
              >
                Sign in
              </Button>
            ) : null}
          </Stack>
        </Box>
      </Box>
    </Box>
  )
}
