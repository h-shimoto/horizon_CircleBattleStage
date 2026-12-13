import type { Member } from '../demoUsers'

export function MatchesPage({ matches }: { matches: Member[] }) {
  if (matches.length === 0) {
    return <p className="members-empty" role="status">成立したマッチはまだありません。</p>
  }

  return (
    <ul className="matches-list" aria-label="成立した相手">
      {matches.map((member) => (
        <li className="match-card" key={member.id}>
          <div className="member-heading">
            <span className="member-avatar large" aria-hidden="true">{member.name.slice(0, 1)}</span>
            <h2>{member.name}</h2>
          </div>
          {member.discord && (
            <dl className="contact-band">
              <dt>Discord</dt>
              <dd>{member.discord}</dd>
            </dl>
          )}
        </li>
      ))}
    </ul>
  )
}
