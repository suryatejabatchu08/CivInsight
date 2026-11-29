import { useEffect, useRef, useState } from 'react'

export const speechLocale = (language) => `${language}-IN`

export default function VoiceInput({ disabled, language, onTranscript }) {
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const active = useRef(null)
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition

  useEffect(() => () => {
    active.current?.abort()
    active.current = null
  }, [])

  if (!Recognition) return null

  function toggle() {
    if (active.current) {
      active.current.stop()
      return
    }
    const recognition = new Recognition()
    active.current = recognition
    recognition.lang = speechLocale(language)
    recognition.onend = () => {
      if (active.current !== recognition) return
      active.current = null
      setListening(false)
    }
    recognition.onresult = (event) => {
      if (active.current === recognition) onTranscript(event.results[0][0].transcript)
    }
    recognition.onerror = (event) => {
      if (active.current === recognition && event.error !== 'aborted') {
        setError('Voice input is unavailable. Check microphone permission or type your message.')
      }
    }
    setError('')
    try {
      recognition.start()
      setListening(true)
    } catch {
      active.current = null
      setError('Voice input is unavailable. Type your message to continue.')
    }
  }

  return (
    <div className="self-start">
      <button className="action-secondary px-3! py-2! text-sm" onClick={toggle} type="button" disabled={disabled}>
        {listening ? 'Stop microphone' : 'Use microphone'}
      </button>
      {error && <p className="mt-2 text-sm text-muted" role="status">{error}</p>}
    </div>
  )
}
