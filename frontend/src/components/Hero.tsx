import type { ReactNode } from 'react'
import { SUGGESTIONS } from '../lib/config'
import { Disclaimer } from './Disclaimer'

export function Hero({
  onPick,
  disabled,
  children,
}: {
  onPick: (question: string) => void
  /** True while the rate limit is cooling down or the server is still preparing. */
  disabled: boolean
  children: ReactNode
}) {
  return (
    <div>
      <p className="mb-6 text-lg leading-tight tracking-tight">
        Feel free to ask anything, or pick one of the common questions below:
      </p>

      <div className="mb-6 flex w-full flex-col gap-3 text-base sm:flex-row">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => onPick(s)}
            disabled={disabled}
            className="group relative grow rounded-xl border border-line bg-surface p-4 pb-7 text-left shadow-sm transition-all duration-300 enabled:hover:-translate-y-px enabled:hover:border-faint enabled:hover:bg-surface-hover enabled:hover:shadow-md disabled:cursor-not-allowed disabled:opacity-50"
          >
            {s}
            <svg
              className="absolute right-2 bottom-2 h-4 -translate-x-4 text-muted opacity-0 transition-all duration-300 group-enabled:group-hover:translate-x-0 group-enabled:group-hover:opacity-100"
              viewBox="0 0 16 16"
              aria-hidden="true"
            >
              <path
                d="M2 8a.75.75 0 0 1 .75-.75h8.787L8.25 4.309a.75.75 0 0 1 1-1.118L14 7.441a.75.75 0 0 1 0 1.118l-4.75 4.25a.75.75 0 1 1-1-1.118l3.287-2.941H2.75A.75.75 0 0 1 2 8z"
                fill="currentColor"
              />
            </svg>
          </button>
        ))}
      </div>

      {children}
      <Disclaimer />
    </div>
  )
}
