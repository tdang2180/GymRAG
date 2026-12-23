import { GYMS } from '../lib/config'

export function Sidebar({
  open,
  selectedGym,
  onSelect,
  onClose,
}: {
  open: boolean
  selectedGym: string
  onSelect: (gymId: string) => void
  onClose: () => void
}) {
  const selected = GYMS.find((gym) => gym.id === selectedGym)

  return (
    <>
      {/* On small screens the sidebar is a drawer over the page; tapping outside closes it. */}
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Gyms"
        inert={!open}
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-line bg-surface transition-transform duration-300 lg:static lg:z-auto lg:shrink-0 lg:transition-[margin] ${
          open ? 'translate-x-0 lg:ml-0' : '-translate-x-full lg:-ml-64 lg:translate-x-0'
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4">
          <h2 className="text-sm font-medium text-muted">Choose a gym</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="flex h-8 w-8 items-center justify-center rounded-full text-muted transition hover:bg-surface-hover hover:text-fg lg:hidden"
          >
            <svg
              viewBox="0 0 24 24"
              className="h-4 w-4"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </div>

        <ul className="flex flex-col gap-1 px-3">
          {GYMS.map((gym) => (
            <li key={gym.id}>
              <button
                type="button"
                disabled={!gym.available}
                aria-current={gym.id === selectedGym ? 'true' : undefined}
                title={gym.available ? undefined : 'Coming soon'}
                onClick={() => onSelect(gym.id)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-base transition enabled:hover:bg-surface-hover disabled:cursor-not-allowed disabled:opacity-40 ${
                  gym.id === selectedGym ? 'bg-surface-hover font-semibold' : ''
                }`}
              >
                {gym.name}
                {!gym.available && <span className="text-xs text-muted">Soon</span>}
              </button>
            </li>
          ))}
        </ul>

        {selected?.logo && (
          // White card so the logo stays readable in dark mode.
          <div className="mx-5 mt-auto mb-6 rounded-xl bg-white p-4">
            <img src={selected.logo} alt={`${selected.name} logo`} className="w-full" />
          </div>
        )}
      </aside>
    </>
  )
}
