import { useEffect, useState } from 'react'
import { fetchSentLikes, sentDateFormat, type SentLike } from '../matchingApi'

type Props = { userId: string, version: number, demoLikes?: SentLike[] }

export function SentLikes({ userId, version, demoLikes }: Props) {
  const [items, setItems] = useState<SentLike[]>()
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (demoLikes) return
    const controller = new AbortController()
    const { signal } = controller
    fetchSentLikes(userId, signal).then(people => {
      if (signal.aborted) return
      setItems(people)
      setFailed(false)
    }).catch(() => {
      if (!signal.aborted) setFailed(true)
    })
    return () => controller.abort()
  }, [userId, version, demoLikes, attempt])

  if (failed) {
    return (
      <div className="history-error">
        <span role="alert">リクエストを取得できませんでした。</span>
        <button type="button" className="action-button secondary-action" onClick={() => {
          setItems(undefined)
          setFailed(false)
          setAttempt(n => n + 1)
        }}>再読み込み</button>
      </div>
    )
  }

  const people = demoLikes ?? items
  if (!people) return <p role="status">読み込み中…</p>
  if (!people.length) return <p role="status">返事を待っている人はいません</p>

  return (
    <>
      <p className="sent-caption">返事待ちの{people.length}人・送信日時は日本時間</p>
      <ul className="sent-list" aria-label="返事待ちの人">
        {people.map(person => (
          <li key={person.id}>
            <span className="member-avatar" aria-hidden="true">{[...person.name][0]}</span>
            <div>
              <strong>{person.name}</strong>
              <time dateTime={person.likedAt}>{sentDateFormat.format(new Date(person.likedAt))}</time>
            </div>
          </li>
        ))}
      </ul>
    </>
  )
}
