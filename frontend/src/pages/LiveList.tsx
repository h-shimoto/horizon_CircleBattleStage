import { useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from 'react'
import { ApiError, apiUrl, fetchCandidates, fetchReceivedLikes, fetchMatches, markMatchesSeen, saveReply } from '../matchingApi'
import type { Candidate, Match, Reply } from '../matchingApi'
import { watchVisible } from '../watchVisible'
import { CandidatesPage } from './CandidatesPage'
import { MatchesPage } from './MatchesPage'

type ListState =
  | { kind: 'loading' | 'error' }
  | { kind: 'candidates', items: Candidate[] }
  | { kind: 'matches', items: Match[], newIds: Set<string> }

interface Props {
  userId: string
  page: 'candidates' | 'received' | 'matches'
  onMatch: (match: Match) => void
  onUnreadCount: (count: number) => void
  onRefresh?: () => void
  onReceivedCount: (count: number) => void
}

// App側でユーザー・画面ごとにマウントし直し、前の部員の一覧を引き継がない。
export function LiveList({ userId, page, onMatch, onUnreadCount, onReceivedCount, onRefresh }: Props) {
  // 返事待ちのパネルにも既存の変更通知を渡す。開閉時にストリームは張り直さない。
  const notifyRefresh = useEffectEvent(() => onRefresh?.())
  const [list, setList] = useState<ListState>({ kind: 'loading' })
  const [notice, setNotice] = useState('')
  const [seenError, setSeenError] = useState(false)
  const marking = useRef(new Set<string>())
  const [seen, setSeen] = useState(() => new Set<string>())
  const [error, setError] = useState('')
  const [pending, setPending] = useState<string | null>(null)
  const [stale, setStale] = useState(false)
  const refreshList = useRef<(() => void) | null>(null)
  const sending = useRef(false)
  const session = useRef<AbortController | null>(null)
  const label = page === 'received' ? 'いいねされた一覧' : page === 'candidates' ? '候補一覧' : 'マッチ一覧'

  useLayoutEffect(() => {
    const controller = new AbortController()
    session.current = controller
    return () => controller.abort()
  }, [page, userId])

  useEffect(() => {
    if (page !== 'matches' || list.kind !== 'matches') return
    const signal = session.current!.signal
    const unread = list.items.filter(item => item.is_new && !(item.id && seen.has(item.id)))
    onUnreadCount(unread.length)
    const ids = unread.flatMap(item => item.id ? [item.id] : [])
    if (!ids.length) return

    // 一覧更新では送信を中断せず、後から表示された人だけ追加で送る。
    async function markVisible() {
      if (document.hidden || signal.aborted) return
      const fresh = ids.filter(id => !marking.current.has(id))
      if (!fresh.length) return
      fresh.forEach(id => marking.current.add(id))
      try {
        await markMatchesSeen(userId, fresh, signal)
        if (signal.aborted) return
        setSeen(previous => new Set([...previous, ...fresh]))
        setSeenError(false)
      } catch {
        if (!signal.aborted) setSeenError(true)
      } finally {
        fresh.forEach(id => marking.current.delete(id))
      }
    }

    let first = 0
    let second = 0
    function schedule() {
      cancelAnimationFrame(first)
      cancelAnimationFrame(second)
      if (document.hidden || signal.aborted) return
      first = requestAnimationFrame(() => {
        second = requestAnimationFrame(() => void markVisible())
      })
    }
    document.addEventListener('visibilitychange', schedule)
    schedule()
    return () => {
      document.removeEventListener('visibilitychange', schedule)
      cancelAnimationFrame(first)
      cancelAnimationFrame(second)
    }
  }, [page, list, userId, onUnreadCount, seen])

  useEffect(() => {
    if (pending) return
    const query = new URLSearchParams({ user_id: userId })
    let badge: AbortController | undefined
    let receivedBadge: AbortController | undefined
    const watcher = watchVisible(apiUrl + '/candidates/stream?' + query, async signal => {
      notifyRefresh()
      try {
        if (page !== 'received') {
          receivedBadge?.abort()
          receivedBadge = new AbortController()
          const receivedSignal = AbortSignal.any([signal, receivedBadge.signal, session.current!.signal])
          void fetchReceivedLikes(userId, receivedSignal).then(items => {
            if (!receivedSignal.aborted) onReceivedCount(items.length)
          }).catch(() => {})
        }
        if (page === 'matches') {
          const items = await fetchMatches(userId, signal)
          if (signal.aborted) return
          // 既読APIの結果はバッジに反映し、NEWの表示履歴はタブを離れるまで残す。
          setList(previous => {
            const newIds = new Set(previous.kind === 'matches' ? previous.newIds : [])
            for (const item of items) {
              if (item.is_new && item.id) newIds.add(item.id)
            }
            return { kind: 'matches', items, newIds }
          })
        } else {
          // 件数取得は候補表示を待たせず、最後のリクエストだけを反映する。
          badge?.abort()
          badge = new AbortController()
          const badgeSignal = AbortSignal.any([signal, badge.signal, session.current!.signal])
          void fetchMatches(userId, badgeSignal).then(items => {
            if (!badgeSignal.aborted) onUnreadCount(items.filter(item => item.is_new).length)
          }).catch(() => {})
          const items = await (page === 'received' ? fetchReceivedLikes : fetchCandidates)(userId, signal)
          if (signal.aborted || sending.current) return
          setList({ kind: 'candidates', items })
          if (page === 'received') onReceivedCount(items.length)
        }
        setStale(false)
      } catch (error) {
        if (!signal.aborted && !sending.current) {
          setList(previous => previous.kind === (page === 'received' ? 'candidates' : page) ? previous : { kind: 'error' })
          setStale(true)
        }
        throw error
      }
    })
    refreshList.current = watcher.refresh
    watcher.refresh()
    return () => {
      refreshList.current = null
      badge?.abort()
      receivedBadge?.abort()
      watcher.stop()
    }
  }, [page, pending, userId, onUnreadCount, onReceivedCount])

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
    const signal = session.current?.signal
    sending.current = true
    setPending(to)
    setError('')
    setNotice('')
    try {
      const result = await saveReply(userId, to, answer)
      if (signal?.aborted) return
      const remaining = list.items.filter(item => item.id !== to)
      setList({ kind: 'candidates', items: remaining })
      if (page === 'received') onReceivedCount(remaining.length)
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
        <span>自動更新</span>
        <button type="button" className="action-button secondary-action"
          disabled={pending !== null || list.kind === 'loading'} onClick={() => {
            setNotice('')
            setError('')
            setSeenError(false)
            setStale(false)
            if (list.kind !== 'matches') setList({ kind: 'loading' })
            refreshList.current?.()
          }}>{label}を再読み込み</button>
      </div>
      {list.kind === 'loading' && <p role="status">{label}を読み込んでいます…</p>}
      {list.kind === 'error' && <p role="alert">{label}を取得できませんでした。APIの接続を確認してください。</p>}
      {error && <p role="alert">{error}</p>}
      {seenError && <p role="status">既読状態を確認できませんでした。一覧を再読み込みしてください。</p>}
      {stale && list.kind === (page === 'received' ? 'candidates' : page) && <p role="status">{label}の自動更新を再試行しています。前回の一覧を表示中です。</p>}
      {notice && <p role="status">{notice}</p>}
      {list.kind === 'candidates' && (
        <CandidatesPage received={page === 'received'} candidates={list.items} onReply={reply} pending={pending} />
      )}
      {list.kind === 'matches' && (
        <MatchesPage matches={list.items.map(item =>
          item.id && list.newIds.has(item.id) ? { ...item, is_new: true } : item
        )} />
      )}
    </>
  )
}
