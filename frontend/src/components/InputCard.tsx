import { useEffect, useRef, type KeyboardEvent } from 'react'
import { MAX_INPUT } from '../lib/config'

export function InputCard({
  value,
  busy,
  preparing,
  cooldown,
  onChange,
  onSend,
  onStop,
}: {
  value: string
  busy: boolean
  /** True while the server is still fetching and embedding its data. */
  preparing: boolean
  /** Seconds until the user can ask again after hitting the rate limit. */
  cooldown: number
  onChange: (value: string) => void
  onSend: () => void
  onStop: () => void
}) {
  const ref = useRef<HTMLTextAreaElement>(null)

  // The card moves between the hero and the footer, so refocus when it mounts.
  // Touch screens are skipped: focusing would open the keyboard and cover the page.
  useEffect(() => {
    if (window.matchMedia('(pointer: fine)').matches) ref.current?.focus()
  }, [])

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      onSend()
    }
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        onSend()
      }}
      className="relative min-h-28 rounded-2xl border border-line bg-surface shadow-md transition focus-within:border-muted"
    >
      <textarea
        ref={ref}
        value={value}
        maxLength={MAX_INPUT}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={onKeyDown}
        placeholder="Type your question here ..."
        aria-label="Your question"
        className="block min-h-16 w-full resize-none bg-transparent p-4 text-base placeholder:text-faint focus:outline-none"
      />
      <div className="absolute right-2 bottom-2 flex items-center gap-2">
        {preparing ? (
          <span
            role="status"
            className="rounded-full border border-line bg-surface-hover px-3 py-1 text-xs text-muted"
          >
            Currently retrieving data, please wait.
          </span>
        ) : (
          <span className="text-xs text-faint">
            {cooldown > 0 ? `Try again in ${cooldown}s` : `${value.length}/${MAX_INPUT}`}
          </span>
        )}
        {busy ? (
          <button
            type="button"
            onClick={onStop}
            aria-label="Stop generating"
            className="flex h-8 w-8 items-center justify-center rounded-full bg-fg text-page transition hover:opacity-80"
          >
            <span className="h-3 w-3 rounded-sm bg-current" />
          </button>
        ) : (
          <button
            type="submit"
            disabled={!value.trim() || cooldown > 0 || preparing}
            aria-label="Send message"
            className="flex h-8 w-8 items-center justify-center rounded-full bg-fg p-2 text-page transition enabled:hover:opacity-80 disabled:cursor-not-allowed disabled:bg-line disabled:text-faint"
          >
            <svg viewBox="0 0 512 512" aria-hidden="true">
              <path
                fill="none"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="48"
                d="M112 244l144-144l144 144"
              />
              <path
                fill="none"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="48"
                d="M256 120v292"
              />
            </svg>
          </button>
        )}
      </div>
    </form>
  )
}
