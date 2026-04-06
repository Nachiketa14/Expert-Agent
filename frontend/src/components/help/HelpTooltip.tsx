import HelpOutlineIcon from '@mui/icons-material/HelpOutline'
import { IconButton, Tooltip } from '@mui/material'

type HelpTooltipProps = {
  title: string
  size?: 'small' | 'medium'
}

export function HelpTooltip({ title, size = 'small' }: HelpTooltipProps) {
  return (
    <Tooltip title={title} arrow placement="top">
      <IconButton size={size} sx={{ color: '#6f6f6f', p: 0.5 }}>
        <HelpOutlineIcon fontSize={size === 'small' ? 'small' : 'medium'} />
      </IconButton>
    </Tooltip>
  )
}
