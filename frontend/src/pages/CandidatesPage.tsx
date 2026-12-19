import { useState } from 'react'
import { Icon } from '../Icon'
import type { Candidate, Reply } from '../matchingApi'

interface CandidatesPageProps {
  candidates: Candidate[]
  pending?: string | null
  received?: boolean
  onReply: (id: string, reply: Reply) => void
}

function PostBeam() {
  return (
    <svg className="post-beam" aria-hidden="true" viewBox="0 0 96 44" fill="none">
      <path d="M4 22H92" stroke="var(--line)" strokeDasharray="3 3" strokeWidth="2" />
      <path className="beam-pulse" d="M4 22H92" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      <circle cx="4" cy="22" r="4" fill="currentColor" />
      <circle cx="92" cy="22" r="4" fill="var(--muted)" />
      <circle cx="48" cy="22" r="18" fill="white" stroke="var(--line)" strokeWidth="1.8" />
      <g transform="rotate(-40 48 22)" strokeWidth="2.2" strokeLinecap="round">
        <rect x="37" y="17.5" width="13" height="9" rx="4.5" stroke="currentColor" />
        <rect x="46" y="17.5" width="13" height="9" rx="4.5" stroke="var(--muted)" />
      </g>
    </svg>
  )
}

function ReplyButtons({ member, pending, onReply }: Omit<CandidatesPageProps, 'candidates'> & { member: Candidate }) {
  const [confirming, setConfirming] = useState(false)
  const disabled = pending != null
  return (
    <div className="candidate-actions">
      {confirming && <p role="status">{member.name}さんをパスすると、お互いの候補から消えます。</p>}
      <button type="button" disabled={disabled} className="action-button primary-action"
        onClick={() => {
          setConfirming(false)
          onReply(member.id, confirming ? 'pass' : 'like')
        }}>
        {!confirming && <Icon name="chat" />}{confirming ? 'パスする' : '話してみたい'}
      </button>
      <button type="button" disabled={disabled} className="action-button secondary-action"
        onClick={() => setConfirming(!confirming)}>
        {confirming ? 'キャンセル' : '今回はパス'}
      </button>
    </div>
  )
}

export function CandidatesPage({ candidates, onReply, pending = null, received = false }: CandidatesPageProps) {
  if (candidates.length === 0) {
    return <p className="members-empty" role="status">{received ? 'まだ「話してみたい」は届いていません。' : '今は候補の部員がいません。'}</p>
  }

  return (
    <ul className="candidate-list" aria-label={received ? "「話してみたい」を送ってくれた部員" : "候補の部員"}>
      {candidates.map((member) => {
        const commonTags = member.common_tags

        return (
          <li key={JSON.stringify([member.id, member.myPost?.id, member.post])} className="candidate-card">
            <article aria-label={member.name + 'の詳細'}>
              <div className="member-heading">
                <span className="member-avatar large" aria-hidden="true">{member.name.slice(0, 1)}</span>
                <div className="member-info">
                  <h2>{member.name}</h2>
                  {received && <span>あなたに「話してみたい」を送りました</span>}
                  <span>{member.grade}・{member.postedAt}</span>
                </div>
                {commonTags.length > 0 && (
                  <ul className="candidate-tags" aria-label="共通タグ">
                    {commonTags.map((tag) => <li key={tag}>#{tag}</li>)}
                  </ul>
                )}
              </div>
              <dl className={member.myPost ? 'paired-posts connected' : 'paired-posts'}>
                <div className="member-post">
                  <dt>相手の投稿</dt>
                  <dd>{member.post}</dd>
                </div>
                {member.myPost && (
                  <div className="member-post my-post">
                    <dt><PostBeam />あなたの投稿</dt>
                    <dd>{member.myPost.text}</dd>
                  </div>
                )}
              </dl>
              {pending === member.id && <span role="status">返事を保存しています…</span>}
              <ReplyButtons member={member} pending={pending} onReply={onReply} />
            </article>
          </li>
        )
      })}
    </ul>
  )
}
