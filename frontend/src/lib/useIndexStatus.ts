import { useEffect, useState } from 'react'
import { API_URL } from './config'

const POLL_MS = 2000

/**
 * True while the server is still preparing its data (fetching the pages and
 * embedding them), so questions should wait.
 *
 * It starts true and polls /api/status until the server says it is no longer
 * building. If the server can't be reached it returns false: the question then
 * fails with the usual "offline" message instead of leaving the button disabled.
 */
export function useIndexStatus() {
  const [preparing, setPreparing] = useState(true)

  useEffect(() => {
    let cancelled = false
    let timer: ReturnType<typeof setTimeout> | undefined

    async function check() {
      try {
        const response = await fetch(`${API_URL}/api/status`)
        if (!response.ok) throw new Error(`status ${response.status}`)
        const { state } = (await response.json()) as { state: string }
        if (cancelled) return
        if (state === 'building') {
          setPreparing(true)
          timer = setTimeout(check, POLL_MS)
        } else {
          setPreparing(false)
        }
      } catch {
        if (!cancelled) setPreparing(false)
      }
    }

    void check()
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [])

  return preparing
}
