import { useEffect, useState } from 'react'
import type { Member } from '../demoUsers'
import { dateFormat, fetchPosts, type Post } from '../matchingApi'

type FeedPost = Post & { author: Member }

type Feed = {
  items: FeedPost[]
  unavailable: number
}

function withAuthor(author: Member, posts: Post[]): FeedPost[] {
  return posts.map(post => ({ ...post, author }))
}

export function FeedPage({ users, demoPosts }: { users: Member[], demoPosts?: Record<string, Post[]> }) {
  const [feed, setFeed] = useState<Feed | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (demoPosts) return
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      const items: FeedPost[] = []
      let unavailable = 0
      // ホーム専用APIができるまでは、既存APIを少しずつ呼び出す。
      for (let start = 0; start < users.length && !signal.aborted; start += 4) {
        const results = await Promise.allSettled(users.slice(start, start + 4).map(async user =>
          withAuthor(user, await fetchPosts(user.id, signal))))
        for (const result of results) {
          if (result.status === 'fulfilled') items.push(...result.value)
          else unavailable += 1
        }
      }
      if (!signal.aborted) setFeed({ items, unavailable })
    }

    void load()
    return () => controller.abort()
  }, [users, demoPosts, attempt])

  const current = demoPosts ? {
    items: users.flatMap(user => withAuthor(user, demoPosts[user.id] ?? [])),
    unavailable: 0,
  } : feed
  if (!current) return <p role="status">投稿を読み込んでいます…</p>

  const posts = current.items.toSorted((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt))
  return (
    <>
      {!demoPosts && (
        <div className="feed-toolbar">
          {current.unavailable > 0 && (
            <p role="alert">{current.unavailable === users.length
              ? '投稿を読み込めませんでした。'
              : '一部の投稿を読み込めませんでした。'}</p>
          )}
          <button type="button" className="action-button secondary-action" onClick={() => {
            setFeed(null)
            setAttempt(previous => previous + 1)
          }}>再読み込み</button>
        </div>
      )}
      {posts.length === 0 && current.unavailable === 0 && (
        <p className="members-empty" role="status">まだ投稿はありません。右下の＋から投稿できます。</p>
      )}
      <ul className="feed-list" aria-label="みんなの投稿">
        {posts.map(({ author, id, text, createdAt }) => (
          <li key={JSON.stringify([author.id, id])} className="feed-post">
            <div className="member-heading">
              <span className="member-avatar" aria-hidden="true">{[...author.name][0]}</span>
              <div className="member-info">
                <h2>{author.name}</h2>
                <span>{author.grade}・<time dateTime={createdAt}>{dateFormat.format(new Date(createdAt))}</time></span>
              </div>
            </div>
            <p>{text}</p>
          </li>
        ))}
      </ul>
    </>
  )
}
