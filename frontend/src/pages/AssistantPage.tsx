import { useEffect, useRef, useState } from 'react'
import { Bot, LockKeyhole, Send, Sparkles, UserRound } from 'lucide-react'
import { AnimatePresence, motion } from 'framer-motion'
import Markdown from 'react-markdown'
import { chatWithAssistant, getApiErrorMessage, getAssistantProvider, type AssistantProvider } from '@/utils/api'
import { SectionHeader } from '@/components/ui/ResultCard'
import { spring } from '@/components/ui/motion'

const prompts = ['How do I spot a fake UPI collect request?', 'I clicked a phishing link. What should I do now?', 'How can I verify a suspicious email sender?']
type Message = { id: number; role: 'assistant' | 'user'; text: string }

export default function AssistantPage() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState('')
  const [provider, setProvider] = useState<AssistantProvider>()
  const [reconnecting, setReconnecting] = useState(false)
  const nextId = useRef(0)
  const inFlight = useRef(false)
  const log = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    let timer: number | undefined
    async function connect() {
      try {
        const value = await getAssistantProvider(controller.signal)
        if (controller.signal.aborted) return
        setProvider(value)
        setReconnecting(false)
      } catch {
        if (controller.signal.aborted) return
        setReconnecting(true)
        timer = window.setTimeout(() => void connect(), 3000)
      }
    }
    void connect()
    return () => {
      controller.abort()
      window.clearTimeout(timer)
    }
  }, [])

  useEffect(() => {
    const panel = log.current
    if (panel) panel.scrollTop = panel.scrollHeight
  }, [messages, loading])

  async function send(value: string, resend = false) {
    const text = value.trim()
    if (!text || !provider || inFlight.current) return
    inFlight.current = true
    setError('')
    setLoading(true)
    if (!resend) {
      const id = nextId.current++
      setMessages(previous => [...previous, { id, text, role: 'user' }])
      setInput('')
    }
    try {
      const reply = await chatWithAssistant(text)
      const id = nextId.current++
      setMessages(previous => [...previous, { id, text: reply, role: 'assistant' }])
      setRetry('')
    } catch (failure) {
      setRetry(text)
      setError(getApiErrorMessage(failure, 'The assistant is unavailable. Try again in a moment.'))
    } finally {
      inFlight.current = false
      setLoading(false)
    }
  }

  return <div className="assistant-page">
    <SectionHeader icon={<Bot />} title="AI Scam Advisor" desc="Ask about a suspicious message, payment request, or online encounter." section="SUPPORT" />
    <section className="surface chat">
      <div className="card-heading"><span className="small-icon"><Bot size={19} /></span><div><h2>FraDec Assistant</h2><p role="status">{provider ? (provider === 'gemini' ? 'Powered by Google Gemini' : 'Powered by Ollama') : reconnecting ? 'Reconnecting to FraDec…' : 'Connecting to FraDec…'}</p></div></div>
      <div className="chat-log" role="log" aria-label="Conversation" ref={log} tabIndex={0}>
        {!messages.length && <div className="chat-empty"><span className="small-icon"><Sparkles size={24} /></span><h3>What looks suspicious?</h3><p>Describe what happened and get practical steps for checking it.</p></div>}
        <AnimatePresence initial={false}>
          {messages.map(message => <motion.div className={'message-row ' + message.role} key={message.id} initial={{ opacity: 0, y: 9 }} animate={{ opacity: 1, y: 0 }} transition={spring}>
            <span className="chat-avatar">{message.role === 'assistant' ? <Bot size={17} /> : <UserRound size={17} />}</span>
            <div className="message-bubble"><span className="sr-only">{message.role === 'assistant' ? 'Assistant: ' : 'You: '}</span>
              {message.role === 'assistant' ? <Markdown skipHtml disallowedElements={['img']} components={{ a: props => <a href={props.href} target="_blank" rel="noopener noreferrer">{props.children}</a> }}>{message.text}</Markdown> : <p>{message.text}</p>}
            </div>
          </motion.div>)}
          {loading && <motion.div key="thinking" className="message-row assistant" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}><span className="chat-avatar"><Bot size={17} /></span><div className="typing" role="status"><span className="sr-only">Assistant is thinking</span><i /><i /><i /></div></motion.div>}
        </AnimatePresence>
      </div>
      {error && <div className="form-error chat-error" role="alert">{error}<button type="button" className="text-button" onClick={() => void send(retry, true)}>Retry</button></div>}
      <div className="chat-prompts" aria-label="Suggested questions">{prompts.map(prompt => <button key={prompt} type="button" className="chip" disabled={loading || !provider} onClick={() => void send(prompt)}><Sparkles size={13} />{prompt}</button>)}</div>
      <form className="chat-form" onSubmit={event => { event.preventDefault(); void send(input) }}>
        <label className="sr-only" htmlFor="chat-input">Your question</label><input id="chat-input" className="input" value={input} maxLength={8000} placeholder="Ask a safety question…" onChange={event => setInput(event.target.value)} />
        <motion.button className="primary-button" type="submit" aria-label="Send message" disabled={loading || !provider || !input.trim()} whileTap={{ scale: 0.96 }} transition={spring}><Send size={18} /></motion.button>
      </form>
      <p className="chat-privacy"><LockKeyhole size={14} /> {provider === 'gemini' ? 'Chat messages go to Google Gemini. Remove personal details, passwords, OTPs and card information.' : 'Keep passwords, OTPs and card information out of chat.'}</p>
    </section>
  </div>
}
