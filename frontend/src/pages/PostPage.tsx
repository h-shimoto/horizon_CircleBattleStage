interface PostPageProps {
  draft: string
  sending: boolean
  error: string | null
  onDraftChange: (text: string) => void
  onPost: (text: string) => void
}

export function PostPage({ draft, sending, error, onDraftChange, onPost }: PostPageProps) {
  const text = draft.trim()
  const count = Array.from(text).length
  const limit = 100
  const tooLong = count > limit
  const canPost = !sending && count > 0 && !tooLong

  return (
    <form
      className="post-composer"
      onSubmit={(event) => {
        event.preventDefault()
        if (canPost) onPost(text)
      }}
    >
      <p className="post-hint" id="post-hint">
        やってみたい技術や作りたいものをつぶやいてみよう。
      </p>
      <textarea
        aria-label="投稿本文"
        aria-describedby="post-hint post-count"
        aria-invalid={tooLong}
        placeholder="例：Fletで部室の予約botを作りたい"
        value={draft}
        disabled={sending}
        onChange={(event) => onDraftChange(event.target.value)}
        rows={5}
      />
      <div className="compose-footer">
        <div id="post-count" className="post-count" data-over={tooLong}>
          <svg aria-hidden="true" viewBox="0 0 32 32">
            <circle cx="16" cy="16" r="13" stroke="#dce6f7" />
            <circle cx="16" cy="16" r="13" pathLength={limit} strokeDasharray={limit}
              strokeDashoffset={Math.max(0, limit - count)} stroke="currentColor" />
          </svg>
          <span>{count} / {limit} 文字</span>
        </div>
        <button className="action-button primary-action" disabled={!canPost} type="submit">
          {sending ? '投稿中…' : '投稿する'}
        </button>
      </div>
      {tooLong && <p role="alert">あと{count - limit}文字減らすと投稿できます。</p>}
      {error && <p role="alert">{error}</p>}
    </form>
  )
}
