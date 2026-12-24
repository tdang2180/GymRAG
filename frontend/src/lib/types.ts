import type { Source } from './stream'

export type Message = {
  id: number
  role: 'user' | 'assistant'
  text: string
  sources?: Source[]
  error?: boolean
  streaming?: boolean
  time: string
}
