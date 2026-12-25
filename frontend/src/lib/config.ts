export const MAX_INPUT = 500

// Where the API lives, e.g. https://gymrag-xyz.a.run.app. Leave it unset in
// development so requests go to /api and the Vite proxy forwards them.
export const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

export const SUGGESTIONS = [
  'How do I cancel my membership?',
  'How much does it cost to suspend my membership?',
  'How does the free 3-day guest pass work?',
]

// Only LA Fitness has data so far; the others show in the sidebar but can't be picked.
// Logos live in public/. Add one for each gym when it becomes available.
export const GYMS = [
  { id: 'la-fitness', name: 'LA Fitness', available: true, logo: '/lafitness.png' },
  { id: 'planet-fitness', name: 'Planet Fitness', available: false, logo: null },
  { id: '24-hour-fitness', name: '24 Hour Fitness', available: false, logo: null },
]

export const GITHUB_URL = 'https://github.com/tdang2180/GymRAG'
export const NOTION_URL = 'https://app.notion.com/p/GymRAG-425e592791008052951fcd8540bf3e68?'
