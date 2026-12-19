import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { ApiError, apiUrl, fetchCandidates, fetchMatches, markMatchesSeen, saveReply } from '../matchingApi'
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
  onMatchesChanged: () => void
  onMatchesSeen: () => void
}

// App側でユーザー・画面ごとにマウントし直し、前の部員の一覧を引き継がない。
export function LiveList({ userId, page, onMatch, onMatchesChanged, onMatchesSeen }: Props) {
  const [list, setList] = useState<ListState>({ kind: 'loading' })
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [stale, setStale] = useState(false)
  const candidateRefresh = useRef<(() => void) | null>(null)
  const sending = useRef(false)
  const matchCheck = useRef<AbortController | null>(null)
  const seenRequested = useRef(false)
  const onMatchesSeenRef = useRef(onMatchesSeen)
  onMatchesSeenRef.current = onMatchesSeen
  const label = page === 'candidates' ? '候補一覧' : 'マッチ一覧'

  useLayoutEffect(() => {
    const controller = new AbortController()
    matchCheck.current = controller
    return () => controller.abort()
  }, [page, userId])

  useEffect(() => {
    if (page !== 'matches' || list.kind !== 'loading') return
    const controller = new AbortController()
    const signal = controller.signal
    async function load() {
      try {
        const items = await fetchMatches(userId, signal)
        if (!signal.aborted) setList({ kind: 'matches', items })
      } catch {
        if (!signal.aborted) setList({ kind: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [list.kind, page, userId])

  // 表示した未読だけ既読登録。ローカルのNEWはこのタブを閉じるまで残す。
  useEffect(() => {
    if (page !== 'matches' || list.kind !== 'matches' || seenRequested.current) return
    const ids = list.items.filter(item => item.is_new && item.id).map(item => item.id!)
    if (!ids.length) return
    seenRequested.current = true
    const controller = new AbortController()
    const frame = requestAnimationFrame(() => {
      void markMatchesSeen(userId, ids, controller.signal)
        .then(() => { if (!controller.signal.aborted) onMatchesSeenRef.current() })
        .catch(() => { if (!controller.signal.aborted) seenRequested.current = false })
    })
    return () => { cancelAnimationFrame(frame); controller.abort() }
  }, [page, list, userId])

  useEffect(() => {
    if (page !== 'candidates' || pending) return
    const query = new URLSearchParams({ user_id: userId })
    const watcher = watchVisible(apiUrl + '/candidates/stream?' + query, async signal => {
      try {
        const items = await fetchCandidates(userId, signal)
        if (signal.aborted || sending.current) return
        setList({ kind: 'candidates', items })
        setStale(false)
        onMatchesChanged()
      } catch (error) {
        if (!signal.aborted && !sending.current) {
          setList(previous => previous.kind === 'candidates' ? previous : { kind: 'error' })
          setStale(true)
        }
        throw error
      }
    })
    candidateRefresh.current = watcher.refresh
    return () => {
      candidateRefresh.current = null
      watcher.stop()
    }
  }, [page, pending, userId])

  async function checkMatch(to: string, signal: AbortSignal) {
    try {
      const matches = await fetchMatches(userId, signal)
      const match = matches.find(item => item.id === to)
      if (match && !signal.aborted) onMatch(match)
    } catch {
      // 返事は保存済み。成立した相手はマッチ一覧で確認できる。
    }
  }

  async function reply(to: string, answer: Reply) {
    if (sending.current || list.kind !== 'candidates') return
    const signal = matchCheck.current?.signal
    sending.current = true
    setPending(to)
    setError('')
    setNotice('')
    try {
      const result = await saveReply(userId, to, answer)
      setList({ kind: 'candidates', items: list.items.filter(item => item.id !== to) })
      setNotice(result === 'answered' ? 'この相手にはすでに返事をしています。' : '返事を保存しました。')
      if (result === 'saved' && answer === 'like' && signal && !signal.aborted) {
        void checkMatch(to, signal)
      }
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
            if (page === 'candidates') candidateRefresh.current?.()
          }}>{label}を再読み込み</button>
      </div>
      {list.kind === 'loading' && <p role="status">{label}を読み込んでいます…</p>}
      {list.kind === 'error' && <p role="alert">{label}を取得できませんでした。APIの接続を確認してください。</p>}
      {error && <p role="alert">{error}</p>}
      {stale && list.kind === 'candidates' && <p role="status">候補の自動更新を再試行しています。前回の候補を表示中です。</p>}
      {notice && <p role="status">{notice}</p>}
      {list.kind === 'candidates' && (
        <CandidatesPage candidates={list.items} onReply={reply} pending={pending} />
      )}
      {list.kind === 'matches' && <MatchesPage matches={list.items} />}
    </>
  )
}
