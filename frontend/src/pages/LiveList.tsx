import { useEffect, useRef, useState } from 'react'
import { ApiError, fetchCandidates, fetchMatches, saveReply } from '../matchingApi'
import type { Candidate, Match, Reply } from '../matchingApi'
import { CandidatesPage } from './CandidatesPage'
import { MatchesPage } from './MatchesPage'

type ListState =
  | { kind: 'loading' | 'error' }
  | { kind: 'candidates', items: Candidate[] }
  | { kind: 'matches', items: Match[] }

interface Props {
  userId: string
  page: 'candidates' | 'matches'
  title: string
}

// App側でユーザー・画面ごとにマウントし直し、前の部員の一覧を引き継がない。
export function LiveList({ userId, page, title }: Props) {
  const [list, setList] = useState<ListState>({ kind: 'loading' })
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const sending = useRef(false)
  const label = page === 'candidates' ? '候補一覧' : 'マッチ一覧'

  useEffect(() => {
    if (list.kind !== 'loading') return
    const controller = new AbortController()
    const signal = controller.signal
    async function load() {
      try {
        const result: ListState = page === 'candidates'
          ? { kind: 'candidates', items: await fetchCandidates(userId, signal) }
          : { kind: 'matches', items: await fetchMatches(userId, signal) }
        if (!signal.aborted) setList(result)
      } catch {
        if (!signal.aborted) setList({ kind: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [list.kind, page, userId])

  async function reply(to: string, answer: Reply) {
    if (sending.current || list.kind !== 'candidates') return
    sending.current = true
    setPending(to)
    setError('')
    setNotice('')
    try {
      const result = await saveReply(userId, to, answer)
      setList({ kind: 'candidates', items: list.items.filter(item => item.id !== to) })
      setNotice(result === 'answered' ? 'この相手にはすでに返事をしています。' : '返事を保存しました。')
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 404) {
        setNotice('候補が変更されました。')
        setList({ kind: 'loading' })
      } else {
        setError('返事の保存を確認できませんでした。再度お試しください。')
      }
    } finally {
      sending.current = false
      setPending(null)
    }
  }

  return (
    <>
      <div className="list-controls">
        <h1>{title}</h1>
        <button type="button" className="action-button secondary-action"
          disabled={pending !== null || list.kind === 'loading'} onClick={() => {
            setNotice('')
            setError('')
            setList({ kind: 'loading' })
          }}>{label}を再読み込み</button>
      </div>
      {list.kind === 'loading' && <p role="status">{label}を読み込んでいます…</p>}
      {list.kind === 'error' && <p role="alert">{label}を取得できませんでした。APIの接続を確認してください。</p>}
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {list.kind === 'candidates' && (
        <CandidatesPage candidates={list.items} onReply={reply} pending={pending} />
      )}
      {list.kind === 'matches' && <MatchesPage matches={list.items} />}
    </>
  )
}
