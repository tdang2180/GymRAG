import type { Message } from '../lib/types'
import { AnswerText } from './AnswerText'

export function MessageItem({ message }: { message: Message }) {
  const isUser = message.role === 'user'

  return (
    <li className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
      <span className="mb-1 text-xs font-semibold text-muted">
        {isUser ? 'You' : 'GymRAG'}
      </span>

      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
          isUser
            ? 'rounded-br-md bg-bubble text-bubble-fg shadow-sm'
            : message.error
              ? 'rounded-bl-md border border-err-line bg-err-bg text-err-fg'
              : 'rounded-bl-md border border-line bg-surface shadow-sm'
        }`}
      >
        {isUser || message.error ? (
          message.text
        ) : (
          <AnswerText
            text={message.text}
            sources={message.sources ?? []}
            streaming={message.streaming ?? false}
          />
        )}
        {message.streaming && (
          <span
            className="cursor-blink ml-0.5 inline-block h-4 w-1.5 translate-y-0.5 bg-fg"
            aria-hidden="true"
          />
        )}
        {message.streaming && !message.text && (
          <span className="sr-only">Generating answer</span>
        )}
      </div>

      {message.sources && message.sources.length > 0 && (
        <details className="mt-2 max-w-[85%] text-xs text-muted">
          <summary className="cursor-pointer text-fg select-none hover:underline">
            Sources ({message.sources.length})
          </summary>
          <ul className="mt-2 flex flex-col gap-2">
            {message.sources.map((s) => (
              <li
                key={s.chunk_id}
                className="rounded-lg border border-line bg-surface p-2.5"
              >
                <a
                  href={s.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-semibold text-fg underline underline-offset-2"
                >
                  {s.heading}
                </a>
                <p className="mt-1">{s.excerpt}</p>
              </li>
            ))}
          </ul>
        </details>
      )}

      <span className="mt-1 text-[11px] text-faint">{message.time}</span>
    </li>
  )
}
