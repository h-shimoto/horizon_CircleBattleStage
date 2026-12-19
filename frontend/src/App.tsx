import { useCallback, useEffect, useRef, useState } from 'react'
import { addDemoPost, deleteDemoPost, demoLists, demoUsers, initialDemo, replyInDemo, type Member } from './demoUsers'
import { Icon } from './Icon'
import { Brand, Doodle } from './NotebookArt'
import { PostPage } from './pages/PostPage'
import { SentLikes } from './pages/SentLikes'
import { PostHistory } from './pages/PostHistory'
import { CandidatesPage } from './pages/CandidatesPage'
import { MatchesPage } from './pages/MatchesPage'
import { LiveList } from './pages/LiveList'
import { MatchCelebration } from './pages/MatchCelebration'
import { NotebookPanel } from './pages/NotebookPanel'
import { apiUrl, type Match, type Reply } from './matchingApi'
import './pages.css'
import './effects.css'
import './home.css'
import './muji.css'

const pages = [
  { id: 'candidates', label: '候補', title: '興味が近い部員', hint: 'お互いの投稿を見比べて、話してみたい人を探そう。' },
  { id: 'received', label: 'いいねされた', title: 'あなたに興味がある部員', hint: '話してみたいを送ってくれた部員に返事をしよう。' },
  { id: 'matches', label: 'マッチ', title: 'マッチした部員', hint: 'Discordで、最初のひとことを送ってみよう。' },
] as const

const [candidatesPage, , matchesPage] = pages

type Page = (typeof pages)[number]

async function fetchUsers(signal: AbortSignal): Promise<Member[]> {
  const response = await fetch(apiUrl + '/users', { signal })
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

async function savePost(userId: string, text: string): Promise<string | null> {
  try {
    const response = await fetch(apiUrl + '/posts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, text }),
      signal: AbortSignal.timeout(15000),
    })
    if (response.status === 404) return '投稿者が見つかりません。選択したユーザーを確認してください。'
    if (response.status === 422) return '本文は1〜140文字で入力してください。'
    if (response.status !== 201) return '投稿に失敗しました。下書きは残っています。'

    const result = await response.json()
    if (typeof result?.post_id === 'string' && result.post_id.trim()) return null
  } catch {
    // 通信が途中で切れた場合も、サーバーでは保存済みの可能性がある。
  }
  return '保存結果を確認できませんでした。重複を避けるため、再送前に保存状況を確認してください。'
}

export default function App() {
  const [users, setUsers] = useState<Member[]>([])
  const [status, setStatus] = useState<'loading' | 'empty' | 'error' | 'ready' | 'demo'>(
    () => new URLSearchParams(window.location.search).get('demo') === '1' ? 'demo' : 'loading',
  )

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

  if (status === 'ready') return <Workspace initialUsers={users} demo={false} />
  if (status === 'demo') return <Workspace initialUsers={demoUsers} demo />

  return (
    <main className="page-content start-page">
      <Brand />
      <p role="status">
        {status === 'loading' && '部員一覧を読み込んでいます…'}
        {status === 'empty' && '登録されている部員がいません。'}
        {status === 'error' && '部員一覧を取得できませんでした。APIの起動と接続を確認してください。'}
      </p>
      {status !== 'loading' && (
        <button className="action-button primary-action" onClick={() => setStatus('loading')}>再読み込み</button>
      )}
      {status === 'error' && (
        <button className="action-button secondary-action" onClick={() => setStatus('demo')}>仮ユーザーで試す</button>
      )}
    </main>
  )
}

