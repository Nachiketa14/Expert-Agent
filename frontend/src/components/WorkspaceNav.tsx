import { InlineLoading, Tag } from '@carbon/react'

import { navItems, type NavKey } from '../types'

type WorkspaceNavProps = {
  projectName: string
  health: string
  roleCount: number
  agentName: string
  activeNav: NavKey
  onSelectNav: (key: NavKey) => void
}

export function WorkspaceNav({
  projectName,
  health,
  roleCount,
  agentName,
  activeNav,
  onSelectNav,
}: WorkspaceNavProps) {
  return (
    <aside className="workspace-nav">
      <div className="workspace-nav__header">
        <p className="eyebrow">PM workspace</p>
        <h2>{projectName}</h2>
        {health === 'checking' ? (
          <InlineLoading description="Checking backend" status="active" />
        ) : (
          <Tag type={health === 'ok' ? 'green' : 'red'}>{health === 'ok' ? 'Connected' : 'Offline'}</Tag>
        )}
      </div>
      <div className="workspace-nav__context">
        <Tag type="cool-gray">{roleCount} role modes</Tag>
        <Tag type="cool-gray">{agentName}</Tag>
      </div>
      <nav className="workspace-nav__menu">
        {navItems.map((item) => (
          <button
            key={item.key}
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
