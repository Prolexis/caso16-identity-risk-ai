import React, { useState, useMemo } from 'react'
import { Download, Search } from 'lucide-react'
import { AuditLogItem } from '../../types'
import { useLanguage } from '../../i18n'

interface AuditTrailProps {
  logs: AuditLogItem[]
}

export const AuditTrail: React.FC<AuditTrailProps> = ({ logs }) => {
  const { lang } = useLanguage()
  const en = lang === 'en'
  const [searchTerm, setSearchTerm] = useState('')
  const [actionFilter, setActionFilter] = useState('all')
  const [moduleFilter, setModuleFilter] = useState('all')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const modules = useMemo(() => {
    const set = new Set<string>()
    logs.forEach((l) => {
      if (l.module_name) set.add(l.module_name)
    })
    return Array.from(set).sort()
  }, [logs])

  const filteredLogs = useMemo(() => {
    return logs.filter((l) => {
      if (actionFilter !== 'all' && !l.action.toLowerCase().includes(actionFilter.toLowerCase())) return false
      if (moduleFilter !== 'all' && (l.module_name || '') !== moduleFilter) return false
      const isoDay = String(l.occurred_at || '').slice(0, 10)
      if (dateFrom && isoDay < dateFrom) return false
      if (dateTo && isoDay > dateTo) return false
      if (searchTerm) {
        const q = searchTerm.toLowerCase()
        return (
          l.actor.toLowerCase().includes(q) ||
          l.action.toLowerCase().includes(q) ||
          l.resource.toLowerCase().includes(q) ||
          l.details.toLowerCase().includes(q) ||
          (l.module_name || '').toLowerCase().includes(q)
        )
      }
      return true
    })
  }, [logs, actionFilter, moduleFilter, dateFrom, dateTo, searchTerm])

  const exportCsv = () => {
    const headers = ['id', 'occurred_at', 'actor', 'role', 'module_name', 'action', 'resource', 'result', 'ip_address', 'details']
    const escape = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`
    const csv = [
      headers.join(','),
      ...filteredLogs.map((l) => headers.map((h) => escape((l as unknown as Record<string, unknown>)[h])).join(',')),
    ].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `caso16_audit_logs_${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px', flexWrap: 'wrap' }}>
          <div>
            <div className="page-eyebrow">
              {en ? 'IMMUTABLE APPEND-ONLY LOG & TRACEABILITY (M03)' : 'REGISTRO INMUTABLE Y TRAZABILIDAD (M03)'}
            </div>
            <h2 className="page-title" style={{ fontSize: '24px' }}>
              {en ? 'Comprehensive Audit Trail' : 'Bitácora de Auditoría Integral'}
            </h2>
            <p className="page-desc" style={{ margin: '4px 0 0' }}>
              {en
                ? 'Append-only log of authentication, module navigation, scans, metadata updates, AI training, and SOC chatbot queries.'
                : 'Registro append-only de autenticación, acceso a módulos, escaneos, cambios de metadatos, entrenamientos de IA y consultas del chatbot SOC.'}
            </p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={exportCsv}>
            <Download size={14} /> {en ? 'Export CSV' : 'Exportar CSV'} ({filteredLogs.length})
          </button>
        </div>

        <div className="filter-bar" style={{ marginTop: '16px', flexWrap: 'wrap', gap: '10px' }}>
          <div className="search-input-wrap" style={{ minWidth: '220px', flex: 1 }}>
            <Search size={14} />
            <input
              type="text"
              className="search-input"
              placeholder={en ? 'Filter by actor, action, resource or IP...' : 'Buscar por actor, acción, recurso o IP...'}
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <select className="select-filter" value={actionFilter} onChange={(e) => setActionFilter(e.target.value)}>
            <option value="all">{en ? 'All Actions' : 'Todas las Acciones'}</option>
            <option value="login">{en ? 'Authentication (login/logout)' : 'Autenticación (login/logout)'}</option>
            <option value="navigation">{en ? 'Module Navigation' : 'Navegación de Módulos'}</option>
            <option value="chatbot">{en ? 'SOC Chatbot (Voice/Text)' : 'Chatbot SOC (Voz/Texto)'}</option>
            <option value="scan">{en ? 'Identity Scans' : 'Escaneo de Identidades'}</option>
            <option value="train">{en ? 'AI Training' : 'Entrenamiento IA'}</option>
            <option value="update">{en ? 'Updates' : 'Modificaciones'}</option>
          </select>

          <select className="select-filter" value={moduleFilter} onChange={(e) => setModuleFilter(e.target.value)}>
            <option value="all">{en ? 'All Modules' : 'Todos los Módulos'}</option>
            {modules.map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>

          <input
            type="date"
            className="select-filter"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            title={en ? 'From date' : 'Desde fecha'}
          />
          <input
            type="date"
            className="select-filter"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            title={en ? 'To date' : 'Hasta fecha'}
          />
        </div>

        <div className="data-table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>{en ? 'Timestamp (UTC)' : 'Fecha y Hora (UTC)'}</th>
                <th>{en ? 'Actor' : 'Actor'}</th>
                <th>{en ? 'Role' : 'Rol'}</th>
                <th>{en ? 'Module' : 'Módulo'}</th>
                <th>{en ? 'Action' : 'Acción'}</th>
                <th>{en ? 'Resource' : 'Recurso'}</th>
                <th>{en ? 'Result' : 'Resultado'}</th>
                <th>{en ? 'Source IP' : 'IP Origen'}</th>
                <th>{en ? 'Details' : 'Detalles'}</th>
              </tr>
            </thead>
            <tbody>
              {filteredLogs.map((log) => (
                <tr key={log.id}>
                  <td>
                    <span style={{ fontSize: '11px', fontFamily: 'var(--font-mono)' }}>
                      {new Date(log.occurred_at).toLocaleString(en ? 'en-US' : 'es-PE')}
                    </span>
                  </td>
                  <td>
                    <strong style={{ color: 'var(--text-main)', fontSize: '12px' }}>{log.actor}</strong>
                  </td>
                  <td>
                    <span style={{ fontSize: '11px', color: 'var(--text-dim)' }}>{log.role}</span>
                  </td>
                  <td>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{log.module_name || '—'}</span>
                  </td>
                  <td>
                    <code style={{ fontSize: '11px', color: 'var(--color-primary)' }}>{log.action}</code>
                  </td>
                  <td>
                    <span style={{ fontSize: '11px', fontFamily: 'var(--font-mono)' }}>{log.resource}</span>
                  </td>
                  <td>
                    <span className={`badge ${log.result === 'success' ? 'success' : 'critical'}`}>
                      {log.result}
                    </span>
                  </td>
                  <td>
                    <span style={{ fontSize: '11px', fontFamily: 'var(--font-mono)' }}>{log.ip_address}</span>
                  </td>
                  <td>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{log.details}</span>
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
