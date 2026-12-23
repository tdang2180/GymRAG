// Only LA Fitness is supported in this version; the others are faded.
export function SupportedGyms() {
  return (
    <p className="px-5 text-center text-sm sm:text-base">
      A RAG chatbot with cited sources for{' '} everything
      <span className="font-semibold"> LA Fitness</span>,{' '}
      <span className="opacity-40" title="Coming soon">
        Planet Fitness, and 24 Hour Fitness
      </span>{' '}
    </p>
  )
}
