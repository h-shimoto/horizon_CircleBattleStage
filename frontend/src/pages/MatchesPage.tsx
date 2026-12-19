import type { Match } from '../matchingApi'

export function MatchesPage({ matches }: { matches: Match[] }) {
  if (matches.length === 0) {
    return <p className="members-empty" role="status">成立したマッチはまだありません。</p>
  }

  return (
    <ul className="matches-list" aria-label="成立した相手">
      {matches.map((member) => (
        <li className="match-card" key={member.id ?? member.contact}>
          <div className="member-heading">
            <span className="member-avatar large" aria-hidden="true">{member.name.slice(0, 1)}</span>
            <h2>{member.name}</h2>
            {member.is_new && <span className="match-new-label">NEW</span>}
          </div>
          <dl className="contact-band">
            <dt>Discord</dt>
            <dd>{member.contact}</dd>
          </dl>
        </li>
      ))}
    </ul>
  )
}
