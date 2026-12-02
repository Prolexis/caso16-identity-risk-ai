import React, { useState, useRef, useEffect } from 'react'
import { MessageSquare, Mic, MicOff, Send, Volume2, VolumeX, X, Bot, User, Sparkles, CheckCircle2, Square } from 'lucide-react'
import { Lang, useLanguage } from '../../i18n'
import { ThemeMode, UserProfile } from '../../types'
import { API_BASE_URL, ensureCsrfToken, getChatHistory } from '../../services/api'

interface ChatMessage {
  id: string
  sender: 'bot' | 'user'
  text: string
  channel: 'text' | 'voice'
  time: string
  provider?: string | null
  action?: string | null
}

interface SocChatbotProps {
  user: UserProfile
  onAfterInteraction?: () => void
  onSetTheme?: (theme: ThemeMode) => void
  onSetLang?: (lang: Lang) => void
}

const ALLOWED_ACTIONS = new Set(['set_theme_dark', 'set_theme_light', 'set_lang_es', 'set_lang_en'])

export const SocChatbot: React.FC<SocChatbotProps> = ({
  user,
  onAfterInteraction,
  onSetTheme,
  onSetLang,
}) => {
  const { lang, setLang, t } = useLanguage()
  const en = lang === 'en'
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [listening, setListening] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [voiceOutput, setVoiceOutput] = useState(true)
  const [interimTranscript, setInterimTranscript] = useState('')
  const [historyLoaded, setHistoryLoaded] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>(() => [
    {
      id: 'welcome',
      sender: 'bot',
      text: t('chat.welcome'),
      channel: 'text',
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ])
  const endRef = useRef<HTMLDivElement | null>(null)
  const recognitionRef = useRef<any>(null)

  useEffect(() => {
    setMessages((prev) =>
      prev.length === 1 && prev[0].id === 'welcome'
        ? [{ ...prev[0], text: t('chat.welcome') }]
        : prev
    )
  }, [lang])

  useEffect(() => {
    if (!open) {
      recognitionRef.current?.stop()
      setListening(false)
      setInterimTranscript('')
      return
    }
    if (historyLoaded) return
    setHistoryLoaded(true)
    const actorEmail = user.email || 'analyst@demo.local'
    void getChatHistory(actorEmail, 30)
      .then((res) => {
        if (res.items && res.items.length > 0) {
          const mapped: ChatMessage[] = res.items.map((item) => ({
            id: `hist-${item.id}`,
            sender: item.sender,
            text: item.message,
            channel: item.channel,
            provider: item.provider,
            action: item.action,
            time: new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          }))
          setMessages(mapped)
        }
      })
      .catch(() => {
        // Keep welcome message if backend is offline
      })
  }, [open, historyLoaded, user.email])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, open, interimTranscript])

  const stopSpeaking = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    setSpeaking(false)
  }

  const speak = (text: string, targetLang: Lang = lang) => {
    if (!voiceOutput || typeof window === 'undefined' || !('speechSynthesis' in window)) return
    try {
      window.speechSynthesis.cancel()
      const utter = new SpeechSynthesisUtterance(text)
      utter.lang = targetLang === 'en' ? 'en-US' : 'es-ES'
      utter.rate = 1.02
      utter.onstart = () => setSpeaking(true)
      utter.onend = () => setSpeaking(false)
      utter.onerror = () => setSpeaking(false)
      window.speechSynthesis.speak(utter)
    } catch {
      setSpeaking(false)
    }
  }

  const executeAllowedAction = (action?: string | null): Lang => {
    if (!action || !ALLOWED_ACTIONS.has(action)) return lang
    if (action === 'set_theme_dark') {
      onSetTheme?.('dark')
      return lang
    }
    if (action === 'set_theme_light') {
      onSetTheme?.('light')
      return lang
    }
    if (action === 'set_lang_en') {
      if (onSetLang) onSetLang('en')
      else setLang('en')
      return 'en'
    }
    if (action === 'set_lang_es') {
      if (onSetLang) onSetLang('es')
      else setLang('es')
      return 'es'
    }
    return lang
  }

  const pushBotNotice = (text: string) => {
    setMessages((prev) => [
      ...prev,
      {
        id: `notice-${Date.now()}`,
        sender: 'bot',
        text,
        channel: 'text',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ])
  }

  const sendMessage = async (rawText: string, channel: 'text' | 'voice' = 'text') => {
    const clean = rawText.trim()
    if (!clean || loading) return
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, sender: 'user', text: clean, channel, time: now }])
    setInput('')
    setInterimTranscript('')
    setLoading(true)
    try {
      const csrf = await ensureCsrfToken()
      const res = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          ...(csrf ? { 'X-CSRF-Token': csrf } : {}),
        },
        body: JSON.stringify({
          message: clean,
          lang,
          channel,
          actor: user.email || 'analyst@demo.local',
          role: user.role || 'Analista de ciberseguridad',
        }),
      })
      const data = await res.json()
      const nextLang = executeAllowedAction(data.action)
      const replyText =
        data.reply || (nextLang === 'en' ? 'No response from SOC backend.' : 'Sin respuesta del backend SOC.')
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          text: replyText,
          channel,
          provider: data.provider || null,
          action: data.action || null,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ])
      speak(replyText, nextLang)
      onAfterInteraction?.()
    } catch {
      pushBotNotice(
        en
          ? 'Could not reach FastAPI /api/v1/chat. Verify backend is running.'
          : 'No se pudo conectar con FastAPI /api/v1/chat. Verifica que el backend esté activo.'
      )
    } finally {
      setLoading(false)
    }
  }

  const toggleVoiceInput = () => {
    if (listening) {
      recognitionRef.current?.stop()
      setListening(false)
      setInterimTranscript('')
      return
    }
    stopSpeaking()
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    if (!SpeechRec) {
      pushBotNotice(t('chat.noSpeech'))
      return
    }
    try {
      const rec = new SpeechRec()
      rec.lang = en ? 'en-US' : 'es-ES'
      rec.interimResults = true
      rec.maxAlternatives = 1
      rec.onstart = () => {
        setListening(true)
        setInterimTranscript('')
      }
      rec.onend = () => {
        setListening(false)
      }
      rec.onerror = (ev: any) => {
        setListening(false)
        setInterimTranscript('')
        const code = ev?.error
        if (code === 'not-allowed' || code === 'service-not-allowed') {
          pushBotNotice(en ? 'Microphone permission denied. Allow mic access in browser settings.' : 'Permiso de micrófono denegado. Habilita el micrófono en tu navegador.')
        } else if (code === 'audio-capture') {
          pushBotNotice(en ? 'No microphone device detected.' : 'No se detectó ningún dispositivo de micrófono.')
        } else if (code === 'no-speech') {
          pushBotNotice(en ? 'No speech detected. Try speaking closer to the microphone.' : 'No se detectó voz. Intenta hablar más cerca del micrófono.')
        } else if (code === 'network') {
          pushBotNotice(en ? 'Speech recognition network error.' : 'Error de red en el servicio de reconocimiento de voz.')
        }
      }
      rec.onresult = (event: any) => {
        let finalText = ''
        let interim = ''
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const piece = event.results[i][0]?.transcript || ''
          if (event.results[i].isFinal) finalText += piece
          else interim += piece
        }
        if (interim) {
          setInterimTranscript(interim)
          setInput(interim)
        }
        if (finalText.trim()) {
          setInterimTranscript('')
          setInput(finalText.trim())
          void sendMessage(finalText.trim(), 'voice')
        }
      }
      recognitionRef.current = rec
      rec.start()
    } catch {
      setListening(false)
      pushBotNotice(en ? 'Could not initialize microphone.' : 'No se pudo inicializar el micrófono.')
    }
  }

  const quickChips = en
    ? ['Analyze risks', 'Light mode', 'Dark mode', 'Switch to Spanish', 'View findings']
    : ['Analizar riesgos', 'Modo claro', 'Modo oscuro', 'Cambia a inglés', 'Ver hallazgos']

  return (
    <div style={{ position: 'fixed', bottom: '20px', right: '20px', zIndex: 1200 }}>
      {!open ? (
        <button
          onClick={() => setOpen(true)}
          aria-label={t('chat.title')}
          title={t('chat.title')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '11px 16px',
            borderRadius: '999px',
            border: '1px solid var(--border-highlight)',
            background: 'linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%)',
            color: 'var(--primary-foreground)',
            fontWeight: 700,
            fontSize: '13px',
            cursor: 'pointer',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.28)',
          }}
        >
          <Sparkles size={15} />
          <span>{en ? 'SOC AI Assistant' : 'Asistente SOC IA'}</span>
        </button>
      ) : (
        <div
          style={{
            width: '390px',
            maxWidth: 'calc(100vw - 24px)',
            height: '530px',
            maxHeight: 'calc(100vh - 80px)',
            display: 'flex',
            flexDirection: 'column',
            borderRadius: '16px',
            border: '1px solid var(--border)',
            background: 'var(--surface)',
            color: 'var(--foreground)',
            boxShadow: '0 20px 48px rgba(0, 0, 0, 0.38)',
            overflow: 'hidden',
          }}
        >
          {/* Header */}
          <div
            style={{
              padding: '12px 14px',
              background: 'var(--surface-elevated)',
              borderBottom: '1px solid var(--border)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '9px' }}>
              <div
                style={{
                  width: '30px',
                  height: '30px',
                  borderRadius: '9px',
                  background: 'var(--primary-glow)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'var(--primary)',
                }}
              >
                <Bot size={17} />
              </div>
              <div>
                <div style={{ fontWeight: 700, fontSize: '13px' }}>{t('chat.title')}</div>
                <div style={{ fontSize: '10.5px', color: 'var(--muted-foreground)' }}>
                  Gemini AI · PostgreSQL · {lang.toUpperCase()}
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              {speaking && (
                <button
                  className="header-icon-btn"
                  onClick={stopSpeaking}
                  title={en ? 'Stop voice output' : 'Detener voz'}
                  aria-label={en ? 'Stop speaking' : 'Detener voz'}
                  style={{ color: 'var(--destructive)' }}
                >
                  <Square size={13} />
                </button>
              )}
              <button
                className="header-icon-btn"
                onClick={() => {
                  const next = !voiceOutput
                  setVoiceOutput(next)
                  if (!next) stopSpeaking()
                }}
                title={voiceOutput ? t('chat.voiceOn') : t('chat.voiceOff')}
              >
                {voiceOutput ? <Volume2 size={14} /> : <VolumeX size={14} />}
              </button>
              <button className="header-icon-btn" onClick={() => setOpen(false)} aria-label="Close">
                <X size={15} />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div
            style={{
              flex: 1,
              overflowY: 'auto',
              padding: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '10px',
            }}
          >
            {messages.map((m) => (
              <div
                key={m.id}
                style={{
                  alignSelf: m.sender === 'user' ? 'flex-end' : 'flex-start',
                  maxWidth: '88%',
                  padding: '9px 12px',
                  borderRadius: '12px',
                  fontSize: '12.5px',
                  lineHeight: 1.48,
                  background: m.sender === 'user' ? 'var(--primary)' : 'var(--surface-elevated)',
                  color: m.sender === 'user' ? 'var(--primary-foreground)' : 'var(--foreground)',
                  border: m.sender === 'bot' ? '1px solid var(--border)' : 'none',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px', fontSize: '10px', opacity: 0.8 }}>
                  {m.sender === 'user' ? <User size={11} /> : <Bot size={11} />}
                  <span>{m.sender === 'user' ? (m.channel === 'voice' ? (en ? '🎙️ Voice' : '🎙️ Voz') : user.username) : 'OrphanHunter AI'}</span>
                  <span>·</span>
                  <span>{m.time}</span>
                  {m.provider && m.sender === 'bot' && (
                    <span style={{ marginLeft: 'auto', fontWeight: 700, opacity: 0.9 }}>
                      {m.provider.startsWith('gemini') ? '✦ Gemini' : m.provider === 'command-whitelist' ? '⚡ CMD' : '● SOC'}
                    </span>
                  )}
                </div>
                <div>{m.text}</div>
                {m.action && (
                  <div style={{ marginTop: '5px', display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '10px', fontWeight: 700, color: 'var(--success)' }}>
                    <CheckCircle2 size={11} /> {m.action}
                  </div>
                )}
              </div>
            ))}
            {listening && (
              <div style={{ fontSize: '11.5px', color: 'var(--destructive)', fontWeight: 600 }}>
                🎙️ {t('chat.listening')} {interimTranscript ? `"${interimTranscript}"` : ''}
              </div>
            )}
            {loading && (
              <div style={{ fontSize: '11.5px', color: 'var(--muted-foreground)', fontStyle: 'italic' }}>
                {en ? 'Processing with Gemini AI & PostgreSQL...' : 'Procesando con Gemini AI y PostgreSQL...'}
              </div>
            )}
            {speaking && (
              <div style={{ fontSize: '11px', color: 'var(--primary)', fontWeight: 600 }}>
                🔊 {en ? 'Speaking response...' : 'Reproduciendo respuesta por voz...'}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Quick chips */}
          <div
            style={{
              padding: '7px 10px',
              display: 'flex',
              flexWrap: 'wrap',
              gap: '5px',
              borderTop: '1px solid var(--border)',
              background: 'var(--surface)',
            }}
          >
            {quickChips.map((chip) => (
              <button
                key={chip}
                onClick={() => void sendMessage(chip, 'text')}
                style={{
                  fontSize: '11px',
                  padding: '4px 9px',
                  borderRadius: '999px',
                  border: '1px solid var(--border)',
                  background: 'var(--surface-elevated)',
                  color: 'var(--foreground)',
                  cursor: 'pointer',
                  fontWeight: 500,
                }}
              >
                {chip}
              </button>
            ))}
          </div>

          {/* Input bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void sendMessage(input, 'text')
            }}
            style={{
              padding: '10px',
              borderTop: '1px solid var(--border)',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'var(--surface-elevated)',
            }}
          >
            <button
              type="button"
              onClick={toggleVoiceInput}
              title={listening ? t('chat.listening') : (en ? 'Voice input (microphone)' : 'Entrada por voz (micrófono)')}
              aria-label={listening ? t('chat.listening') : (en ? 'Voice input' : 'Entrada por voz')}
              style={{
                padding: '8px',
                borderRadius: '8px',
                border: '1px solid var(--border)',
                background: listening ? 'var(--destructive)' : 'var(--surface)',
                color: listening ? 'var(--destructive-foreground)' : 'var(--foreground)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
              }}
            >
              {listening ? <MicOff size={15} /> : <Mic size={15} />}
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={listening ? t('chat.listening') : t('chat.placeholder')}
              style={{
                flex: 1,
                padding: '8px 10px',
                borderRadius: '8px',
                border: '1px solid var(--border)',
                background: 'var(--surface)',
                color: 'var(--foreground)',
                fontSize: '12.5px',
                outline: 'none',
              }}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              title={t('chat.send')}
              aria-label={t('chat.send')}
              style={{
                padding: '8px 11px',
                borderRadius: '8px',
                border: 'none',
                background: 'var(--primary)',
                color: 'var(--primary-foreground)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                opacity: loading || !input.trim() ? 0.55 : 1,
              }}
            >
              <Send size={15} />
            </button>
          </form>
        </div>
      )}
    </div>
  )
}
