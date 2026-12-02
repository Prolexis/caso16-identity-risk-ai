import React, { useState } from 'react'
import {
  ShieldAlert,
  Users,
  AlertTriangle,
  Clock,
  FileSpreadsheet,
  ChevronRight,
  ChevronLeft,
  RefreshCw,
  Sparkles,
  ChevronDown,
} from 'lucide-react'
import { DashboardResponse, DirectoryAccount, HealthResponse, NavItemKey, SecurityFinding } from '../../types'
import { useLanguage } from '../../i18n'

interface SecurityOverviewProps {
  dashboard?: DashboardResponse | null
  health?: HealthResponse | null
  topAccounts: DirectoryAccount[]
  findings?: SecurityFinding[]
  onSelectNav: (key: NavItemKey) => void
  onSelectAccount?: (account: DirectoryAccount) => void
  onExportReport: (format: 'pdf' | 'docx' | 'xlsx') => void
  onRefresh?: () => void
}

export const SecurityOverview: React.FC<SecurityOverviewProps> = ({
  dashboard,
  health,
  topAccounts,
  findings = [],
  onSelectNav,
  onSelectAccount,
  onExportReport,
  onRefresh,
}) => {
  const { lang } = useLanguage()
  const en = lang === 'en'
  const [page, setPage] = useState(0)
  const pageSize = 5

  const totalAccounts = dashboard?.accounts ?? 113
  const inactiveAccounts = dashboard?.inactive ?? 84
  const excessivePrivs = dashboard?.excessive ?? 64
  const openFindings = dashboard?.open_findings ?? (findings.length || 273)
  const svcNoExpiry = dashboard?.service_no_expiry ?? 17
  const totalRisk = dashboard?.risk_total ?? 6844

  const critCount = findings.length ? findings.filter((f) => f.severity === 'Crítico').length : 44
  const highCount = findings.length ? findings.filter((f) => f.severity === 'Alto').length : 107
  const medCount = findings.length ? findings.filter((f) => f.severity === 'Medio').length : 122
  const sevTotal = Math.max(1, critCount + highCount + medCount)

  const ruleCount = (id: string, fallback: number) =>
    findings.length ? findings.filter((f) => f.rule_id === id).length : fallback
  const r01 = ruleCount('R01', 84)
  const r02 = ruleCount('R02', 32)
  const r03 = ruleCount('R03', 37)
  const r04 = ruleCount('R04', 17)
  const r05 = ruleCount('R05', 44)
  const r06 = ruleCount('R06', 59)
  const maxRule = Math.max(1, r01, r02, r03, r04, r05, r06)

  const totalPages = Math.max(1, Math.ceil(topAccounts.length / pageSize))
  const pagedAccounts = topAccounts.slice(page * pageSize, (page + 1) * pageSize)

  return (
    <div className="security-overview-container" style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* ENCABEZADO COMPACTO */}
      <div className="page-hero-banner" style={{ padding: '18px 22px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span className="page-eyebrow" style={{ margin: 0 }}>
                {en ? 'ACTIVE DIRECTORY · 4 DOMAINS' : 'ACTIVE DIRECTORY · 4 DOMINIOS'}
              </span>
              <span className="badge low" style={{ fontSize: '10px', padding: '2px 7px' }}>
                {health?.status === 'ok' ? (en ? '6 Active Rules' : '6 Reglas Activas') : (en ? 'Offline' : 'Sin conexión')}
              </span>
            </div>
            <h1 className="page-title" style={{ fontSize: '22px', margin: 0 }}>
              {en ? 'Security Center' : 'Centro de Seguridad'}
            </h1>
            <p className="page-desc" style={{ margin: '3px 0 0', fontSize: '12.5px' }}>
              {en ? 'Identity risk analysis & privilege governance' : 'Análisis de identidades, cuentas huérfanas y privilegios'}
            </p>
          </div>

          <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
            {onRefresh && (
              <button className="btn btn-secondary btn-sm" onClick={onRefresh} title={en ? 'Sync telemetry' : 'Sincronizar telemetría'}>
                <RefreshCw size={13} /> {en ? 'Sync' : 'Sincronizar'}
              </button>
            )}
            <button className="btn btn-secondary btn-sm" onClick={() => onExportReport('pdf')}>
              <FileSpreadsheet size={13} /> PDF
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => onExportReport('xlsx')}>
              <FileSpreadsheet size={13} /> Excel
            </button>
            <button className="btn btn-primary btn-sm" onClick={() => onSelectNav('ai-training-center')}>
              <Sparkles size={13} /> {en ? 'AI Lab' : 'Laboratorio IA'}
            </button>
          </div>
        </div>
      </div>

      {/* PRIMERA FILA: 4 KPI PRINCIPALES */}
      <div className="grid-cols-4">
        <div
          className="kpi-card-enterprise"
          role="button"
          tabIndex={0}
          onClick={() => onSelectNav('identities')}
          onKeyDown={(e) => e.key === 'Enter' && onSelectNav('identities')}
        >
          <div className="kpi-card-top">
            <span className="kpi-card-label">{en ? 'Monitored Identities' : 'Identidades Monitorizadas'}</span>
            <div className="kpi-card-icon-container">
              <Users size={17} />
            </div>
          </div>
          <div className="kpi-card-value">{totalAccounts}</div>
          <div className="kpi-card-subtext">
            <span>{en ? '4 AD domains' : '4 dominios AD'}</span>
            <span className="kpi-card-tag" style={{ color: 'var(--primary)' }}>SharpHound</span>
          </div>
        </div>

        <div
          className="kpi-card-enterprise"
          role="button"
          tabIndex={0}
          onClick={() => onSelectNav('excessive-privs')}
          onKeyDown={(e) => e.key === 'Enter' && onSelectNav('excessive-privs')}
        >
          <div className="kpi-card-top">
            <span className="kpi-card-label">{en ? 'Critical & High Risk' : 'Riesgos Críticos y Altos'}</span>
            <div className="kpi-card-icon-container danger">
              <ShieldAlert size={17} />
            </div>
          </div>
          <div className="kpi-card-value">{excessivePrivs}</div>
          <div className="kpi-card-subtext">
            <span>Score ≥ 60</span>
            <span className="kpi-card-tag" style={{ color: 'var(--destructive)' }}>{en ? 'SOC Priority' : 'Prioridad SOC'}</span>
          </div>
        </div>

        <div
          className="kpi-card-enterprise"
          role="button"
          tabIndex={0}
          onClick={() => onSelectNav('findings')}
          onKeyDown={(e) => e.key === 'Enter' && onSelectNav('findings')}
        >
          <div className="kpi-card-top">
            <span className="kpi-card-label">{en ? 'Open Findings' : 'Hallazgos Abiertos'}</span>
            <div className="kpi-card-icon-container warning">
              <AlertTriangle size={17} />
            </div>
          </div>
          <div className="kpi-card-value">{openFindings}</div>
          <div className="kpi-card-subtext">
            <span>{en ? 'Rules R01–R06' : 'Reglas R01–R06'}</span>
            <span className="kpi-card-tag" style={{ color: 'var(--warning)' }}>{en ? 'Active' : 'Activos'}</span>
          </div>
        </div>

        <div
          className="kpi-card-enterprise"
          role="button"
          tabIndex={0}
          onClick={() => onSelectNav('orphans')}
          onKeyDown={(e) => e.key === 'Enter' && onSelectNav('orphans')}
        >
          <div className="kpi-card-top">
            <span className="kpi-card-label">{en ? 'Inactive Accounts (R01)' : 'Cuentas Inactivas (R01)'}</span>
            <div className="kpi-card-icon-container warning">
              <Clock size={17} />
            </div>
          </div>
          <div className="kpi-card-value">{inactiveAccounts}</div>
          <div className="kpi-card-subtext">
            <span>≥ 90d / no logon</span>
            <span className="kpi-card-tag" style={{ color: 'var(--warning)' }}>
              {Math.round((inactiveAccounts / Math.max(1, totalAccounts)) * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* DIVULGACIÓN PROGRESIVA: INDICADORES SECUNDARIOS */}
      <details>
        <summary className="disclosure-summary">
          <ChevronDown size={14} />
          {en ? 'Secondary telemetry & compliance indicators (R02, R04, ISO 27001)' : 'Indicadores secundarios y cumplimiento (R02, R04, ISO 27001)'}
        </summary>
        <div className="compact-stat-strip" style={{ marginTop: '10px' }}>
          <div className="compact-stat-item" onClick={() => onSelectNav('excessive-privs')}>
            <span className="compact-stat-label">{en ? 'Service Accounts No Expiry (R04)' : 'Servicios Clave Eterna (R04)'}</span>
            <span className="compact-stat-value" style={{ color: 'var(--destructive)' }}>{svcNoExpiry}</span>
          </div>
          <div className="compact-stat-item" onClick={() => onSelectNav('excessive-privs')}>
            <span className="compact-stat-label">{en ? 'Unjustified Admins (R02)' : 'Admins sin Justificación (R02)'}</span>
            <span className="compact-stat-value" style={{ color: 'var(--warning)' }}>32</span>
          </div>
          <div className="compact-stat-item" onClick={() => onSelectNav('findings')}>
            <span className="compact-stat-label">{en ? 'Accumulated Risk Score' : 'Riesgo Acumulado'}</span>
            <span className="compact-stat-value">{totalRisk.toLocaleString()}</span>
          </div>
          <div className="compact-stat-item" onClick={() => onSelectNav('policies')}>
            <span className="compact-stat-label">{en ? 'ISO/IEC 27001 Control' : 'Control ISO/IEC 27001'}</span>
            <span className="compact-stat-value" style={{ color: 'var(--success)' }}>A.8.2</span>
          </div>
        </div>
      </details>

      {/* SEGUNDA FILA: VISUALIZACIONES */}
      <div className="grid-cols-2">
        <div className="card">
          <div className="card-header">
            <span className="card-title">{en ? 'Findings by Severity' : 'Hallazgos por Severidad'}</span>
            <span className="badge medium">{openFindings} {en ? 'Total' : 'Total'}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', marginTop: '8px' }}>
            {[
              { label: en ? 'Critical' : 'Crítico', count: critCount, pct: Number(((critCount / sevTotal) * 100).toFixed(1)), color: 'var(--destructive)' },
              { label: en ? 'High' : 'Alto', count: highCount, pct: Number(((highCount / sevTotal) * 100).toFixed(1)), color: 'var(--warning)' },
              { label: en ? 'Medium' : 'Medio', count: medCount, pct: Number(((medCount / sevTotal) * 100).toFixed(1)), color: 'var(--primary)' },
            ].map((sev) => (
              <div key={sev.label} style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                  <span style={{ fontWeight: 600, color: sev.color }}>{sev.label}</span>
                  <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--muted-foreground)', fontSize: '12px' }}>
                    {sev.count} ({sev.pct}%)
                  </span>
                </div>
                <div style={{ width: '100%', height: '8px', background: 'var(--surface-elevated)', borderRadius: '4px', overflow: 'hidden' }}>
                  <div style={{ width: `${sev.pct}%`, height: '100%', background: sev.color, borderRadius: '4px' }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <span className="card-title">{en ? 'Rule Distribution (R01–R06)' : 'Distribución por Regla (R01–R06)'}</span>
            <span className="badge high">AD Telemetry</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '11px', marginTop: '8px' }}>
            {[
              { id: 'R01', name: en ? 'Prolonged inactivity (≥90d)' : 'Inactividad prolongada (≥90d)', count: r01, max: maxRule, color: 'var(--primary)' },
              { id: 'R06', name: en ? 'High risk without review' : 'Riesgo alto sin revisión', count: r06, max: maxRule, color: 'var(--destructive)' },
              { id: 'R05', name: en ? 'Out-of-baseline privileges' : 'Privilegios inconsistentes', count: r05, max: maxRule, color: 'var(--secondary)' },
              { id: 'R03', name: en ? 'Duplicate admin account' : 'Admin duplicado', count: r03, max: maxRule, color: 'var(--warning)' },
              { id: 'R02', name: en ? 'Unjustified admin privilege' : 'Admin sin justificación', count: r02, max: maxRule, color: 'var(--warning)' },
              { id: 'R04', name: en ? 'Service password never expires' : 'Servicio con clave eterna', count: r04, max: maxRule, color: 'var(--success)' },
            ].map((rule) => (
              <div key={rule.id} style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span className="badge" style={{ minWidth: '42px', textAlign: 'center', background: 'var(--surface-elevated)', color: rule.color, border: '1px solid var(--border)' }}>
                  {rule.id}
                </span>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '3px' }}>
                    <span style={{ color: 'var(--foreground)' }}>{rule.name}</span>
                    <strong style={{ fontFamily: 'var(--font-mono)', color: rule.color }}>{rule.count}</strong>
                  </div>
                  <div style={{ width: '100%', height: '6px', background: 'var(--surface-elevated)', borderRadius: '3px', overflow: 'hidden' }}>
                    <div style={{ width: `${(rule.count / rule.max) * 100}%`, height: '100%', background: rule.color }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* SECCIÓN OPERATIVA: TABLA COMPACTA CON PAGINACIÓN */}
      <div className="card">
        <div className="card-header">
          <div>
            <span className="card-title">{en ? 'Priority Risk Identities' : 'Identidades Prioritarias por Riesgo'}</span>
          </div>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <button
              className="btn btn-secondary btn-sm"
              disabled={page === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              aria-label={en ? 'Previous page' : 'Página anterior'}
            >
              <ChevronLeft size={14} />
            </button>
            <span style={{ fontSize: '12px', color: 'var(--muted-foreground)', fontFamily: 'var(--font-mono)' }}>
              {page + 1}/{totalPages}
            </span>
            <button
              className="btn btn-secondary btn-sm"
              disabled={page + 1 >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              aria-label={en ? 'Next page' : 'Página siguiente'}
            >
              <ChevronRight size={14} />
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => onSelectNav('identities')}>
              {en ? 'View all' : 'Ver todas'} ({totalAccounts})
            </button>
          </div>
        </div>

        <div className="data-table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>{en ? 'Identity' : 'Identidad'}</th>
                <th>{en ? 'Domain' : 'Dominio'}</th>
                <th>{en ? 'Privileges' : 'Privilegios'}</th>
                <th>{en ? 'Risk Score' : 'Score'}</th>
                <th>{en ? 'Severity' : 'Severidad'}</th>
                <th>{en ? 'Action' : 'Acción'}</th>
              </tr>
            </thead>
            <tbody>
              {pagedAccounts.map((acc) => (
                <tr key={acc.id}>
                  <td>
                    <strong style={{ color: 'var(--foreground)' }}>{acc.username}</strong>
                  </td>
                  <td>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
                      {acc.source.replace('SharpHound AD (', '').replace(')', '')}
                    </span>
                  </td>
                  <td>
                    <span style={{ fontSize: '12px', color: acc.is_admin ? 'var(--destructive)' : 'var(--muted-foreground)', fontWeight: acc.is_admin ? 600 : 400 }}>
                      {acc.is_admin ? 'Admin' : 'User'}
                    </span>
                  </td>
                  <td>
                    <strong style={{
                      fontFamily: 'var(--font-mono)',
                      fontSize: '13px',
                      color: acc.risk_score >= 80 ? 'var(--destructive)' : acc.risk_score >= 60 ? 'var(--warning)' : 'var(--primary)'
                    }}>
                      {acc.risk_score}/100
                    </strong>
                  </td>
                  <td>
                    <span className={`badge ${acc.risk_score >= 80 ? 'critical' : acc.risk_score >= 60 ? 'high' : 'medium'}`}>
                      {acc.risk_score >= 80 ? (en ? 'Critical' : 'Crítico') : acc.risk_score >= 60 ? (en ? 'High' : 'Alto') : (en ? 'Medium' : 'Medio')}
                    </span>
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => (onSelectAccount ? onSelectAccount(acc) : onSelectNav('identities'))}
                    >
                      {en ? 'Inspect' : 'Inspeccionar'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
