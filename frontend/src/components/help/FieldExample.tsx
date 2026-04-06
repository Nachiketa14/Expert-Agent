import LightbulbOutlinedIcon from '@mui/icons-material/LightbulbOutlined'
import { Button, Collapse, Stack, Typography } from '@mui/material'
import { useState } from 'react'

type FieldExampleProps = {
  label?: string
  example: string
}

export function FieldExample({ label = 'View example', example }: FieldExampleProps) {
  const [open, setOpen] = useState(false)

  return (
    <Stack spacing={0.75}>
      <Button
        variant="text"
        size="small"
        startIcon={<LightbulbOutlinedIcon fontSize="small" />}
        onClick={() => setOpen((current) => !current)}
        sx={{ alignSelf: 'flex-start', px: 0 }}
      >
        {open ? 'Hide example' : label}
      </Button>
      <Collapse in={open}>
        <Typography
          variant="body2"
          sx={{
            p: 1.25,
            borderRadius: 1.5,
            backgroundColor: '#f4f4f4',
            border: '1px solid #e0e0e0',
            whiteSpace: 'pre-wrap',
          }}
        >
          {example}
        </Typography>
      </Collapse>
    </Stack>
  )
}
