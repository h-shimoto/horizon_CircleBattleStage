import { useState } from 'react'
import { CandidatesPage } from './pages/CandidatesPage'
import { MatchesPage } from './pages/MatchesPage'
import { PostPage } from './pages/PostPage'

const pages = [
  { id: 'post', title: '投稿', Component: PostPage },
  { id: 'candidates', title: '候補', Component: CandidatesPage },
  { id: 'matches', title: 'マッチ一覧', Component: MatchesPage },
]

const demoUsers = [
  { id: 'demo-a', name: 'Aさん' },
  { id: 'demo-b', name: 'Bさん' },
]

export default function App() {
  const [pageIndex, setPageIndex] = useState(0)
  const [userId, setUserId] = useState(demoUsers[0].id)
  const page = pages[pageIndex]

  return (
    <div className="layout">
      <aside>
        <p className="brand">Horizon Hub</p>
        <nav aria-label="画面メニュー">
          {pages.map(({ id, title }, index) => (
            <button key={id} type="button" aria-current={index === pageIndex ? 'page' : undefined}
              onClick={() => setPageIndex(index)}>
              {title}
            </button>
          ))}
        </nav>
      </aside>
      <main>
        <header>
          <h1>{page.title}</h1>
          <label>
            操作するユーザー
            <select value={userId} onChange={(event) => setUserId(event.target.value)}>
              {demoUsers.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
            </select>
          </label>
        </header>
        <section className="panel" aria-label={page.title}>
          <page.Component />
        </section>
      </main>
    </div>
  )
}
