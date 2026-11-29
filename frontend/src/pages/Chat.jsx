import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import ChatAnswer from '../components/chat/ChatAnswer.jsx'
import VoiceInput, { speechLocale } from '../components/chat/VoiceInput.jsx'
import { listLanguages, sendChatMessage } from '../services/chatApi.js'
import { getSchemeFilters } from '../services/schemesApi.js'

const limit = 2000
const suggestions = [
  'How much does PM-KISAN pay in a year?',
  'What documents are needed for Ujjwala Yojana?',
  'Who can apply for the Atal Pension Yojana?',
]
const fieldClass = 'min-w-0 w-full rounded-lg border border-line bg-white px-3 py-2.5 text-sm text-ink'

function conversationHistory(turns) {
  return turns.filter(({ response }) => response && response.status !== 'placeholder')
    .slice(-4)
    .flatMap(({ request, response }) => [
      { role: 'user', content: request.message },
      ...(response.answer ? [{ role: 'assistant', content: response.answer.slice(0, limit) }] : []),
    ])
}

export default function Chat() {
  const [parameters] = useSearchParams()
  const [draft, setDraft] = useState(() => (parameters.get('q') || '').slice(0, limit))
  const [language, setLanguage] = useState('en')
  const [languages, setLanguages] = useState([{ code: 'en', name: 'English' }])
  const [languageError, setLanguageError] = useState(false)
  const [facets, setFacets] = useState(null)
  const [state, setState] = useState('')
  const [category, setCategory] = useState('')
  const [turns, setTurns] = useState([])
  const [pending, setPending] = useState(false)
  const [voiceKey, setVoiceKey] = useState(0)
  const active = useRef(null)
  const nextTurn = useRef(0)
  const composer = useRef(null)
  const canSpeak = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window

  useEffect(() => {
    const controller = new AbortController()
    listLanguages(controller.signal).then(setLanguages).catch((error) => {
      if (error.name !== 'AbortError') setLanguageError(true)
    })
    getSchemeFilters(controller.signal).then(setFacets).catch(() => {})
    return () => {
      controller.abort()
      active.current?.abort()
      window.speechSynthesis?.cancel()
    }
  }, [])

  async function reply(id, request) {
    const controller = new AbortController()
    active.current = controller
    setPending(true)
    try {
      const response = await sendChatMessage(request, controller.signal)
      if (!controller.signal.aborted) {
        setTurns((current) => current.map((turn) => turn.id === id ? { ...turn, response, error: null } : turn))
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        const message = error.status ? error.message : 'Could not reach chat. Check your connection and retry.'
        setTurns((current) => current.map((turn) => turn.id === id ? { ...turn, error: message } : turn))
      }
    } finally {
      if (active.current === controller) {
        active.current = null
        setPending(false)
      }
    }
  }

  function send(event) {
    event.preventDefault()
    const message = draft.trim()
    if (!message || active.current) return
    const id = ++nextTurn.current
    const request = {
      message,
      language,
      filters: { ...(state.trim() && { state: state.trim() }), ...(category.trim() && { category: category.trim() }) },
      history: conversationHistory(turns),
    }
    setTurns((current) => [...current, { id, request }])
    setDraft('')
    void reply(id, request)
  }

  function retry(turn) {
    if (active.current) return
    setTurns((current) => current.map((item) => item.id === turn.id ? { ...item, error: null } : item))
    void reply(turn.id, turn.request)
  }

  function newChat() {
    active.current?.abort()
    active.current = null
    window.speechSynthesis?.cancel()
    setPending(false)
    setTurns([])
    setDraft('')
    setVoiceKey((current) => current + 1)
    composer.current?.focus()
  }

  function speak(text, answerLanguage) {
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text.replace(/\[\d+\]|[*#]/g, ''))
    utterance.lang = speechLocale(answerLanguage)
    window.speechSynthesis.speak(utterance)
  }

  return (
    <section className="py-7 sm:py-11" aria-labelledby="chat-title">
      <header className="mb-5 flex flex-wrap items-start justify-between gap-3 sm:mb-7">
        <div>
          <h1 className="page-title" id="chat-title">Scheme chat</h1>
          <p className="mt-2 max-w-xl text-muted">Ask about government scheme benefits, eligibility, and how to apply.</p>
        </div>
        <button className="action-secondary py-2! text-sm" type="button" onClick={newChat}
          disabled={!turns.length && !draft} aria-label="New chat">
          New chat
        </button>
      </header>

      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_15rem]">
        <div className="min-w-0 rounded-2xl border border-line bg-white">
          <div className="min-h-60 space-y-5 px-4 py-6 sm:px-6" role="log" aria-label="Chat messages">
            {turns.length === 0 && (
              <div className="mx-auto max-w-lg py-4 sm:py-8">
                <h2 className="text-lg font-semibold">What would you like to know?</h2>
                <div className="mt-4 grid gap-2">
                  {suggestions.map((question) => (
                    <button className="rounded-lg border border-line bg-surface px-3 py-2.5 text-left text-sm font-medium text-brand hover:bg-brand-tint"
                      key={question} type="button" onClick={() => { setDraft(question); composer.current?.focus() }}>
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {turns.map((turn) => (
              <article className="space-y-2" aria-label="Conversation turn" key={turn.id}>
                <p className="ml-auto w-fit max-w-[92%] whitespace-pre-wrap break-words rounded-2xl rounded-tr-sm bg-brand-tint px-4 py-3 text-ink"
                  lang={turn.request.language}>
                  <span className="sr-only">You: </span>{turn.request.message}
                </p>
                {turn.response && <ChatAnswer id={turn.id} response={turn.response} onSpeak={canSpeak ? speak : null} />}
                {turn.error && (
                  <div className="rounded-lg border border-line bg-surface px-4 py-3 text-sm">
                    <p role="alert">{turn.error}</p>
                    <button className="text-link mt-2 font-semibold" type="button" disabled={pending} onClick={() => retry(turn)}>Retry</button>
                  </div>
                )}
                {!turn.response && !turn.error && <p className="px-2 text-sm text-muted" role="status">Looking up schemes and preparing an answer…</p>}
              </article>
            ))}
          </div>

          <form className="border-t border-line px-4 py-4 sm:px-6" onSubmit={send}>
            <label className="mb-2 block text-sm font-semibold" htmlFor="chat-message">Your question</label>
            <textarea className={fieldClass + ' resize-y leading-relaxed'} id="chat-message" ref={composer}
              maxLength={limit} rows={2} value={draft} onChange={(event) => setDraft(event.target.value)} />
            <div className="mt-2 flex flex-wrap items-start justify-between gap-2">
              <VoiceInput key={voiceKey + language} language={language} disabled={pending}
                onTranscript={(transcript) => { setDraft(transcript.slice(0, limit)); composer.current?.focus() }} />
              <button className="action-primary ml-auto py-2! text-sm disabled:cursor-not-allowed disabled:opacity-50"
                type="submit" disabled={!draft.trim() || pending}>
                Send question
              </button>
            </div>
          </form>
        </div>

        <aside className="order-first min-w-0 rounded-2xl border border-line bg-white p-4 lg:order-last" aria-label="Chat preferences">
          <h2 className="mb-3 font-semibold">Language and filters</h2>
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-1">
            <label className="grid gap-1.5 text-sm font-medium">
              Language
              <select className={fieldClass} value={language} onChange={(event) => setLanguage(event.target.value)}>
                {languages.map(({ code, name }) => <option key={code} value={code}>{name}</option>)}
              </select>
            </label>
            <label className="grid gap-1.5 text-sm font-medium">
              State
              <input className={fieldClass} list="chat-states" placeholder="All states" maxLength={120}
                value={state} onChange={(event) => setState(event.target.value)} />
              <datalist id="chat-states">{facets?.states.map((value) => <option key={value} value={value} />)}</datalist>
            </label>
            <label className="grid gap-1.5 text-sm font-medium">
              Category
              <input className={fieldClass} list="chat-categories" placeholder="All categories" maxLength={120}
                value={category} onChange={(event) => setCategory(event.target.value)} />
              <datalist id="chat-categories">{facets?.categories.map((value) => <option key={value} value={value} />)}</datalist>
            </label>
          </div>
          {languageError && <p className="mt-3 text-sm text-muted">The language list is unavailable. You can still use English.</p>}
        </aside>
      </div>
    </section>
  )
}
