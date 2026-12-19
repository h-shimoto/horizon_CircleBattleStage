export function Brand() {
  return (
    <div className="brand">
      <svg viewBox="0 0 80 80" aria-hidden="true" fill="none" strokeWidth="7">
        <defs>
          <linearGradient id="brand-warm" x2=".35" y2="1">
            <stop stopColor="#ff984b" /><stop offset="1" stopColor="#ec477f" />
          </linearGradient>
          <linearGradient id="brand-cool" x2=".4" y2="1">
            <stop stopColor="#40b7f7" /><stop offset="1" stopColor="#365dea" />
          </linearGradient>
          <linearGradient id="brand-left" x2="0" y2="1">
            <stop stopColor="#ffb443" /><stop offset=".42" stopColor="#fc805e" /><stop offset="1" stopColor="#3269ed" />
          </linearGradient>
          <linearGradient id="brand-right" x2="0" y2="1">
            <stop stopColor="#5965e9" /><stop offset="1" stopColor="#984de0" />
          </linearGradient>
        </defs>
        <path stroke="url(#brand-warm)" d="M27 24v-9a11 11 0 0 0-22 0v12c0 22 20 35 32 17" />
        <path stroke="url(#brand-right)" d="M43 36c12-18 32-5 32 17v12a11 11 0 0 1-22 0v-9" />
        <path stroke="url(#brand-left)" d="M37 36C25 18 5 31 5 53v12a11 11 0 0 0 22 0v-9" />
        <path stroke="url(#brand-cool)" d="M53 24v-9a11 11 0 0 1 22 0v12c0 22-20 35-32 17" />
        <g strokeWidth="2.4" strokeLinecap="round">
          <path stroke="#f17867" d="M21 39v.5m8-.5v.5m-7 4q3 3 6 0" />
          <path stroke="#5d65da" d="M51 39v.5m8-.5v.5m-7 4q3 3 6 0" />
        </g>
      </svg>
      <span>Connect <b>Hack</b></span>
    </div>
  )
}

export function Doodle({ page }: { page: 'candidates' | 'received' | 'matches' }) {
  return (
    <svg aria-hidden="true" className="doodle" viewBox="0 0 178 80" fill="none">
      <path d="M2 52q27 12 19-7c-6-10-17 11 12 9M142 26q35-15 30 5t-16-1" stroke="#a99cf4" strokeWidth="2" strokeDasharray="3 4" />
      <path d="M31 3q1 9 9 10-8 1-9 10-1-9-9-10 8-1 9-10M146 50q2 12 12 13-10 2-12 13-2-11-12-13 10-1 12-13" fill="#ffb543" />
      <g transform="rotate(-10 66 36)">
        <path fill="url(#brand-warm)" d="M35 35a31 25 0 1 1 31 25l-19 7 3-11q-15-7-15-21" />
        <path stroke="white" strokeWidth="4" strokeLinecap="round" d="M58 30v2m18-2v2M61 40q6 7 12 0" />
      </g>
      <g transform="rotate(9 115 44)">
        <path fill="url(#brand-cool)" stroke="#f6f8ff" strokeWidth="3" d="M145 43a31 25 0 1 0-31 25l19 7-3-11q15-7 15-21" />
        <path stroke="white" strokeWidth="4" strokeLinecap="round" d="M102 38v2m18-2v2m-15 8q6 7 12 0" />
      </g>
      {page === 'matches'
        ? <path fill="#ea4678" d="M104 17Q86 6 96 2q6-2 8 4 3-6 8-4 10 4-8 15" />
        : <path stroke="#8360e8" strokeWidth="3" strokeLinecap="round" d="m100 12 2-8m5 11 7-6" />}
    </svg>
  )
}
