import { Box, Stack, Typography } from '@mui/material'

import wdtsWhiteLogo from '../assets/wdts-white-logo.png'

export function Header() {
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
      <Stack
        direction="row"
        spacing={2}
        alignItems="center"
        sx={{
          maxWidth: '80rem',
          mx: 'auto',
        }}
      >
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
            Discovery Workspace
          </Typography>
        </Box>
      </Stack>
    </Box>
  )
}
