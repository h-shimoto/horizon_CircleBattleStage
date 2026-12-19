export function Brand() {
  return (
    <div className="brand">
      <svg viewBox="0 0 70 58" aria-hidden="true" stroke="currentColor" strokeWidth="2.3" strokeLinejoin="round">
        <g transform="rotate(-9 25 23)">
          <path fill="var(--mint)" d="M14 6h21q10 0 10 10v11q0 9-10 9H20L9 43l1-8Q4 33 4 26V16Q4 6 14 6Z" />
          <path d="m19 15-6 6 6 5m10-11 6 6-6 5" fill="none" strokeLinecap="round" />
        </g>
        <g transform="rotate(8 46 35)">
          <path fill="var(--peach)" d="M35 21h21q9 0 9 9v9q0 7-6 9l1 6-10-5H35q-9 0-9-9V30q0-9 9-9Z" />
          <path d="M38 31v3m15-3v3m-12 4q4 5 9 0" fill="none" strokeLinecap="round" />
        </g>
        <path d="m54 2 2 6 6 2-6 2-2 6-2-6-6-2 6-2Z" fill="var(--lemon)" strokeWidth="1.6" />
      </svg>
      <span>Connect <b>Hack</b></span>
    </div>
  )
}

export function Doodle({ page }: { page: 'post' | 'candidates' | 'matches' }) {
  return (
    <svg aria-hidden="true" className="doodle" viewBox="0 0 228 104" stroke="currentColor"
      strokeWidth="2.1" fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path strokeWidth="1.6" strokeDasharray="4 5" d="M5 73C49 94 67 48 43 52S53 94 103 52" />
      <path d="m67 18 3 8 7 3-7 3-3 8-3-8-7-3 7-3Z" fill="var(--lemon)" />
      <path d="M204 58v12m-6-6h12M84 87v8m-4-4h8" stroke="#21816f" />
      {page === 'post' && (
        <>
          <g transform="rotate(-7 135 61)">
            <path d="M94 79V35q0-8 8-8h61q8 0 8 8v44" fill="var(--mint)" />
            <rect x="101" y="34" width="63" height="40" rx="3" fill="#fffcf0" />
            <path d="M85 79h95q-1 10-10 10H96q-9 0-11-10Z" fill="var(--peach)" />
            <path d="M123 79v4h19v-4M119 49v4m27-4v4m-20 5q6 8 13 0" />
            <path stroke="var(--peach)" strokeWidth="4" d="M113 59h6m27 0h6" />
          </g>
          <path fill="var(--sky)" d="m162 19 57-14-26 38-8-15-11 6 3-11Z" />
          <path d="m174 34 11-6 34-23-42 18" />
          <path d="m88 14 5 6m8-12 1 8" strokeWidth="3" stroke="#db784b" />
        </>
      )}
      {page === 'candidates' && (
        <>
          <g transform="rotate(-8 120 45)">
            <rect x="87" y="15" width="73" height="54" rx="19" fill="var(--sky)" />
            <path d="M101 66 95 79l24-10" fill="var(--sky)" />
            <path d="M108 36v5m26-5v5m-20 4q7 9 14 0" />
          </g>
          <g transform="rotate(8 162 65)">
            <rect x="132" y="39" width="60" height="44" rx="16" fill="var(--peach)" />
            <path d="m179 81 7 11-20-9" fill="var(--peach)" />
            <path d="M150 55v4m24-4v4m-18 5q6 7 12 0" />
          </g>
          <path d="m176 22 4-10m6 16 9-6" />
        </>
      )}
      {page === 'matches' && (
        <g transform="rotate(-6 140 52)">
          <path d="m92 43 44-32q5-4 10 0l43 32v46H92Z" fill="var(--mint)" />
          <rect x="102" y="24" width="77" height="52" rx="4" fill="#fffdf4" />
          <path d="m92 43 49 29 48-29v46H92Z" fill="var(--mint)" />
          <path d="m92 89 43-27q5-3 11 0l43 27" fill="var(--mint)" />
          <path d="M141 54q-23-15-12-21 6-3 12 4 6-7 12-4 11 6-12 21Z" fill="var(--peach)" />
          <path d="m185 27 6-8m0 16 10-4" />
        </g>
      )}
    </svg>
  )
}
