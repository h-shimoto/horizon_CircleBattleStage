import { useState } from 'react'
import type { DemoUser } from '../demoUsers'

interface CandidatesPageProps {
  candidates: DemoUser[]
  onReply: (id: string, reply: 'like' | 'pass') => void
}

export function CandidatesPage({ candidates, onReply }: CandidatesPageProps) {
  const [selectedId, setSelectedId] = useState<string>()
  const selected = candidates.find((member) => member.id === selectedId) ?? candidates[0]

  if (!selected) {
    return <p className="members-empty" role="status">今は候補の部員がいません。</p>
  }

  return (
    <div className="candidate-layout">
      <ul className="candidate-list" aria-label="候補の部員">
        {candidates.map((member) => (
          <li key={member.id}>
            <button
              type="button"
              className="candidate-option"
              aria-pressed={member.id === selected.id}
              onClick={() => setSelectedId(member.id)}
            >
              <span className="member-avatar" aria-hidden="true">{member.name.slice(0, 1)}</span>
              <span className="member-info">
                <strong>{member.name}</strong>
                <span>{member.grade}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>

      <article className="candidate-detail" aria-label={selected.name + 'の詳細'}>
        <div className="member-heading">
          <span className="member-avatar large" aria-hidden="true">{selected.name.slice(0, 1)}</span>
          <div className="member-info">
            <h2>{selected.name}</h2>
            <span>{selected.postedAt}</span>
          </div>
        </div>
        <blockquote className="member-post">「{selected.post}」</blockquote>
        <div className="candidate-actions">
          <button type="button" className="action-button primary-action" onClick={() => onReply(selected.id, 'like')}>
            話してみたい
          </button>
          <button type="button" className="action-button secondary-action" onClick={() => onReply(selected.id, 'pass')}>
            今回はパス
          </button>
        </div>
      </article>
    </div>
  )
}
