import React, { useState, useRef, useEffect } from 'react'
import { MessageSquare, Mic, MicOff, Send, Volume2, VolumeX, X, Bot, User } from 'lucide-react'
import { useLanguage } from '../../i18n'
import { UserProfile } from '../../types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1').replace(/\/$/, '')

interface ChatMessage {
  id: string
  sender: 'bot' | 'user'
  text: string
  channel: 'text' | 'voice'
  time: string
}

interface SocChatbotProps {
  user: UserProfile
  onAfterInteraction?: () => void
}

export const SocChatbot: React.FC<SocChatbotProps> = ({ user, onAfterInteraction }) => {
  const { lang, t } = useLanguage()
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [listening, setListening] = useState(false)
  const [voiceOutput, setVoiceOutput] = useState(true)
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
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, open])

  const speak = (text: string) => {
    if (!voiceOutput || typeof window === 'undefined' || !('speechSynthesis' in window)) return
    try {
      window.speechSynthesis.cancel()
      const utter = new SpeechSynthesisUtterance(text)
      utter.lang = lang === 'en' ? 'en-US' : 'es-ES'
      utter.rate = 1.02
      window.speechSynthesis.speak(utter)
    } catch {
      // Ignore speech synthesis errors on headless browsers
    }
  }

  const sendMessage = async (rawText: string, channel: 'text' | 'voice' = 'text') => {
    const clean = rawText.trim()
    if (!clean || loading) return
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, sender: 'user', text: clean, channel, time: now }])
    setInput('')
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: clean,
          lang,
          channel,
          actor: user.email || 'analyst@demo.local',
          role: user.role || 'Analista de ciberseguridad',
        }),
      })
      const data = await res.json()
      const replyText = data.reply || (lang === 'en' ? 'No response from SOC backend.' : 'Sin respuesta del backend SOC.')
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          text: replyText,
          channel,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ])
      speak(replyText)
      onAfterInteraction?.()
    } catch {
      const errText =
        lang === 'en'
          ? 'Could not reach FastAPI /api/v1/chat. Verify backend container is running.'
          : 'No se pudo conectar con FastAPI /api/v1/chat. Verifica que el contenedor API esté activo.'
      setMessages((prev) => [
        ...prev,
        { id: `e-${Date.now()}`, sender: 'bot', text: errText, channel: 'text', time: now },
      ])
    } finally {
      setLoading(false)
    }
  }

  const toggleVoiceInput = () => {
    if (listening) {
      recognitionRef.current?.stop()
      setListening(false)
      return
    }
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    if (!SpeechRec) {
      setMessages((prev) => [
        ...prev,
        {
          id: `ns-${Date.now()}`,
          sender: 'bot',
          text: t('chat.noSpeech'),
          channel: 'text',
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ])
      return
    }
    const rec = new SpeechRec()
    rec.lang = lang === 'en' ? 'en-US' : 'es-ES'
    rec.interimResults = false
    rec.maxAlternatives = 1
    rec.onstart = () => setListening(true)
    rec.onend = () => setListening(false)
    rec.onerror = () => setListening(false)
    rec.onresult = (event: any) => {
      const transcript = event.results?.[0]?.[0]?.transcript || ''
      if (transcript.trim()) {
        sendMessage(transcript, 'voice')
      }
    }
    recognitionRef.current = rec
    rec.start()
  }

  const quickChips = [t('chat.chip1'), t('chat.chip2'), t('chat.chip3'), t('chat.chip4')]

  return (
    <div style={{ position: 'fixed', bottom: '22px', right: '22px', zIndex: 1200 }}>
      {!open ? (
        <button
          onClick={() => setOpen(true)}
          aria-label={t('chat.title')}
          title={t('chat.title')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '12px 16px',
            borderRadius: '999px',
            border: '1px solid var(--border)',
            background: 'var(--primary)',
            color: '#fff',
            fontWeight: 600,
            fontSize: '13px',
            cursor: 'pointer',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.28)',
          }}
        >
          <MessageSquare size={18} />
          <span>{lang === 'en' ? 'SOC Assistant' : 'Chatbot SOC'}</span>
        </button>
      ) : (
        <div
          style={{
            width: '370px',
            maxWidth: 'calc(100vw - 32px)',
            height: '500px',
            maxHeight: 'calc(100vh - 80px)',
            display: 'flex',
            flexDirection: 'column',
            borderRadius: '14px',
            border: '1px solid var(--border)',
            background: 'var(--surface)',
            color: 'var(--foreground)',
            boxShadow: '0 16px 40px rgba(0, 0, 0, 0.35)',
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
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Bot size={18} style={{ color: 'var(--primary)' }} />
              <div>
                <div style={{ fontWeight: 700, fontSize: '13px' }}>{t('chat.title')}</div>
                <div style={{ fontSize: '10.5px', color: 'var(--muted-foreground)' }}>{t('chat.subtitle')}</div>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <button
                className="header-icon-btn"
                onClick={() => {
                  const next = !voiceOutput
                  setVoiceOutput(next)
                  if (!next && 'speechSynthesis' in window) window.speechSynthesis.cancel()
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
                  maxWidth: '86%',
                  padding: '9px 12px',
                  borderRadius: '12px',
                  fontSize: '12.5px',
                  lineHeight: 1.45,
                  background: m.sender === 'user' ? 'var(--primary)' : 'var(--surface-elevated)',
                  color: m.sender === 'user' ? '#fff' : 'var(--foreground)',
                  border: m.sender === 'bot' ? '1px solid var(--border)' : 'none',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '3px', fontSize: '10px', opacity: 0.78 }}>
                  {m.sender === 'user' ? <User size={11} /> : <Bot size={11} />}
                  <span>{m.sender === 'user' ? (m.channel === 'voice' ? '🎙️ Voz' : user.username) : 'OrphanHunter AI'}</span>
                  <span>·</span>
                  <span>{m.time}</span>
                </div>
                <div>{m.text}</div>
              </div>
            ))}
            {loading && (
              <div style={{ fontSize: '11.5px', color: 'var(--muted-foreground)', fontStyle: 'italic' }}>
                {lang === 'en' ? 'Querying PostgreSQL telemetry...' : 'Consultando telemetría en PostgreSQL...'}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Quick chips */}
          <div
            style={{
              padding: '6px 10px',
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
                onClick={() => sendMessage(chip, 'text')}
                style={{
                  fontSize: '11px',
                  padding: '3px 8px',
                  borderRadius: '999px',
                  border: '1px solid var(--border)',
                  background: 'var(--surface-elevated)',
                  color: 'var(--foreground)',
                  cursor: 'pointer',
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
              sendMessage(input, 'text')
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
              title={listening ? t('chat.listening') : 'Micrófono / Voice input'}
              style={{
                padding: '8px',
                borderRadius: '8px',
                border: '1px solid var(--border)',
                background: listening ? 'var(--destructive)' : 'var(--surface)',
                color: listening ? '#fff' : 'var(--foreground)',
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
              style={{
                padding: '8px 10px',
                borderRadius: '8px',
                border: 'none',
                background: 'var(--primary)',
                color: '#fff',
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
