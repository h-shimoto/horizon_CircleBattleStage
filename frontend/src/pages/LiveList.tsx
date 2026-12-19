import { useEffect, useRef, useState } from 'react'
import { ApiError, fetchCandidates, fetchMatches, saveReply } from '../matchingApi'
import type { Candidate, Match, Reply } from '../matchingApi'
import { watchVisible } from '../watchVisible'
import { CandidatesPage } from './CandidatesPage'
import { MatchesPage } from './MatchesPage'

type ListState =
  | { kind: 'loading' | 'error' }
  | { kind: 'candidates', items: Candidate[] }
  | { kind: 'matches', items: Match[] }

interface Props {
  userId: string
  page: 'candidates' | 'matches'
  onMatch: (match: Match) => void
}

// App側でユーザー・画面ごとにマウントし直し、前の部員の一覧を引き継がない。
export function LiveList({ userId, page, onMatch }: Props) {
  const [list, setList] = useState<ListState>({ kind: 'loading' })
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [stale, setStale] = useState(false)
  const [waiting, setWaiting] = useState<string[]>([])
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

  useEffect(() => {
    if (list.kind !== 'candidates' || pending) return
    return watchVisible(async signal => {
      try {
        const items = await fetchCandidates(userId, signal)
        if (signal.aborted || sending.current) return
        setList({ kind: 'candidates', items })
        setStale(false)
      } catch {
        if (!signal.aborted) setStale(true)
      }
    })
  }, [list.kind, pending, userId])

  // この画面から「話してみたい」を送った相手だけを対象にする。既存のマッチでは演出しない。
  useEffect(() => {
    if (!waiting.length) return
    return watchVisible(async signal => {
      try {
        const matches = await fetchMatches(userId, signal)
        if (signal.aborted) return
        const match = matches.find(item => item.id && waiting.includes(item.id))
        if (match) {
          setWaiting(ids => ids.filter(id => id !== match.id))
          onMatch(match)
        }
      } catch {
        // 返事は保存済み。マッチ確認だけを次回再試行する。
      }
    }, true)
  }, [waiting, userId, onMatch])

  async function reply(to: string, answer: Reply) {
    if (sending.current || list.kind !== 'candidates') return
    sending.current = true
    setPending(to)
    setError('')
    setNotice('')
    try {
      const result = await saveReply(userId, to, answer)
      if (result === 'saved' && answer === 'like') setWaiting(ids => [...ids, to])
      setList({ kind: 'candidates', items: list.items.filter(item => item.id !== to) })
      setNotice(result === 'answered' ? 'この相手にはすでに返事をしています。' : '返事を保存しました。')
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 404) {
        setNotice('候補が変更されました。')
        setStale(false)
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
        {page === 'candidates' && <span>自動更新</span>}
        <button type="button" className="action-button secondary-action"
          disabled={pending !== null || list.kind === 'loading'} onClick={() => {
            setNotice('')
            setError('')
            setStale(false)
            setList({ kind: 'loading' })
          }}>{label}を再読み込み</button>
      </div>
      {list.kind === 'loading' && <p role="status">{label}を読み込んでいます…</p>}
      {list.kind === 'error' && <p role="alert">{label}を取得できませんでした。APIの接続を確認してください。</p>}
      {error && <p role="alert">{error}</p>}
      {stale && <p role="status">候補の自動更新を再試行しています。前回の候補を表示中です。</p>}
      {notice && <p role="status">{notice}</p>}
      {list.kind === 'candidates' && (
        <CandidatesPage candidates={list.items} onReply={reply} pending={pending} />
      )}
      {list.kind === 'matches' && <MatchesPage matches={list.items} />}
    </>
  )
}
