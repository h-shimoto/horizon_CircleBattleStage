import { useEffect, useRef, useState } from 'react'
import { Icon } from '../Icon'
import { ApiError, deletePost, fetchPosts, type Post } from '../matchingApi'

const timestamp = new Intl.DateTimeFormat('ja-JP', {
  year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit',
  timeZone: 'Asia/Tokyo',
})

interface Props {
  userId: string
  sending: boolean
  demoPosts?: Post[]
  onDemoDelete: (postId: string) => void
  onDeleted: () => void
}

// 投稿画面を開くたびに取得する。ユーザー切り替え時はApp側のkeyで履歴も破棄する。
export function PostHistory({ userId, sending, demoPosts, onDemoDelete, onDeleted }: Props) {
  const [posts, setPosts] = useState<Post[]>([])
  const [status, setStatus] = useState<'loading' | 'ready' | 'error' | 'unavailable'>(
    demoPosts ? 'ready' : 'loading',
  )
  const [selected, setSelected] = useState<Post | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const history = demoPosts ?? posts

  useEffect(() => {
    if (selected) dialog.current?.showModal()
  }, [selected])

  useEffect(() => {
    if (status !== 'loading') return
    const controller = new AbortController()
    fetchPosts(userId, controller.signal).then(items => {
      if (controller.signal.aborted) return
      setPosts(items)
      setStatus('ready')
    }).catch(reason => {
      if (controller.signal.aborted) return
      setStatus(reason instanceof ApiError && reason.status === 405 ? 'unavailable' : 'error')
    })
    return () => controller.abort()
  }, [status, userId])

  async function remove() {
    if (!selected || deleting) return
    setDeleting(true)
    try {
      if (demoPosts) {
        onDemoDelete(selected.id)
      } else {
        await deletePost(userId, selected.id)
        setPosts(previous => previous.filter(post => post.id !== selected.id))
      }
      setMessage('投稿を削除しました。')
      onDeleted()
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 403) {
        setError('この投稿を削除する権限がありません。')
      } else {
        // タイムアウト時も、削除が完了している可能性がある。
        setError('削除結果を確認できませんでした。投稿一覧を確認してください。')
        setStatus('loading')
      }
    } finally {
      setDeleting(false)
      dialog.current?.close()
    }
  }

  return (
    <section className="post-history" aria-labelledby="history-title">
      <h2 id="history-title"><Icon name="book" />自分の投稿</h2>
      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}
      {status === 'loading' && <p role="status">投稿を読み込んでいます…</p>}
      {status === 'unavailable' && <p className="post-hint">この環境ではまだ投稿履歴を利用できません。</p>}
      {status === 'error' && (
        <div className="history-error">
          <span role="alert">投稿履歴を取得できませんでした。</span>
          <button type="button" className="action-button secondary-action"
            onClick={() => setStatus('loading')}>再読み込み</button>
        </div>
      )}
      {status === 'ready' && (history.length === 0
        ? <p className="members-empty" role="status">まだ投稿はありません。</p>
        : <ul className="history-list">
            {history.map(post => (
              <li key={post.id} className="history-post">
                <div>
                  <p>{post.text}</p>
                  <time dateTime={post.createdAt}>{timestamp.format(new Date(post.createdAt))}</time>
                </div>
                <button type="button" className="action-button delete-action"
                  disabled={sending || deleting} aria-label={'削除：' + post.text}
                  onClick={() => {
                    setMessage('')
                    setError('')
                    setSelected(post)
                  }}><Icon name="trash" />削除</button>
              </li>
            ))}
          </ul>
      )}
      <dialog ref={dialog} className="delete-dialog" aria-labelledby="delete-title"
        aria-describedby="delete-text delete-note"
        onCancel={event => { if (deleting) event.preventDefault() }}
        onClose={() => setSelected(null)}>
        <h2 id="delete-title">この投稿を削除しますか？</h2>
        <p id="delete-text">{selected?.text}</p>
        <p id="delete-note">この投稿に関する候補は消えます。成立済みのマッチは残ります。</p>
        <div className="dialog-actions">
          <button type="button" disabled={deleting} className="action-button secondary-action"
            onClick={() => dialog.current?.close()}>キャンセル</button>
          <button type="button" disabled={deleting} className="action-button confirm-delete"
            onClick={remove}>{deleting ? '削除中…' : '削除する'}</button>
        </div>
      </dialog>
    </section>
  )
}
