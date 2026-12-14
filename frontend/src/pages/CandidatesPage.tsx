import type { Member } from '../demoUsers'
import type { Reply } from '../matchingApi'

type Candidate = Member & { common_tags?: string[] }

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
        const commonTags = member.common_tags ?? []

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
              <blockquote className="member-post">「{member.post}」</blockquote>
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
