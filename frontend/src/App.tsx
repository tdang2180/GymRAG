import { useState } from 'react'
import { Disclaimer } from './components/Disclaimer'
import { Header } from './components/Header'
import { Hero } from './components/Hero'
import { InputCard } from './components/InputCard'
import { MessageItem } from './components/MessageItem'
import { PageFooter } from './components/PageFooter'
import { ScrollToBottomButton } from './components/ScrollToBottomButton'
import { Sidebar } from './components/Sidebar'
import { SupportedGyms } from './components/SupportedGyms'
import { GYMS } from './lib/config'
import { useTheme } from './lib/theme'
import { useAutoScroll } from './lib/useAutoScroll'
import { useChat } from './lib/useChat'
import { useIndexStatus } from './lib/useIndexStatus'

export default function App() {
  const { theme, toggle: toggleTheme } = useTheme()
  const { messages, busy, cooldown, send, stop, reset } = useChat()
  const preparing = useIndexStatus()
  const { scrollRef, atBottom, onScroll, pin } = useAutoScroll(messages)
  const [input, setInput] = useState('')
  // Open by default on desktop; on phones and tablets it is a drawer that starts closed.
  const [sidebarOpen, setSidebarOpen] = useState(
    () => window.matchMedia('(min-width: 1024px)').matches,
  )
  const [gym, setGym] = useState(GYMS[0].id)

  const empty = messages.length === 0

  function submit(question: string) {
    // Enter and the suggestion buttons also come through here, not just the send button.
    if (preparing) return
    if (send(question)) {
      setInput('')
      pin()
    }
  }

  function newChat() {
    reset()
    setInput('')
  }

  const inputCard = (
    <InputCard
      value={input}
      busy={busy}
      preparing={preparing}
      cooldown={cooldown}
      onChange={setInput}
      onSend={() => submit(input)}
      onStop={stop}
    />
  )

  return (
    <div className="flex h-full bg-page text-fg">
      <Sidebar
        open={sidebarOpen}
        selectedGym={gym}
        onSelect={setGym}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          sidebarOpen={sidebarOpen}
          onToggleSidebar={() => setSidebarOpen((open) => !open)}
          showNewChat={!empty}
          onNewChat={newChat}
          theme={theme}
          onToggleTheme={toggleTheme}
        />

        <SupportedGyms />

        <div className="relative min-h-0 flex-1">
          <div
            ref={scrollRef}
            onScroll={onScroll}
            className="h-full overflow-y-auto"
          >
            <div className="mx-auto flex min-h-full w-[90%] max-w-2xl flex-col justify-center py-8">
              {empty ? (
                <Hero onPick={submit} disabled={cooldown > 0 || preparing}>
                  {inputCard}
                </Hero>
              ) : (
                <ul className="flex flex-col gap-6">
                  {messages.map((m) => (
                    <MessageItem key={m.id} message={m} />
                  ))}
                </ul>
              )}
            </div>
          </div>

          {!atBottom && <ScrollToBottomButton onClick={pin} />}
        </div>

        {!empty && (
          <div className="mx-auto w-[90%] max-w-2xl pt-2 pb-2">
            {inputCard}
            <Disclaimer />
          </div>
        )}

        <PageFooter />
      </div>
    </div>
  )
}
