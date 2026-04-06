import HelpOutlineIcon from '@mui/icons-material/HelpOutline'
import {
  Box,
  IconButton,
  List,
  ListItem,
  ListItemText,
  Popover,
  Stack,
  Typography,
} from '@mui/material'
import { useState, type MouseEvent, type ReactNode } from 'react'

type HelpPopoverProps = {
  title: string
  body?: string
  bullets?: string[]
  footer?: ReactNode
}

export function HelpPopover({ title, body, bullets, footer }: HelpPopoverProps) {
  const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null)

  function handleOpen(event: MouseEvent<HTMLElement>) {
    setAnchorEl(event.currentTarget)
  }

  function handleClose() {
    setAnchorEl(null)
  }

  const open = Boolean(anchorEl)

  return (
    <>
      <IconButton size="small" onClick={handleOpen} sx={{ color: '#6f6f6f', p: 0.5 }}>
        <HelpOutlineIcon fontSize="small" />
      </IconButton>
      <Popover
        open={open}
        anchorEl={anchorEl}
        onClose={handleClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
        transformOrigin={{ vertical: 'top', horizontal: 'left' }}
        PaperProps={{ sx: { maxWidth: 360, p: 2 } }}
      >
        <Stack spacing={1}>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            {title}
          </Typography>
          {body ? <Typography variant="body2">{body}</Typography> : null}
          {bullets?.length ? (
            <Box>
              <List dense sx={{ py: 0 }}>
                {bullets.map((bullet) => (
                  <ListItem key={bullet} disableGutters sx={{ display: 'list-item', pl: 2 }}>
                    <ListItemText primary={bullet} primaryTypographyProps={{ variant: 'body2' }} />
                  </ListItem>
                ))}
              </List>
            </Box>
          ) : null}
          {footer}
        </Stack>
      </Popover>
    </>
  )
}
