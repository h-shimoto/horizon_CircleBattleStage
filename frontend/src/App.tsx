import { useState } from 'react'
import { demoUsers } from './demoUsers'
import { Icon } from './Icon'
import { PostPage } from './pages/PostPage'
import { CandidatesPage } from './pages/CandidatesPage'
import { MatchesPage } from './pages/MatchesPage'
import './pages.css'

const pages = [
  { id: 'post', label: '投稿', title: '今、何をやってみたい？' },
  { id: 'candidates', label: '候補', title: '興味が近い部員' },
  { id: 'matches', label: 'マッチ', title: 'マッチした部員' },
] as const

type Page = (typeof pages)[number]
type Reply = 'like' | 'pass'

export default function App() {
  const [page, setPage] = useState<Page>(pages[0])
  const [users, setUsers] = useState(demoUsers)
  const [userId, setUserId] = useState(demoUsers[0].id)
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [replies, setReplies] = useState<Record<string, Record<string, Reply>>>({})
  const currentUser = users.find(user => user.id === userId)
  const others = users.filter(user => user.id !== userId)
  const candidates = others.filter(user => !replies[userId]?.[user.id])
  const matches = others.filter(user =>
    replies[userId]?.[user.id] === 'like' && replies[user.id]?.[userId] === 'like'
  )

  function post(text: string) {
    setUsers(previous => previous.map(user =>
      user.id === userId ? { ...user, post: text, postedAt: 'たった今の投稿', tags: [] } : user
    ))
    setDrafts(previous => ({ ...previous, [userId]: '' }))
    setPage(pages[1])
  }

  function reply(to: string, value: Reply) {
    setReplies(previous => ({
      ...previous,
      [userId]: { ...previous[userId], [to]: value },
    }))
  }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand"><Icon name="laptop" /><span>Horizon Hub</span></div>
        <nav className="page-menu" aria-label="画面メニュー">
          {pages.map(item => (
            <button key={item.id} type="button" aria-current={item.id === page.id ? 'page' : undefined}
              onClick={() => setPage(item)}>
              <Icon name={item.id} />{item.label}
            </button>
          ))}
        </nav>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <label className="user-switch">
            <span className="sr-only">操作する仮ユーザー</span>
            <select value={userId} onChange={event => setUserId(event.target.value)}>
              {users.map(user => <option key={user.id} value={user.id}>{user.name}</option>)}
            </select>
            <Icon name="down" />
          </label>
        </header>
        <main className="page-content" key={userId}>
          <h1>{page.title}</h1>
          {page.id === 'post' && (
            <PostPage draft={drafts[userId] ?? ''}
              onDraftChange={text => setDrafts(previous => ({ ...previous, [userId]: text }))}
              onPost={post} />
          )}
          {page.id === 'candidates' && (
            <CandidatesPage candidates={candidates} currentTags={currentUser?.tags ?? []} onReply={reply} />
          )}
          {page.id === 'matches' && <MatchesPage matches={matches} />}
        </main>
      </div>
    </div>
  )
}
