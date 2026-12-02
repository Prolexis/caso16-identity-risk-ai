import React, { useState } from 'react'
import {
  Shield,
  Lock,
  Mail,
  ArrowRight,
  Eye,
  EyeOff,
  Sun,
  Moon,
  Database,
  Cpu,
  FileCheck,
  CheckCircle2,
  AlertTriangle,
  Languages,
} from 'lucide-react'
import { DEMO_USERS, HealthResponse, ThemeMode, UserProfile } from '../../types'
import { useLanguage } from '../../i18n'
import { loginApi } from '../../services/api'

interface LoginPageProps {
  onLogin: (user: UserProfile) => void
  health?: HealthResponse | null
  theme: ThemeMode
  onToggleTheme: () => void
}

export const LoginPage: React.FC<LoginPageProps> = ({
  onLogin,
  health,
  theme,
  onToggleTheme,
}) => {
  const { lang, toggleLang, t } = useLanguage()
  const [selectedKey, setSelectedKey] = useState<string>('admin')
  const [email, setEmail] = useState<string>('admin@demo.local')
  const [password, setPassword] = useState<string>('')
  const [showPassword, setShowPassword] = useState<boolean>(false)
  const [loading, setLoading] = useState<boolean>(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const PRESET_BACKEND_EMAIL: Record<string, string> = {
    admin: 'admin@demo.local',
    security: 'security@demo.local',
    analyst: 'analyst@demo.local',
    remediator: 'remediator@demo.local',
    auditor: 'auditor@demo.local',
    consultant: 'consultant@demo.local',
  }

  const performRealLogin = async (loginEmail: string, loginPass: string, fallbackKey: string, isPreset = false) => {
    setLoading(true)
    setErrorMsg(null)
    const preset = DEMO_USERS[fallbackKey] || DEMO_USERS.admin
    const apiEmail = isPreset ? (PRESET_BACKEND_EMAIL[fallbackKey] || loginEmail) : loginEmail
    try {
      const res = await loginApi(apiEmail, loginPass)
      const initials = (res.user.full_name || preset.fullName)
        .split(' ')
        .map((w) => w[0])
        .join('')
        .slice(0, 2)
        .toUpperCase()
      onLogin({
        username: res.user.username,
        email: res.user.email,
        fullName: res.user.full_name,
        role: res.user.role as UserProfile['role'],
        avatarInitials: initials || preset.avatarInitials,
      })
    } catch (err) {
      const msg = err instanceof Error ? err.message : ''
      if (msg.includes('HTTP 429')) {
        setErrorMsg(lang === 'en' ? 'Too many login attempts. Please wait before trying again.' : 'Demasiados intentos de inicio de sesión. Espera antes de reintentar.')
        setLoading(false)
        return
      }
      if (msg.includes('HTTP 401')) {
        setErrorMsg(lang === 'en' ? 'Invalid credentials or inactive account.' : 'Credenciales incorrectas o cuenta inactiva.')
        setLoading(false)
        return
      }
      if (msg.includes('HTTP 403')) {
        setErrorMsg(
          lang === 'en'
            ? 'Access blocked by security policy (403: Origin or CSRF not authorized).'
            : 'Acceso bloqueado por política de seguridad (403: origen o token CSRF no autorizado).'
        )
        setLoading(false)
        return
      }
      if (/HTTP 5\d\d/.test(msg)) {
        setErrorMsg(
          lang === 'en'
            ? 'Authentication server returned an internal or startup error (5xx). Please retry in a few seconds.'
            : 'El servidor de autenticación devolvió un error interno o de arranque (5xx). Reintenta en unos segundos.'
        )
        setLoading(false)
        return
      }
      setErrorMsg(lang === 'en' ? 'Unable to reach authentication server (network or timeout).' : 'No se pudo conectar con el servidor de autenticación (red o tiempo de espera agotado).')
    } finally {
      setLoading(false)
    }
  }

  const handleSelectPreset = (key: string) => {
    setSelectedKey(key)
    setErrorMsg(null)
    const preset = DEMO_USERS[key]
    if (preset) {
      setEmail(PRESET_BACKEND_EMAIL[key] || preset.email)
      setPassword('')
    }
  }

  const handleDirectAccess = (key: string) => {
    handleSelectPreset(key)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    void performRealLogin(email, password, selectedKey, false)
  }

  const isHealthy = health?.status === 'ok'

  return (
    <div className="login-page-container">
      {/* 1. BARRA SUPERIOR ESTRUCTURADA Y ALINEADA */}
      <header className="login-header-bar">
        <div className="login-header-brand">
          <div className="brand-badge" style={{ width: '38px', height: '38px', fontSize: '15px' }}>
            C16
          </div>
          <div className="login-brand-meta">
            <span className="login-brand-title">CASO16</span>
            <span className="login-brand-sep">/</span>
            <span className="login-brand-sub">AI Security Command Center</span>
          </div>
        </div>

        <div className="login-header-tools">
          <div className="backend-status-pill">
            <span className={`pulse-dot ${isHealthy ? '' : 'error'}`} />
            <span>{isHealthy ? t('header.online') : t('header.offline')}</span>
            <span style={{ opacity: 0.35 }}>·</span>
            <span>{health?.accounts_loaded ?? 113} {t('header.accounts')} AD</span>
          </div>

          <button
            className="header-icon-btn"
            onClick={toggleLang}
            title={t('header.langSwitch')}
            aria-label={t('header.langSwitch')}
            style={{ width: 'auto', padding: '0 9px', gap: '5px', fontSize: '11.5px', fontWeight: 700 }}
          >
            <Languages size={15} style={{ color: 'var(--primary)' }} />
            <span>{lang.toUpperCase()}</span>
          </button>

          <button
            className="header-icon-btn"
            onClick={onToggleTheme}
            title={theme === 'dark' ? t('header.themeLight') : t('header.themeDark')}
            aria-label="Alternar tema"
          >
            {theme === 'dark' ? <Sun size={16} style={{ color: 'var(--warning)' }} /> : <Moon size={16} style={{ color: 'var(--primary)' }} />}
          </button>
        </div>
      </header>

      {/* 2. ESCENARIO CENTRAL PROMINENTE Y EQUILIBRADO */}
      <main className="login-main-stage">
        <div className="login-stage-container">
          {/* PANEL IZQUIERDO: SHOWCASE CORPORATIVO */}
          <div className="login-hero-panel">
            <div className="page-eyebrow" style={{ letterSpacing: '0.08em', fontSize: '11.5px', marginBottom: '6px' }}>
              ENTERPRISE IDENTITY THREAT INTELLIGENCE
            </div>
            <h1 className="login-headline">
              {lang === 'en' ? (
                <>
                  Orphan Account Detection, Excessive Privileges &amp;{' '}
                  <span className="gradient-text-cyber">AI Modeling</span>
                </>
              ) : (
                <>
                  Detección de Cuentas Huérfanas, Privilegios Excesivos y{' '}
                  <span className="gradient-text-cyber">Modelado IA</span>
                </>
              )}
            </h1>
            <p className="login-subtext">
              {lang === 'en'
                ? 'Comprehensive cybersecurity platform for deterministic Active Directory auditing (R01–R06) and risk prioritization with Machine Learning M1 (Random Forest), M2 (XGBoost), and M3 (Isolation Forest).'
                : 'Plataforma integral de ciberseguridad para auditoría determinista de Active Directory (R01–R06) y priorización de riesgos con Machine Learning M1 (Random Forest), M2 (XGBoost) y M3 (Isolation Forest).'}
            </p>

            {/* IMAGEN HERO PROMINENTE */}
            <div className="login-image-card">
              <img
                src="/caso16_login_hero.jpg"
                alt="CASO16 Active Directory & AI Threat Visual"
                className="login-hero-img"
              />
              <div className="login-image-overlay">
                <div className="login-image-tag">
                  <span className="pulse-dot" />
                  <span>{lang === 'en' ? 'ITDR Active Directory · Multi-Domain Topology' : 'ITDR Active Directory · Topología Multi-Dominio'}</span>
                </div>
              </div>
            </div>

            {/* TIRA DE MÉTRICAS */}
            <div className="login-metrics-grid">
              <div className="cyber-metric-chip">
                <Database size={14} style={{ color: 'var(--primary)' }} />
                <span><strong>{health?.accounts_loaded ?? 113}</strong> {lang === 'en' ? 'AD Accounts' : 'Cuentas AD'}</span>
              </div>
              <div className="cyber-metric-chip">
                <AlertTriangle size={14} style={{ color: 'var(--warning)' }} />
                <span><strong>{Number(health?.findings_active ?? 273)}</strong> {lang === 'en' ? 'Findings (R01–R06)' : 'Hallazgos (R01–R06)'}</span>
              </div>
              <div className="cyber-metric-chip">
                <Cpu size={14} style={{ color: 'var(--secondary)' }} />
                <span><strong>F1 = 0.941</strong> Optuna M2</span>
              </div>
              <div className="cyber-metric-chip">
                <CheckCircle2 size={14} style={{ color: 'var(--success)' }} />
                <span><strong>ISO 27001</strong> A.8.2</span>
              </div>
            </div>

            {/* TRES PILARES RÁPIDOS */}
            <div className="login-capabilities-compact">
              <div className="login-cap-compact-item">
                <span className="cap-bullet-icon"><Database size={13} style={{ color: 'var(--primary)' }} /></span>
                <span><strong>SharpHound AD:</strong> {lang === 'en' ? '4 integrated domains (PHANTOM, WRAITH, GHOST, ESC1).' : '4 dominios integrados (PHANTOM, WRAITH, GHOST, ESC1).'}</span>
              </div>
              <div className="login-cap-compact-item">
                <span className="cap-bullet-icon"><Cpu size={13} style={{ color: 'var(--secondary)' }} /></span>
                <span><strong>{lang === 'en' ? 'AI Lab:' : 'Laboratorio IA:'}</strong> {lang === 'en' ? 'Leakage-free 70/15/15 split & Bayesian TPE optimization.' : 'Partición 70/15/15 sin fuga y optimización bayesiana TPE.'}</span>
              </div>
              <div className="login-cap-compact-item">
                <span className="cap-bullet-icon"><FileCheck size={13} style={{ color: 'var(--success)' }} /></span>
                <span><strong>{lang === 'en' ? 'ISO Control:' : 'Control ISO:'}</strong> {lang === 'en' ? 'Continuous privileged access rights evaluation.' : 'Evaluación continua de derechos de acceso privilegiado.'}</span>
              </div>
            </div>
          </div>

          {/* PANEL DERECHO: FORMULARIO DE ACCESO PROMINENTE */}
          <div className="login-form-panel">
            <div className="card login-form-card">
              <div className="login-card-header">
                <h2 style={{ fontSize: '21px', fontWeight: 700, color: 'var(--foreground)', margin: 0 }}>
                  {t('login.title')}
                </h2>
                <p style={{ fontSize: '12px', color: 'var(--muted-foreground)', marginTop: '4px', marginBottom: 0 }}>
                  {lang === 'en' ? 'Select a role to ' : 'Seleccione un rol para '}
                  <strong>{lang === 'en' ? 'autofill institutional email' : 'autocompletar correo institucional'}</strong>:
                </p>
              </div>

              {/* 4 BOTONES DE ACCESO RÁPIDO */}
              <div className="login-presets-container">
                {Object.entries(DEMO_USERS).map(([key, u]) => {
                  const isSelected = selectedKey === key
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => handleDirectAccess(key)}
                      className={`login-preset-card ${isSelected ? 'selected' : ''}`}
                      title={`Acceso inmediato como ${u.fullName}`}
                    >
                      <div className="preset-card-top">
                        <span className="preset-role-badge">
                          {u.role === 'Superadministrador'
                            ? '🛡️ Admin'
                            : u.role === 'Administrador de seguridad'
                            ? '⚙️ Security'
                            : u.role === 'Analista de ciberseguridad'
                            ? '🔍 SOC L2'
                            : u.role === 'Responsable de remediación'
                            ? '🔧 Remediator'
                            : u.role === 'Auditor'
                            ? '📋 Auditor'
                            : '👁️ Consulta'}
                        </span>
                        <span className="preset-enter-link">{lang === 'en' ? 'Select →' : 'Elegir →'}</span>
                      </div>
                      <div className="preset-card-bottom">
                        <strong className="preset-user-name">{u.fullName}</strong>
                        <span className="preset-user-email">{u.email}</span>
                      </div>
                    </button>
                  )
                })}
              </div>

              {/* SEPARADOR */}
              <div className="login-divider">
                <span>{lang === 'en' ? 'Or enter credentials manually' : 'O ingrese credenciales manualmente'}</span>
              </div>

              {/* FORMULARIO */}
              {errorMsg && (
                <div style={{ padding: '8px 12px', borderRadius: '8px', background: 'var(--destructive-subtle)', color: 'var(--destructive)', fontSize: '12px', fontWeight: 600, marginBottom: '10px', border: '1px solid var(--destructive)' }}>
                  {errorMsg}
                </div>
              )}
              <form onSubmit={handleSubmit} className="login-form-fields">
                <div>
                  <label className="login-label">{lang === 'en' ? 'Username or email' : 'Usuario o correo institucional'}</label>
                  <div className="search-input-wrap">
                    <Mail size={15} />
                    <input
                      type="text"
                      className="search-input"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="admin / admin@demo.local"
                      required
                      style={{ padding: '8px 12px 8px 36px', fontSize: '13px' }}
                    />
                  </div>
                </div>

                <div>
                  <label className="login-label">{lang === 'en' ? 'Password' : 'Contraseña'}</label>
                  <div className="search-input-wrap" style={{ position: 'relative' }}>
                    <Lock size={15} />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      className="search-input"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      required
                      style={{ padding: '8px 38px 8px 36px', fontSize: '13px' }}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="password-eye-btn"
                      title={showPassword ? 'Ocultar' : 'Mostrar'}
                    >
                      {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={loading}
                  style={{ padding: '11px 16px', fontSize: '13.5px', marginTop: '3px', width: '100%', fontWeight: 600 }}
                >
                  {loading
                    ? (lang === 'en' ? 'Signing in to Command Center...' : 'Accediendo al Command Center...')
                    : (lang === 'en' ? 'Enter Command Center' : 'Entrar al Command Center')}
                  {!loading && <ArrowRight size={15} />}
                </button>
              </form>

              <div className="login-security-notice">
                <Shield size={13} style={{ color: 'var(--primary)' }} />
                <span>{lang === 'en' ? 'Strict RBAC authentication · Protected & audited session' : 'Autenticación RBAC estricta · Sesión protegida y registrada en auditoría'}</span>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* 3. FOOTER GLOBAL ALINEADO */}
      <footer className="login-global-footer">
        <span>{lang === 'en' ? '© 2026 CASO16 Security AI · Academic & SOC Evaluation Environment' : '© 2026 CASO16 Security AI · Entorno de demostración académica y evaluación SOC'}</span>
        <span className="footer-dot">·</span>
        <span>Active Directory ITDR</span>
        <span className="footer-dot">·</span>
        <span>{lang === 'en' ? 'Models M1/M2/M3' : 'Modelos M1/M2/M3'}</span>
      </footer>
    </div>
  )
}
