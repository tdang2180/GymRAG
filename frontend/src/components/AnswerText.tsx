import type { ReactNode } from 'react'
import type { Source } from '../lib/stream'

// The model cites sources by chunk id, like [f321b0aab55c] or [id1, id2].
const CITATION = /\[([0-9a-f]{12}(?:\s*,\s*[0-9a-f]{12})*)\]/g
// A citation that is still being typed at the end of a streaming answer.
const UNFINISHED_CITATION = /\[[0-9a-f,\s]*$/

/** The answer text with each [chunk id] replaced by a link to that chunk's page. */
export function AnswerText({
  text,
  sources,
  streaming,
}: {
  text: string
  sources: Source[]
  streaming: boolean
}) {
  const shown = streaming ? text.replace(UNFINISHED_CITATION, '') : text
  const byId = new Map(sources.map((s) => [s.chunk_id, s]))
  const parts: ReactNode[] = []
  let last = 0

  for (const match of shown.matchAll(CITATION)) {
    parts.push(shown.slice(last, match.index))
    const cited = match[1]
      .split(/\s*,\s*/)
      .map((id) => byId.get(id))
      .filter((s) => s !== undefined)
    cited.forEach((source, i) => {
      if (i > 0) parts.push(' ')
      parts.push(
        <a
          key={`${match.index}-${source.chunk_id}`}
          href={source.source_url}
          target="_blank"
          rel="noopener noreferrer"
          title={source.heading}
          className="text-xs text-muted underline underline-offset-2 hover:text-fg"
        >
          source
        </a>,
      )
    })
    last = match.index + match[0].length
  }
  parts.push(shown.slice(last))

  return <>{parts}</>
}
