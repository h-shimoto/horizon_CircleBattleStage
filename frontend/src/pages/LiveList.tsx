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
  onUnreadCount: (count: number) => void
}

// App側でユーザー・画面ごとにマウントし直し、前の部員の一覧を引き継がない。
export function LiveList({ userId, page, onMatch, onUnreadCount }: Props) {
  const [list, setList] = useState<ListState>({ kind: 'loading' })
  const [notice, setNotice] = useState('')
  const [seenError, setSeenError] = useState(false)
  const displayedNew = useRef(new Set<string>())
  const [error, setError] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [stale, setStale] = useState(false)
  const candidateRefresh = useRef<(() => void) | null>(null)
  const sending = useRef(false)
  const matchCheck = useRef<AbortController | null>(null)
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
        if (signal.aborted) return
        onUnreadCount(items.filter(item => item.is_new).length)
        setList({ kind: 'matches', items })
      } catch {
        if (!signal.aborted) setList({ kind: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [list.kind, page, userId, onUnreadCount])

  useEffect(() => {
    if (page !== 'matches' || list.kind !== 'matches') return
    const ids = list.items.flatMap(item => item.is_new && item.id ? [item.id] : [])
      .filter(id => !displayedNew.current.has(id))
    if (!ids.length) return
    const controller = new AbortController()
    let first = 0
    let second = 0
    // 描画後、画面が表示中のときだけ一覧にあるIDを既読にする。
    function schedule() {
      cancelAnimationFrame(first)
      cancelAnimationFrame(second)
      if (document.hidden || controller.signal.aborted) return
      first = requestAnimationFrame(() => {
        second = requestAnimationFrame(() => {
          if (document.hidden || controller.signal.aborted) return
          void (async () => {
            try {
              await markMatchesSeen(userId, ids, controller.signal)
              if (controller.signal.aborted) return
              ids.forEach(id => displayedNew.current.add(id))
              setSeenError(false)
              // NEWラベルはそのまま。最新のサーバー件数だけ更新する。
              const current = await fetchMatches(userId, controller.signal)
              if (!controller.signal.aborted) onUnreadCount(current.filter(item => item.is_new).length)
            } catch {
              if (!controller.signal.aborted) setSeenError(true)
            }
          })()
        })
      })
    }
    document.addEventListener('visibilitychange', schedule)
    schedule()
    return () => {
      document.removeEventListener('visibilitychange', schedule)
      cancelAnimationFrame(first)
      cancelAnimationFrame(second)
      controller.abort()
    }
  }, [page, list, userId, onUnreadCount])

  useEffect(() => {
    if (page !== 'candidates' || pending) return
    const query = new URLSearchParams({ user_id: userId })
    const watcher = watchVisible(apiUrl + '/candidates/stream?' + query, async signal => {
      // 通知の失敗・遅延は候補の描画を妨げない。
      const badge = fetchMatches(userId, signal).then(items => {
        if (!signal.aborted) onUnreadCount(items.filter(item => item.is_new).length)
      }).catch(() => {})
      try {
        const items = await fetchCandidates(userId, signal)
        if (signal.aborted || sending.current) return
        setList({ kind: 'candidates', items })
        setStale(false)
      } catch (error) {
        if (!signal.aborted && !sending.current) {
          setList(previous => previous.kind === 'candidates' ? previous : { kind: 'error' })
          setStale(true)
        }
        throw error
      } finally {
        await badge
      }
    })
    candidateRefresh.current = watcher.refresh
    return () => {
      candidateRefresh.current = null
      watcher.stop()
    }
  }, [page, pending, userId, onUnreadCount])

  async function checkMatch(to: string, signal: AbortSignal) {
    try {
      const matches = await fetchMatches(userId, signal)
      if (!signal.aborted) onUnreadCount(matches.filter(item => item.is_new).length)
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
            setSeenError(false)
            setStale(false)
            setList({ kind: 'loading' })
            if (page === 'candidates') candidateRefresh.current?.()
          }}>{label}を再読み込み</button>
      </div>
      {list.kind === 'loading' && <p role="status">{label}を読み込んでいます…</p>}
      {list.kind === 'error' && <p role="alert">{label}を取得できませんでした。APIの接続を確認してください。</p>}
      {error && <p role="alert">{error}</p>}
      {seenError && <p role="status">既読状態を確認できませんでした。一覧を再読み込みしてください。</p>}
      {stale && list.kind === 'candidates' && <p role="status">候補の自動更新を再試行しています。前回の候補を表示中です。</p>}
      {notice && <p role="status">{notice}</p>}
      {list.kind === 'candidates' && (
        <CandidatesPage candidates={list.items} onReply={reply} pending={pending} />
      )}
      {list.kind === 'matches' && <MatchesPage matches={list.items.map(item => ({ ...item, is_new: item.is_new || (item.id ? displayedNew.current.has(item.id) : false) }))} />}
    </>
  )
}
