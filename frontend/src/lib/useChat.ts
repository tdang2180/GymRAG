import { useCallback, useEffect, useRef, useState } from 'react'
import { askQuestion } from './stream'
import type { Message } from './types'

const formatTime = () =>
  new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })

/** Holds the conversation and streams each answer into the last message. */
export function useChat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [busy, setBusy] = useState(false)
  // Seconds left before the user may ask again after hitting the rate limit.
  const [cooldown, setCooldown] = useState(0)
  const abortRef = useRef<AbortController | null>(null)
  const nextId = useRef(1)

  useEffect(() => {
    if (cooldown <= 0) return
    const timer = setTimeout(() => setCooldown((c) => c - 1), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  const updateMessage = useCallback(
    (id: number, patch: (m: Message) => Message) => {
      setMessages((prev) => prev.map((m) => (m.id === id ? patch(m) : m)))
    },
    [],
  )

  /** Returns false when the question was ignored (empty, busy, or cooling down). */
  const send = useCallback(
    (question: string): boolean => {
      const q = question.trim()
      if (!q || busy || cooldown > 0) return false

      const userId = nextId.current++
      const assistantId = nextId.current++
      setMessages((prev) => [
        ...prev,
        { id: userId, role: 'user', text: q, time: formatTime() },
        {
          id: assistantId,
          role: 'assistant',
          text: '',
          streaming: true,
          time: formatTime(),
        },
      ])
      setBusy(true)

      const controller = new AbortController()
      abortRef.current = controller

      void askQuestion(
        q,
        {
          onSources: (sources) =>
            updateMessage(assistantId, (m) => ({ ...m, sources })),
          onToken: (text) =>
            updateMessage(assistantId, (m) => ({ ...m, text: m.text + text })),
          onDone: () =>
            updateMessage(assistantId, (m) => ({ ...m, streaming: false })),
          onError: (message) =>
            updateMessage(assistantId, (m) => ({
              ...m,
              text: message,
              error: true,
              streaming: false,
            })),
          onRateLimited: (seconds) => {
            setCooldown(seconds)
            updateMessage(assistantId, (m) => ({
              ...m,
              text: `You've hit the rate limit. Try again in ${seconds} ${
                seconds === 1 ? 'second' : 'seconds'
              }.`,
              error: true,
              streaming: false,
            }))
          },
        },
        controller.signal,
      ).then(() => {
        // Covers a stopped stream and one that ended without a done event.
        updateMessage(assistantId, (m) => ({ ...m, streaming: false }))
        // Skip if a newer request has already replaced this one.
        if (abortRef.current === controller) {
          setBusy(false)
          abortRef.current = null
        }
      })

      return true
    },
    [busy, cooldown, updateMessage],
  )

  const stop = useCallback(() => abortRef.current?.abort(), [])

  const reset = useCallback(() => {
    abortRef.current?.abort()
    setMessages([])
    setBusy(false)
  }, [])

  return { messages, busy, cooldown, send, stop, reset }
}
