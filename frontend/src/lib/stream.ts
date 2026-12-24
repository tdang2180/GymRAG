export type Source = {
  chunk_id: string
  source_url: string
  heading: string
  excerpt: string
}

export type StreamHandlers = {
  onSources: (sources: Source[]) => void
  onToken: (text: string) => void
  onDone: () => void
  onError: (message: string) => void
  /** The server's rate limit was hit; retry after this many seconds. */
  onRateLimited: (retryAfterSeconds: number) => void
}

const DEFAULT_RETRY_SECONDS = 60

// Shown when the backend can't be reached, for example when it is switched off to
// save cost. A browser reports that as a failed fetch (a CORS error when Google's
// front end answers 503 without CORS headers), so the cause can't be told apart.
const OFFLINE_MESSAGE =
  'The backend API is currently offline to save cost. You can run it locally following the Github instructions.'

// Where the API lives, e.g. https://gymrag-xyz.a.run.app. Leave it unset in
// development so requests go to /api and the Vite proxy forwards them.
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

/**
 * POSTs the question and reads the server-sent events from the response body.
 * EventSource only supports GET, so this reads the stream with fetch instead.
 *
 * Event types: sources, token, done, error.
 * Each event is "event: <name>\ndata: <json>\n\n".
 */
export async function askQuestion(
  question: string,
  handlers: StreamHandlers,
  signal: AbortSignal,
): Promise<void> {
  let response: Response
  try {
    response = await fetch(`${API_URL}/api/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
      signal,
    })
  } catch {
    if (signal.aborted) return
    handlers.onError(OFFLINE_MESSAGE)
    return
  }

  // 502, 503 and 504 come from the hosting platform when no instance is serving.
  if ([502, 503, 504].includes(response.status)) {
    handlers.onError(OFFLINE_MESSAGE)
    return
  }

  if (response.status === 429) {
    const seconds = Number(response.headers.get('Retry-After'))
    handlers.onRateLimited(
      Number.isFinite(seconds) && seconds > 0
        ? Math.ceil(seconds)
        : DEFAULT_RETRY_SECONDS,
    )
    return
  }

  if (!response.ok || !response.body) {
    handlers.onError('Something went wrong. Please try again.')
    return
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // Events are separated by a blank line.
      const events = buffer.split('\n\n')
      buffer = events.pop() ?? ''
      for (const raw of events) dispatch(raw, handlers)
    }
    if (buffer.trim()) dispatch(buffer, handlers)
  } catch {
    if (!signal.aborted) handlers.onError('The connection was interrupted.')
  }
}

function dispatch(raw: string, handlers: StreamHandlers) {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of raw.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart())
  }
  if (dataLines.length === 0 && event !== 'done') return

  const data = dataLines.join('\n')
  try {
    switch (event) {
      case 'sources':
        handlers.onSources(JSON.parse(data) as Source[])
        break
      case 'token':
        // Tokens are JSON strings so newlines survive the SSE framing.
        handlers.onToken(JSON.parse(data) as string)
        break
      case 'done':
        handlers.onDone()
        break
      case 'error':
        handlers.onError(JSON.parse(data) as string)
        break
    }
  } catch {
    handlers.onError('Received a malformed response.')
  }
}
