import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Keeps a scroll container pinned to the bottom while `trigger` changes,
 * unless the user has scrolled up to read earlier messages.
 */
export function useAutoScroll(trigger: unknown) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const pinned = useRef(true)
  const [atBottom, setAtBottom] = useState(true)

  const scrollToBottom = useCallback(() => {
    const el = scrollRef.current
    if (el) el.scrollTo({ top: el.scrollHeight })
  }, [])

  useEffect(() => {
    if (pinned.current) scrollToBottom()
  }, [trigger, scrollToBottom])

  const onScroll = useCallback(() => {
    const el = scrollRef.current
    if (!el) return
    const near = el.scrollHeight - el.scrollTop - el.clientHeight < 40
    pinned.current = near
    setAtBottom(near)
  }, [])

  /** Re-pin and jump to the bottom, e.g. after the user sends a message. */
  const pin = useCallback(() => {
    pinned.current = true
    scrollToBottom()
  }, [scrollToBottom])

  return { scrollRef, atBottom, onScroll, pin }
}
