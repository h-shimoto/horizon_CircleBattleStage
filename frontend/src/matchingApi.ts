export const apiUrl = 'http://127.0.0.1:8000'
export type Reply = 'like' | 'pass'
export type Match = { name: string, contact: string }
export type Candidate = {
  id: string
  name: string
  grade: string
  post: string
  postedAt: string
  common_tags: string[]
}

const dateFormat = new Intl.DateTimeFormat('ja-JP', {
  year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Tokyo',
})

function hasText(value: unknown): value is string {
  return typeof value === 'string' && value.trim() !== ''
}

async function getList(path: string, userId: string, signal: AbortSignal): Promise<unknown[]> {
  const query = new URLSearchParams({ user_id: userId })
  const response = await fetch(apiUrl + path + '?' + query, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
    cache: 'no-store',
  })
  if (!response.ok) throw new Error('GET ' + path + ' failed')
  const rows: unknown = await response.json()
  if (!Array.isArray(rows)) throw new Error('Invalid list')
  return rows
}

export async function fetchCandidates(userId: string, signal: AbortSignal): Promise<Candidate[]> {
  const rows = await getList('/candidates', userId, signal)
  return rows.map(row => {
    const item = row as Record<string, unknown>
    if (!item || !hasText(item.user_id) || !hasText(item.name) ||
        !Number.isInteger(item.grade) || !hasText(item.text) || !hasText(item.created_at) ||
        !Array.isArray(item.common_tags) || !item.common_tags.every(hasText)) {
      throw new Error('Invalid candidate')
    }
    // 共通タグと表示順はAPIの結果をそのまま使う。連絡先や返事は取り込まない。
    return {
      id: item.user_id, name: item.name, grade: item.grade + '回生',
      post: item.text, postedAt: dateFormat.format(new Date(item.created_at)),
      common_tags: item.common_tags,
    }
  })
}

export async function saveReply(from: string, to: string, answer: Reply) {
  const response = await fetch(apiUrl + '/likes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ from_user_id: from, to_user_id: to, answer }),
    signal: AbortSignal.timeout(10000),
  })
  if (response.status === 409) return 'answered'
  if (response.status !== 201 || !hasText((await response.json())?.like_id)) {
    throw new Error('Invalid reply response')
  }
  return 'saved'
}

// F8-1 のURL・返却形式はバックエンド実装時に照合する。
export async function fetchMatches(userId: string, signal: AbortSignal): Promise<Match[]> {
  const rows = await getList('/matches', userId, signal)
  return rows.map(row => {
    const item = row as Record<string, unknown>
    if (!item || !hasText(item.name) || !hasText(item.contact)) {
      throw new Error('Invalid match')
    }
    return { name: item.name, contact: item.contact }
  })
}
