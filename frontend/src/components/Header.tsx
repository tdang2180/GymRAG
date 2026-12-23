import type { Theme } from '../lib/theme'
import { ThemeToggle } from './ThemeToggle'

export function Header({
  sidebarOpen,
  onToggleSidebar,
  showNewChat,
  onNewChat,
  theme,
  onToggleTheme,
}: {
  sidebarOpen: boolean
  onToggleSidebar: () => void
  showNewChat: boolean
  onNewChat: () => void
  theme: Theme
  onToggleTheme: () => void
}) {
  return (
    <header className="flex items-center justify-between px-5 py-3">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onToggleSidebar}
          aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
          aria-expanded={sidebarOpen}
          title={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
          className="flex h-8 w-8 items-center justify-center rounded-full border border-line bg-surface text-muted transition hover:border-faint hover:text-fg"
        >
          <svg
            viewBox="0 0 24 24"
            className="h-4 w-4"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <rect x="3" y="4" width="18" height="16" rx="2" />
            <path d="M9 4v16" />
          </svg>
        </button>
        <span className="text-2xl font-medium">GymRAG</span>
      </div>
      <div className="flex items-center gap-2">
        {showNewChat && (
          <button
            type="button"
            onClick={onNewChat}
            className="rounded-full border border-line bg-surface px-3 py-1 text-sm text-muted transition hover:border-faint hover:text-fg"
          >
            New chat
          </button>
        )}
        <ThemeToggle theme={theme} onToggle={onToggleTheme} />
      </div>
    </header>
  )
}
