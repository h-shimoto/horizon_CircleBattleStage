import type { Candidate, Reply } from '../matchingApi'

interface CandidatesPageProps {
  candidates: Candidate[]
  pending?: string | null
  onReply: (id: string, reply: Reply) => void
}

export function CandidatesPage({ candidates, onReply, pending = null }: CandidatesPageProps) {
  if (candidates.length === 0) {
    return <p className="members-empty" role="status">今は候補の部員がいません。</p>
  }

  return (
    <ul className="candidate-list" aria-label="候補の部員">
      {candidates.map((member) => {
        const commonTags = member.common_tags

        return (
          <li key={member.id} className="candidate-card">
            <article aria-label={member.name + 'の詳細'}>
              <div className="member-heading">
                <span className="member-avatar large" aria-hidden="true">{member.name.slice(0, 1)}</span>
                <div className="member-info">
                  <h2>{member.name}</h2>
                  <span>{member.grade}・{member.postedAt}</span>
                </div>
              </div>
              {commonTags.length > 0 && (
                <ul className="candidate-tags" aria-label="共通タグ">
                  {commonTags.map((tag) => <li key={tag}>#{tag}</li>)}
                </ul>
              )}
              <dl className="paired-posts">
                <div className="member-post">
                  <dt>相手の投稿</dt>
                  <dd>{member.post}</dd>
                </div>
                {member.myPost && (
                  <div className="member-post my-post">
                    <dt>あなたの投稿</dt>
                    <dd>{member.myPost.text}</dd>
                  </div>
                )}
              </dl>
              {pending === member.id && <span role="status">返事を保存しています…</span>}
              <div className="candidate-actions">
                <button type="button" disabled={pending !== null} className="action-button primary-action"
                  onClick={() => onReply(member.id, 'like')}>
                  話してみたい
                </button>
                <button type="button" disabled={pending !== null} className="action-button secondary-action"
                  onClick={() => onReply(member.id, 'pass')}>
                  今回はパス
                </button>
              </div>
            </article>
          </li>
        )
      })}
    </ul>
  )
}
