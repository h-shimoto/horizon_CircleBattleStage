interface PostPageProps {
  draft: string
  onDraftChange: (text: string) => void
  onPost: (text: string) => void
}

export function PostPage({ draft, onDraftChange, onPost }: PostPageProps) {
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
        onChange={(event) => onDraftChange(event.target.value)}
        rows={5}
      />
      <button className="action-button primary-action" disabled={!draft.trim()} type="submit">
        投稿する
      </button>
    </form>
  )
}
