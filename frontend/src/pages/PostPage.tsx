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
      <textarea
        aria-label="投稿本文"
        placeholder="部室の予約をスマホからできるようにしたい。"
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
