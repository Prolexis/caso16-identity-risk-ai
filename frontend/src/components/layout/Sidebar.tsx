import React from 'react'
import {
  Shield,
  Users,
  UserX,
  KeyRound,
  Database,
  Cpu,
  AlertTriangle,
  Ticket,
  FileCode,
  Workflow,
  FileSpreadsheet,
  Clock,
  Settings,
  ChevronLeft,
  ChevronRight,
  LogIn,
  LogOut,
} from 'lucide-react'
import { NavItemKey, UserProfile } from '../../types'
import { localizeRole, useLanguage } from '../../i18n'

interface SidebarProps {
  currentNav: NavItemKey
  onSelectNav: (key: NavItemKey) => void
  collapsed: boolean
  onToggleCollapse: () => void
  user: UserProfile
  counts?: {
    findings?: number
    orphans?: number
    excessive?: number
  }
  onOpenLoginModal?: () => void
  onLogout?: () => void
  mobileOpen?: boolean
  onCloseMobile?: () => void
}

interface NavGroup {
  label: string
  items: Array<{
    key: NavItemKey
    label: string
    icon: React.ElementType
    badge?: number | string
  }>
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentNav,
  onSelectNav,
  collapsed,
  onToggleCollapse,
  user,
  counts,
  onOpenLoginModal,
  onLogout,
  mobileOpen = false,
  onCloseMobile,
}) => {
  const { lang, t } = useLanguage()

  // Estructura optimizada conforme a estándares SOC e ITDR (CrowdStrike / Defender / CyberArk)
  const groups: NavGroup[] = [
    {
      label: t('nav.group.soc'),
      items: [
        { key: 'dashboard', label: t('nav.dashboard'), icon: Shield },
      ],
    },
    {
      label: t('nav.group.itdr'),
      items: [
        { key: 'identities', label: t('nav.identities'), icon: Users },
        { key: 'orphans', label: t('nav.orphans'), icon: UserX, badge: counts?.orphans ?? 81 },
        { key: 'excessive-privs', label: t('nav.excessive-privs'), icon: KeyRound, badge: counts?.excessive ?? 64 },
        { key: 'directories', label: t('nav.directories'), icon: Database },
      ],
    },
    {
      label: t('nav.group.ai'),
      items: [
        { key: 'ai-training-center', label: t('nav.ai-training-center'), icon: Cpu, badge: 'M1·M2·M3' },
      ],
    },
    {
      label: t('nav.group.threats'),
      items: [
        { key: 'findings', label: t('nav.findings'), icon: AlertTriangle, badge: counts?.findings ?? 269 },
        { key: 'tickets', label: t('nav.tickets'), icon: Ticket },
        { key: 'rules', label: t('nav.rules'), icon: FileCode },
      ],
    },
    {
      label: t('nav.group.soar'),
      items: [
        { key: 'automation', label: t('nav.automation'), icon: Workflow },
      ],
    },
    {
      label: t('nav.group.gov'),
      items: [
        { key: 'reports', label: t('nav.reports'), icon: FileSpreadsheet },
        { key: 'audit', label: t('nav.audit'), icon: Clock },
        { key: 'policies', label: t('nav.policies'), icon: Settings },
      ],
    },
  ]

  const userInitials = user.avatarInitials || user.fullName.slice(0, 2).toUpperCase()

  return (
    <>
      <div className={`sidebar-backdrop ${mobileOpen ? 'open' : ''}`} onClick={onCloseMobile} />
      <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
      <div className="sidebar-header">
        <div className="sidebar-brand">
          <div className="brand-badge">C16</div>
          {!collapsed && (
            <div className="brand-info">
              <span className="brand-title">CASO16</span>
              <span className="brand-subtitle">Threat Intelligence</span>
            </div>
          )}
        </div>
        <button
          className="sidebar-toggle-btn"
          onClick={onToggleCollapse}
          title={collapsed ? 'Expandir barra lateral' : 'Colapsar barra lateral'}
          aria-label="Alternar barra lateral"
        >
          {collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
        </button>
      </div>

      <nav className="sidebar-nav">
        {groups.map((group) => (
          <div key={group.label} className="nav-group">
            {!collapsed && <div className="nav-group-label">{group.label}</div>}
            <ul className="nav-items-list">
              {group.items.map((item) => {
                const Icon = item.icon
                const isActive = currentNav === item.key
                return (
                  <li key={item.key}>
                    <button
                      className={`nav-link ${isActive ? 'active' : ''}`}
                      onClick={() => {
                        onSelectNav(item.key)
                        onCloseMobile?.()
                      }}
                      title={collapsed ? item.label : undefined}
                    >
                      <Icon className="nav-icon" />
                      {!collapsed && <span>{item.label}</span>}
                      {!collapsed && item.badge !== undefined && (
                        <span className="nav-badge">{item.badge}</span>
                      )}
                    </button>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* User Card in Footer with Fast Switch Button & Logout */}
      <div className="sidebar-footer">
        <div
          className="user-mini-card"
          onClick={onLogout}
          style={{ cursor: onLogout ? 'pointer' : 'default' }}
          title="Haga clic para cerrar sesión y volver a la pantalla de login"
        >
          <div className="user-avatar">
            {userInitials}
          </div>
          {!collapsed && (
            <div className="user-details" style={{ flex: 1 }}>
              <span className="user-name">{user.fullName}</span>
              <span className="user-role">{localizeRole(user.role, lang)}</span>
            </div>
          )}
          {!collapsed && onLogout && (
            <span title="Cerrar sesión" style={{ display: 'flex', alignItems: 'center' }}>
              <LogOut size={14} style={{ color: 'var(--muted-foreground)' }} />
            </span>
          )}
        </div>
      </div>
    </aside>
    </>
  )
}
