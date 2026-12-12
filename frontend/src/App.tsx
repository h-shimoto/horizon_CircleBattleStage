import { useEffect, useState } from 'react'
import { demoUsers, type Member } from './demoUsers'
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

async function fetchUsers(signal: AbortSignal): Promise<Member[]> {
  const response = await fetch('http://127.0.0.1:8000/users', { signal })
  if (!response.ok) throw new Error('GET /users failed')
  const data: unknown = await response.json()
  if (!Array.isArray(data)) throw new Error('Expected a user list')

  return data.map(user => {
    if (!user || typeof user.id !== 'string' || !user.id ||
        typeof user.name !== 'string' || !Number.isInteger(user.grade)) {
      throw new Error('Invalid user data')
    }
    return { id: user.id, name: user.name, grade: user.grade + '回生' }
  })
}

export default function App() {
  const [users, setUsers] = useState<Member[]>([])
  const [status, setStatus] = useState<'loading' | 'empty' | 'error' | 'ready'>('loading')

  useEffect(() => {
    if (status !== 'loading') return
    const controller = new AbortController()
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(10000)])
    fetchUsers(signal).then(members => {
      if (controller.signal.aborted) return
      setUsers(members)
      setStatus(members.length ? 'ready' : 'empty')
    }).catch(() => {
      if (!controller.signal.aborted) setStatus('error')
    })
    return () => controller.abort()
  }, [status])

  if (status === 'ready') return <Workspace initialUsers={users} />

  return (
    <main className="page-content">
      <h1>Horizon Hub</h1>
      <p role="status">
        {status === 'loading' && '部員一覧を読み込んでいます…'}
        {status === 'empty' && '登録されている部員がいません。'}
        {status === 'error' && '部員一覧を取得できませんでした。APIの起動と接続を確認してください。'}
      </p>
      {status !== 'loading' && (
        <button className="action-button primary-action" onClick={() => setStatus('loading')}>再読み込み</button>
      )}
      {status === 'error' && (
        <button className="action-button secondary-action" onClick={() => {
          setUsers(demoUsers)
          setStatus('ready')
        }}>仮ユーザーで試す</button>
      )}
    </main>
  )
}

function Workspace({ initialUsers }: { initialUsers: Member[] }) {
  const [page, setPage] = useState<Page>(pages[0])
  const [users, setUsers] = useState(initialUsers)
  const [userId, setUserId] = useState(initialUsers[0].id)
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [replies, setReplies] = useState<Record<string, Record<string, Reply>>>({})
  const others = users.filter(user => user.id !== userId)
  const candidates = others.filter(user => user.post && !replies[userId]?.[user.id])
  const matches = others.filter(user =>
    replies[userId]?.[user.id] === 'like' && replies[user.id]?.[userId] === 'like'
  )

  function post(text: string) {
    setUsers(previous => previous.map(user =>
      user.id === userId ? { ...user, post: text, postedAt: 'たった今の投稿' } : user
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
            <span className="sr-only">操作するユーザー</span>
            <select value={userId} onChange={event => setUserId(event.target.value)}>
              {users.map(user => (
                <option key={user.id} value={user.id}>{user.name}（{user.grade}）</option>
              ))}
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
          {page.id === 'candidates' && <CandidatesPage candidates={candidates} onReply={reply} />}
          {page.id === 'matches' && <MatchesPage matches={matches} />}
        </main>
      </div>
    </div>
  )
}
