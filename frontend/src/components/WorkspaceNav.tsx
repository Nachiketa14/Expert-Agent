import AddIcon from '@mui/icons-material/Add'
import ExpandLessIcon from '@mui/icons-material/ExpandLess'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import SearchIcon from '@mui/icons-material/Search'
import { Box, Button, Chip, FormControl, InputAdornment, InputLabel, MenuItem, Select, Stack, TextField, Typography } from '@mui/material'
import { useMemo, useState } from 'react'

import { navItems, verticalOptions, type NavKey, type Project } from '../types'

type WorkspaceNavProps = {
  projectName: string
  health: string
  roleCount: number
  agentName: string
  projects: Project[]
  selectedProjectId: number | null
  activeNav: NavKey
  onCreateProject: () => void
  onSelectProject: (projectId: number) => void
  onSelectNav: (key: NavKey) => void
}

export function WorkspaceNav({
  projectName,
  health,
  roleCount,
  agentName,
  projects,
  selectedProjectId,
  activeNav,
  onCreateProject,
  onSelectProject,
  onSelectNav,
}: WorkspaceNavProps) {
  const [search, setSearch] = useState('')
  const [verticalFilter, setVerticalFilter] = useState('')
  const [showFullDiscovery, setShowFullDiscovery] = useState(true)
  const [showChangeRequest, setShowChangeRequest] = useState(true)

  const filteredProjects = useMemo(() => {
    return projects.filter((project) => {
      const matchesName = !search.trim() || project.name.toLowerCase().includes(search.trim().toLowerCase())
      const matchesVertical = !verticalFilter || project.verticals.includes(verticalFilter)
      return matchesName && matchesVertical
    })
  }, [projects, search, verticalFilter])

  const fullDiscoveryProjects = filteredProjects.filter((project) => project.project_type === 'full_discovery')
  const changeRequestProjects = filteredProjects.filter((project) => project.project_type === 'change_request_discovery')

  return (
    <aside className="workspace-nav">
      <Box className="workspace-nav__header">
        <Typography className="eyebrow">PM workspace</Typography>
        <Typography variant="h5" component="h2">
          {projectName || 'New project'}
        </Typography>
        <Chip
          label={health === 'checking' ? 'Checking backend' : health === 'ok' ? 'Connected' : 'Offline'}
          color={health === 'ok' ? 'success' : health === 'checking' ? 'default' : 'error'}
          variant={health === 'ok' ? 'filled' : 'outlined'}
          size="small"
        />
      </Box>
      <Stack direction="row" spacing={1} flexWrap="wrap" className="workspace-nav__context">
        <Chip label={`${roleCount} roles`} size="small" variant="outlined" />
        <Chip label={agentName} size="small" variant="outlined" />
      </Stack>
      <Box className="workspace-nav__projects">
        <Box className="workspace-nav__projects-header">
          <Typography className="eyebrow">Projects</Typography>
          <Button size="small" startIcon={<AddIcon />} onClick={onCreateProject}>
            New
          </Button>
        </Box>
        <Stack spacing={1}>
          <TextField
            size="small"
            placeholder="Search project name"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            }}
          />
          <FormControl size="small" fullWidth>
            <InputLabel id="project-vertical-filter-label">Filter by vertical</InputLabel>
            <Select
              labelId="project-vertical-filter-label"
              label="Filter by vertical"
              value={verticalFilter}
              onChange={(event) => setVerticalFilter(String(event.target.value))}
            >
              <MenuItem value="">All verticals</MenuItem>
              {verticalOptions.map((option) => (
                <MenuItem key={option} value={option}>
                  {option}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Stack>
        <Box className="workspace-nav__project-list">
          {filteredProjects.length === 0 ? (
            <Typography variant="body2" className="panel-note">
              No projects match the current search or filter.
            </Typography>
          ) : (
            <>
              <Box className="workspace-nav__project-group">
                <button type="button" className="workspace-nav__group-toggle" onClick={() => setShowFullDiscovery((current) => !current)}>
                  <span>Full Discovery Projects ({fullDiscoveryProjects.length})</span>
                  {showFullDiscovery ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
                </button>
                {showFullDiscovery ? (
                  <Box className="workspace-nav__group-list">
                    {fullDiscoveryProjects.map((project) => (
                      <button
                        key={project.id}
                        type="button"
                        className={`workspace-nav__project-item ${selectedProjectId === project.id ? 'is-active' : ''}`}
                        onClick={() => onSelectProject(project.id)}
                      >
                        <strong>{project.name}</strong>
                        <span>{project.verticals.join(' · ') || 'No verticals set'}</span>
                      </button>
                    ))}
                  </Box>
                ) : null}
              </Box>
              <Box className="workspace-nav__project-group">
                <button type="button" className="workspace-nav__group-toggle" onClick={() => setShowChangeRequest((current) => !current)}>
                  <span>Change Request Projects ({changeRequestProjects.length})</span>
                  {showChangeRequest ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
                </button>
                {showChangeRequest ? (
                  <Box className="workspace-nav__group-list">
                    {changeRequestProjects.map((project) => (
                      <button
                        key={project.id}
                        type="button"
                        className={`workspace-nav__project-item ${selectedProjectId === project.id ? 'is-active' : ''}`}
                        onClick={() => onSelectProject(project.id)}
                      >
                        <strong>{project.name}</strong>
                        <span>{project.verticals.join(' · ') || 'No verticals set'}</span>
                      </button>
                    ))}
                  </Box>
                ) : null}
              </Box>
            </>
          )}
        </Box>
      </Box>
      <nav className="workspace-nav__menu">
        <Typography className="eyebrow">Inside current project</Typography>
        {navItems.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`workspace-nav__item ${activeNav === item.key ? 'is-active' : ''}`}
            onClick={() => onSelectNav(item.key)}
          >
            {item.label}
          </button>
        ))}
      </nav>
    </aside>
  )
}
