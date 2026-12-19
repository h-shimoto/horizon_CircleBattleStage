export const apiUrl = 'http://127.0.0.1:8000'
export type Reply = 'like' | 'pass'
export type SentLike = { id: string, name: string, likedAt: string }
export type Match = { id?: string, name: string, contact: string, is_new?: boolean }
export type Post = { id: string, text: string, createdAt: string }
export type Candidate = {
  id: string
  name: string
  grade: string
  post: string
  postedAt: string
  common_tags: string[]
  myPost?: Post
}

export const dateFormat = new Intl.DateTimeFormat('ja-JP', {
  year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Tokyo',
})

function hasText(value: unknown): value is string {
  return typeof value === 'string' && value.trim() !== ''
}

export class ApiError extends Error {
  status: number

  constructor(request: string, status: number) {
    super(request + ' failed: ' + status)
    this.status = status
  }
}

async function getList(path: string, userId: string, signal: AbortSignal): Promise<unknown[]> {
  const query = new URLSearchParams({ user_id: userId })
  const response = await fetch(apiUrl + path + '?' + query, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
    cache: 'no-store',
  })
  if (!response.ok) throw new ApiError('GET ' + path, response.status)
  const rows: unknown = await response.json()
  if (!Array.isArray(rows)) throw new Error('Invalid list')
  return rows
}

function parsePost(row: unknown): Post {
  const item = row as Record<string, unknown>
  if (!item || !hasText(item.post_id) || !hasText(item.text) ||
      !hasText(item.created_at) || !Number.isFinite(Date.parse(item.created_at))) {
    throw new Error('Invalid post')
  }
  return { id: item.post_id, text: item.text, createdAt: item.created_at }
}

export async function fetchPosts(userId: string, signal: AbortSignal): Promise<Post[]> {
  const rows = await getList('/posts', userId, signal)
  return rows.map(parsePost).sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt))
}

export async function deletePost(userId: string, postId: string) {
  const query = new URLSearchParams({ user_id: userId })
  const response = await fetch(apiUrl + '/posts/' + encodeURIComponent(postId) + '?' + query, {
    method: 'DELETE',
    signal: AbortSignal.timeout(10000),
  })
  if (response.status !== 204 && response.status !== 200) {
    throw new ApiError('DELETE /posts', response.status)
  }
}

export async function fetchCandidates(userId: string, signal: AbortSignal): Promise<Candidate[]> {
  return parseCandidates(await getList('/candidates', userId, signal))
}

export async function fetchReceivedLikes(userId: string, signal: AbortSignal): Promise<Candidate[]> {
  return parseCandidates(await getList('/likes/received', userId, signal))
}

export const sentDateFormat = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

export async function fetchSentLikes(userId: string, signal: AbortSignal): Promise<SentLike[]> {
  const rows = await getList('/likes/sent', userId, signal)
  // APIが返す返事待ちの人だけを、そのままの順で表示する。
  return rows.map(row => {
    const item = row as Record<string, unknown>
    if (!item || !hasText(item.user_id) || !hasText(item.name) ||
        !hasText(item.liked_at) || !Number.isFinite(Date.parse(item.liked_at))) {
      throw new Error('Invalid sent like')
    }
    return { id: item.user_id, name: item.name, likedAt: item.liked_at }
  })
}

function parseCandidates(rows: unknown[]): Candidate[] {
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
      // 旧APIの候補には自分の投稿がない。最新の投稿から推測しない。
      ...(item.my_post != null && { myPost: parsePost(item.my_post) }),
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
  if (!response.ok) throw new ApiError('POST /likes', response.status)
  if (response.status !== 201 || !hasText((await response.json())?.like_id)) {
    throw new Error('Invalid reply response')
  }
  return 'saved'
}

export async function fetchMatches(userId: string, signal: AbortSignal): Promise<Match[]> {
  const rows = await getList('/matches', userId, signal)
  return rows.map(row => {
    const item = row as Record<string, unknown>
    if (!item || !hasText(item.name) || !hasText(item.contact)) {
      throw new Error('Invalid match')
    }
    return {
      ...(hasText(item.user_id) && { id: item.user_id }),
      name: item.name, contact: item.contact,
      ...(item.is_new === true && { is_new: true }),
    }
  })
}

export async function markMatchesSeen(userId: string, ids: string[], signal: AbortSignal): Promise<void> {
  if (!ids.length) return
  const response = await fetch(apiUrl + '/matches/seen', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, match_user_ids: ids }),
    signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
  })
  if (!response.ok) throw new ApiError('POST /matches/seen', response.status)
}