function Workspace({ initialUsers: users, demo }: { initialUsers: Member[], demo: boolean }) {
  const [page, setPage] = useState<Page>(candidatesPage)
  const [userId, setUserId] = useState(users[0].id)
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [sending, setSending] = useState(false)
  const postInFlight = useRef(false)
  const [postError, setPostError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const [panel, setPanel] = useState<'compose' | 'account' | 'sent' | null>(null)
  const [sentVersion, setSentVersion] = useState(0)
  const [candidateVersion, setCandidateVersion] = useState(0)
  const [unread, setUnread] = useState<{ userId: string, count: number } | null>(null)
  const unreadCount = unread?.userId === userId ? unread.count : 0
  const onUnreadCount = useCallback((count: number) => setUnread({ userId, count }), [userId])
  const [received, setReceived] = useState<{ userId: string, count: number } | null>(null)
  const onReceivedCount = useCallback((count: number) => setReceived({ userId, count }), [userId])
  const [demoState, setDemoState] = useState(initialDemo)
  const [celebration, setCelebration] = useState<Match | null>(null)
  const lists = demo ? demoLists(demoState, userId) : null

  const receivedCount = lists?.received.length ?? (received?.userId === userId ? received.count : 0)

  async function post(text: string) {
    if (postInFlight.current) return
    if (!demo) {
      // 同じ描画中に submit が続いても、保存リクエストを1件に抑える。
      postInFlight.current = true
      setSending(true)
      setPostError(null)
      let error: string | null
      try {
        error = await savePost(userId, text)
      } finally {
        postInFlight.current = false
        setSending(false)
      }
      if (error) {
        setPostError(error)
        return
      }
    } else {
      const newPost = { id: crypto.randomUUID(), text, createdAt: new Date().toISOString() }
      setDemoState(previous => addDemoPost(previous, userId, newPost))
    }
    setDrafts(previous => ({ ...previous, [userId]: '' }))
    setCandidateVersion(previous => previous + 1)
    setPanel(null)
    setPage(candidatesPage)
    setSaved(true)
  }

  function demoReply(to: string, value: Reply) {
    const next = replyInDemo(demoState, userId, to, value)
    setDemoState(next)
    if (value === 'like') {
      const match = demoLists(next, userId).matches.find(member => member.id === to)
      if (match) setCelebration(match)
    }
  }

  return (
    <div className="workspace">
      <div className="app-layout" data-page={page.id}>
        <header className="topbar">
          <Brand />
          {demo && <span className="demo-flag">デモ中</span>}
          <label className="user-switch">
            <span aria-hidden="true" className="member-avatar">{[...users.find(user => user.id === userId)!.name][0]}</span>
            <span className="sr-only">操作するユーザー</span>
            <select value={userId} disabled={sending} onChange={event => {
              setUnread(null)
              setReceived(null)
              setUserId(event.target.value)
              setCelebration(null)
              setPostError(null)
              setSaved(false)
            }}>
              {users.map(user => (
                <option key={user.id} value={user.id}>{user.name}（{user.grade}）</option>
              ))}
            </select>
            <Icon name="down" />
          </label>
        </header>
        <nav className="page-menu" aria-label="画面メニュー">
          {pages.map(item => (
            <button key={item.id} type="button" data-tab={item.id}
              aria-current={item.id === page.id ? 'page' : undefined} disabled={sending}
              onClick={() => {
                setSaved(false)
                setPage(item)
              }}>
              <Icon name={item.id} />{item.label}
              {item.id === 'received' && receivedCount > 0 && (
                <span className="match-notification-badge" aria-label={`未回答のいいね${receivedCount}人`}>{receivedCount}</span>
              )}
              {item.id === 'matches' && unreadCount > 0 && (
                <span className="match-notification-badge" aria-label={`未読マッチ${unreadCount}人`}>{unreadCount}</span>
              )}
            </button>
          ))}
        </nav>
        <main className="page-content" key={userId}>
          <div className="page-heading">
            <div>
              <h1>{page.title}</h1>
              <p id="page-hint">{page.hint}</p>
            </div>
            <Doodle page={page.id === 'received' ? 'matches' : page.id} />
          </div>
          {saved && <p role="status">投稿を保存しました。</p>}
          {!demo && (
            <LiveList key={page.id === 'candidates' ? `candidates-${candidateVersion}` : page.id}
              userId={userId} page={page.id} onMatch={setCelebration} onUnreadCount={onUnreadCount} onReceivedCount={onReceivedCount}
              onRefresh={panel === 'sent' ? () => setSentVersion(v => v + 1) : undefined} />
          )}
          {panel === 'compose' && (
            <NotebookPanel title="投稿を書く" onClose={() => setPanel(null)} locked={sending}>
              <p id="post-hint">気になる技術や作りたいものを書こう。</p>
              <PostPage draft={drafts[userId] ?? ''} sending={sending} error={postError}
                onDraftChange={text => {
                  setPostError(null)
                  setDrafts(previous => ({ ...previous, [userId]: text }))
                }}
                onPost={post} />
            </NotebookPanel>
          )}
          {panel === 'sent' && (
            <NotebookPanel title="リクエストした人" onClose={() => setPanel(null)}>
              <SentLikes userId={userId} version={sentVersion} demoLikes={lists?.sent} />
            </NotebookPanel>
          )}
          {panel === 'account' && (
            <NotebookPanel title={users.find(user => user.id === userId)!.name + 'のアカウント'}
              onClose={() => setPanel(null)}>
              <PostHistory userId={userId} sending={sending}
                demoPosts={demo ? demoState.posts[userId] : undefined}
                onDemoDelete={id => setDemoState(previous => deleteDemoPost(previous, userId, id))}
                onDeleted={() => setCandidateVersion(previous => previous + 1)} />
            </NotebookPanel>
          )}
          {lists && page.id === 'candidates' && <CandidatesPage candidates={lists.candidates} onReply={demoReply} />}
          {lists && page.id === 'received' && <CandidatesPage received candidates={lists.received} onReply={demoReply} />}
          {lists && page.id === 'matches' && <MatchesPage matches={lists.matches} />}
          {celebration && (
            <MatchCelebration name={celebration.name} onClose={() => setCelebration(null)}
              onView={() => {
                setCelebration(null)
                setSaved(false)
                setPage(matchesPage)
              }} />
          )}
        </main>
        {demo && <p className="demo-hint">デモ中の投稿・削除・返事は、このタブにだけ反映されます。</p>}
      </div>
      <div className="quick-actions">
        <button type="button" className="quick-action sent-action" aria-label="リクエストした人"
          title="リクエストした人" aria-haspopup="dialog" disabled={sending} onClick={() => setPanel('sent')}>
          <Icon name="thumbUp" />
        </button>
        <button type="button" className="quick-action account-action" aria-label="アカウント・自分の投稿"
          disabled={sending} onClick={() => setPanel('account')}>
          <Icon name="account" />
        </button>
        <button type="button" className="quick-action compose-action" aria-label="新しい投稿"
          disabled={sending} onClick={() => {
            setPostError(null)
            setPanel('compose')
          }}>
          <Icon name="plus" />
        </button>
      </div>
    </div>
  )
}
