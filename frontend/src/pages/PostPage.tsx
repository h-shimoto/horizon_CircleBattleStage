interface PostPageProps {
  draft: string
  sending: boolean
  error: string | null
  onDraftChange: (text: string) => void
  onPost: (text: string) => void
}

export function PostPage({ draft, sending, error, onDraftChange, onPost }: PostPageProps) {
  return (
    <form
      className="post-composer"
      onSubmit={(event) => {
        event.preventDefault()
        const text = draft.trim()
        if (text) onPost(text)
      }}
    >
      <p className="post-hint" id="post-hint">
        やってみたい技術や作りたいものをつぶやいてみよう。
      </p>
      <textarea
        aria-label="投稿本文"
        aria-describedby="post-hint"
        placeholder="例：Fletで部室の予約botを作りたい"
        value={draft}
        disabled={sending}
        onChange={(event) => onDraftChange(event.target.value)}
        rows={5}
      />
      {error && <p role="alert">{error}</p>}
      <button className="action-button primary-action" disabled={sending || !draft.trim()} type="submit">
        {sending ? '投稿中…' : '投稿する'}
      </button>
    </form>
  )
}
