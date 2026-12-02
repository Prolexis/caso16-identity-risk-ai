import React, { createContext, useContext, useState } from 'react'

export type Lang = 'es' | 'en'

const DICT: Record<Lang, Record<string, string>> = {
  es: {
    'nav.group.soc': 'Operaciones SOC',
    'nav.group.itdr': 'Identidades (ITDR / IAM)',
    'nav.group.ai': 'Inteligencia Artificial',
    'nav.group.threats': 'Gestión de Amenazas',
    'nav.group.soar': 'Automatización & SOAR',
    'nav.group.gov': 'Gobierno & Auditoría',
    'nav.dashboard': 'Resumen de Seguridad',
    'nav.identities': 'Inventario de Cuentas',
    'nav.orphans': 'Cuentas Huérfanas (R01)',
    'nav.excessive-privs': 'Privilegios Excesivos',
    'nav.directories': 'Directorios AD / LDAP',
    'nav.ai-training-center': 'Centro de Entrenamiento IA',
    'nav.findings': 'Hallazgos de Seguridad',
    'nav.tickets': 'Tickets de Remediación',
    'nav.rules': 'Reglas de Detección (R01–R06)',
    'nav.automation': 'Workflows n8n & LangFlow',
    'nav.reports': 'Centro de Reportes',
    'nav.audit': 'Bitácora de Auditoría',
    'nav.policies': 'Políticas & Roles RBAC',
    'header.online': 'FastAPI Online',
    'header.offline': 'Desconectado',
    'header.accounts': 'cuentas',
    'header.updated': 'Actualizado:',
    'header.logout': 'Cerrar Sesión',
    'header.themeLight': 'Cambiar a Modo Claro',
    'header.themeDark': 'Cambiar a Modo Oscuro',
    'header.langSwitch': 'Cambiar idioma a Inglés (EN)',
    'login.subtitle': 'Gobierno de Identidades AD & Detección de Riesgos IA',
    'login.badge': 'ACCESO SOC VERIFICADO · SOLO LECTURA',
    'login.title': 'Iniciar Sesión en OrphanHunter',
    'login.desc': 'Seleccione un perfil RBAC o ingrese sus credenciales para auditar Active Directory.',
    'login.email': 'Correo institucional',
    'login.password': 'Contraseña',
    'login.submit': 'Ingresar al Command Center',
    'login.loading': 'Autenticando sesión...',
    'chat.title': 'Asistente SOC (Voz y Texto)',
    'chat.subtitle': 'Conectado a PostgreSQL · Modo Solo Lectura',
    'chat.welcome': 'Hola, soy el asistente SOC de OrphanHunter. Puedes escribirme o usar el micrófono para consultar cuentas huérfanas, privilegios excesivos, reglas R01–R06 o modelos de IA.',
    'chat.placeholder': 'Escribe tu consulta SOC o usa el micrófono...',
    'chat.listening': 'Escuchando voz (ES)... habla ahora',
    'chat.send': 'Enviar',
    'chat.voiceOn': 'Voz activada (lectura automática)',
    'chat.voiceOff': 'Voz silenciada',
    'chat.noSpeech': 'Tu navegador no soporta reconocimiento de voz (usa Chrome o Edge).',
    'chat.chip1': 'Resumen SOC',
    'chat.chip2': 'Cuentas huérfanas R01',
    'chat.chip3': 'Modelos de IA',
    'chat.chip4': 'Top cuentas críticas',
  },
  en: {
    'nav.group.soc': 'SOC Operations',
    'nav.group.itdr': 'Identities (ITDR / IAM)',
    'nav.group.ai': 'Artificial Intelligence',
    'nav.group.threats': 'Threat Management',
    'nav.group.soar': 'Automation & SOAR',
    'nav.group.gov': 'Governance & Audit',
    'nav.dashboard': 'Security Overview',
    'nav.identities': 'Identity Inventory',
    'nav.orphans': 'Orphan Accounts (R01)',
    'nav.excessive-privs': 'Excessive Privileges',
    'nav.directories': 'AD / LDAP Directories',
    'nav.ai-training-center': 'AI Training Center (MLOps)',
    'nav.findings': 'Security Findings',
    'nav.tickets': 'Remediation Tickets',
    'nav.rules': 'Detection Rules (R01–R06)',
    'nav.automation': 'n8n & LangFlow Workflows',
    'nav.reports': 'Report Center',
    'nav.audit': 'Audit Trail',
    'nav.policies': 'Policies & RBAC Roles',
    'header.online': 'FastAPI Online',
    'header.offline': 'Disconnected',
    'header.accounts': 'accounts',
    'header.updated': 'Updated:',
    'header.logout': 'Sign Out',
    'header.themeLight': 'Switch to Light Mode',
    'header.themeDark': 'Switch to Dark Mode',
    'header.langSwitch': 'Switch language to Spanish (ES)',
    'login.subtitle': 'AD Identity Governance & AI Risk Detection',
    'login.badge': 'VERIFIED SOC ACCESS · READ-ONLY',
    'login.title': 'Sign in to OrphanHunter',
    'login.desc': 'Select an RBAC profile or enter your credentials to audit Active Directory.',
    'login.email': 'Corporate email',
    'login.password': 'Password',
    'login.submit': 'Enter Command Center',
    'login.loading': 'Authenticating session...',
    'chat.title': 'SOC Assistant (Voice & Text)',
    'chat.subtitle': 'Connected to PostgreSQL · Read-Only Mode',
    'chat.welcome': 'Hello, I am the OrphanHunter SOC assistant. Type a question or click the microphone to query orphan accounts, excessive privileges, rules R01–R06, or ML models.',
    'chat.placeholder': 'Type your SOC query or use the microphone...',
    'chat.listening': 'Listening (EN)... speak now',
    'chat.send': 'Send',
    'chat.voiceOn': 'Voice output enabled',
    'chat.voiceOff': 'Voice output muted',
    'chat.noSpeech': 'Your browser does not support voice recognition (use Chrome or Edge).',
    'chat.chip1': 'SOC Summary',
    'chat.chip2': 'Orphan accounts R01',
    'chat.chip3': 'AI Models',
    'chat.chip4': 'Top critical accounts',
  },
}

interface LanguageContextValue {
  lang: Lang
  setLang: (l: Lang) => void
  toggleLang: () => void
  t: (key: string) => string
}

const LanguageContext = createContext<LanguageContextValue>({
  lang: 'es',
  setLang: () => {},
  toggleLang: () => {},
  t: (k) => k,
})

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Lang>(() => {
    const saved = localStorage.getItem('caso16_lang')
    return saved === 'en' ? 'en' : 'es'
  })

  const setLang = (l: Lang) => {
    setLangState(l)
    localStorage.setItem('caso16_lang', l)
    document.documentElement.setAttribute('lang', l)
  }

  const toggleLang = () => setLang(lang === 'es' ? 'en' : 'es')
  const t = (key: string) => DICT[lang][key] ?? DICT.es[key] ?? key

  return (
    <LanguageContext.Provider value={{ lang, setLang, toggleLang, t }}>
      {children}
    </LanguageContext.Provider>
  )
}

export const useLanguage = () => useContext(LanguageContext)

const ROLE_EN: Record<string, string> = {
  'Superadministrador': 'Super Administrator',
  'Administrador de seguridad': 'Security Administrator',
  'Analista de ciberseguridad': 'Cybersecurity Analyst',
  'Responsable de remediación': 'Remediation Owner',
  'Auditor': 'Auditor',
  'Usuario de consulta': 'Read-Only Viewer',
}

const RULE_TITLE_EN: Record<string, string> = {
  'Inactividad prolongada': 'Prolonged inactivity',
  'Privilegio administrativo sin justificación': 'Unjustified administrative privilege',
  'Cuenta administrativa duplicada': 'Duplicate administrative account',
  'Contraseña de servicio no expira': 'Service password never expires',
  'Privilegios inconsistentes': 'Inconsistent privileges',
  'Riesgo alto sin revisión': 'High risk without review',
}

const POLICY_EN: Record<string, { name: string; desc: string }> = {
  'POL-INACTIVITY-DAYS': {
    name: 'Account inactivity threshold',
    desc: 'Days without logon before classifying an account as inactive or orphan',
  },
  'POL-ADMIN-JUSTIFICATION': {
    name: 'Mandatory admin justification',
    desc: 'Require formal description or title for accounts with administrative privileges',
  },
  'POL-SERVICE-PWD-NEVER-EXPIRES': {
    name: 'Prohibit non-expiring service passwords',
    desc: 'Alert on SPN or service accounts with pwdNeverExpires enabled',
  },
  'POL-RISK-HIGH-THRESHOLD': {
    name: 'High risk threshold',
    desc: 'Minimum deterministic score to classify an identity as high risk',
  },
  'POL-RISK-CRITICAL-THRESHOLD': {
    name: 'Critical risk threshold',
    desc: 'Minimum deterministic score to classify an identity as critical risk',
  },
}

const UNIT_EN: Record<string, string> = {
  'días': 'days',
  'booleano': 'boolean',
  'puntos': 'points',
}

export function localizeRole(role: string, lang: Lang): string {
  if (lang !== 'en') return role
  return ROLE_EN[role] ?? role
}

export function localizeFindingTitle(title: string, lang: Lang): string {
  if (lang !== 'en') return title
  return RULE_TITLE_EN[title] ?? title
}

export function localizeTicketTitle(title: string, lang: Lang): string {
  if (lang !== 'en') return title
  let out = title
    .replace(/^Remediación:/i, 'Remediation:')
    .replace(/\(Hallazgo #(\d+)\)/gi, '(Finding #$1)')
  for (const [esText, enText] of Object.entries(RULE_TITLE_EN)) {
    out = out.replace(new RegExp(esText, 'gi'), enText)
  }
  return out
}

export function localizeTicketStatus(status: string, lang: Lang): string {
  if (lang !== 'en') return status
  const map: Record<string, string> = {
    'Abierto': 'Open',
    'En progreso': 'In Progress',
    'En Progreso': 'In Progress',
    'Resuelto': 'Resolved',
    'Cerrado': 'Closed',
  }
  return map[status] ?? status
}

export function localizePolicy(
  code: string,
  name: string,
  description: string,
  unit: string,
  lang: Lang
): { name: string; description: string; unit: string } {
  if (lang !== 'en') return { name, description, unit }
  const p = POLICY_EN[code]
  return {
    name: p?.name ?? name,
    description: p?.desc ?? description,
    unit: UNIT_EN[unit] ?? unit,
  }
}
