import { dateFormat, type Candidate, type Match, type Post, type Reply, type SentLike } from './matchingApi.ts'

export interface Member {
  id: string
  name: string
  grade: string
  contact?: string
}

export const demoUsers: Member[] = [
  {
    id: 'demo-a',
    name: 'りく',
    grade: '1回生',
    contact: 'riku_demo',
  },
  {
    id: 'demo-b',
    name: 'あおい',
    grade: '2回生',
    contact: 'aoi_demo',
  },
  { id: 'demo-c', name: 'ももこ', grade: '2回生', contact: 'momoko_demo' },
]

type DemoPair = {
  postIds: Record<string, string>
  tags: string[]
  replies: Record<string, Reply>
  likedAt?: string
}

type DemoState = {
  posts: Record<string, Post[]>
  pairs: DemoPair[]
}

export const initialDemo: DemoState = {
  posts: {
    'demo-a': [
      { id: 'a2', text: '部室の予約をスマホからできるようにしたい。', createdAt: '2026-12-17T21:10:00+09:00' },
      { id: 'a1', text: 'PythonでDiscordの通知ボットを作りたい。', createdAt: '2026-12-15T18:40:00+09:00' },
    ],
    'demo-b': [
      { id: 'b1', text: '部室の空き時間を確認して、利用枠を取れるアプリを作ってみたい。', createdAt: '2026-12-16T17:30:00+09:00' },
    ],
    'demo-c': [
      { id: 'c1', text: 'Discordで勉強会の開始を知らせるボットを作りたい。', createdAt: '2026-12-17T12:00:00+09:00' },
    ],
  },
  pairs: [
    { postIds: { 'demo-a': 'a1', 'demo-c': 'c1' }, tags: ['Python', 'Discord'], replies: {} },
    { postIds: { 'demo-a': 'a2', 'demo-b': 'b1' }, tags: ['部室予約'], replies: {} },
  ],
}

function matched(pair: DemoPair) {
  return Object.keys(pair.postIds).every(id => pair.replies[id] === 'like')
}

export function demoLists(state: DemoState, userId: string) {
  const candidates: Candidate[] = []
  const matches: Match[] = []
  const sent: SentLike[] = []
  const received: Candidate[] = []
  for (const pair of state.pairs) {
    if (!pair.postIds[userId]) continue
    const other = demoUsers.find(user => user.id !== userId && pair.postIds[user.id])
    if (!other) continue
    if (pair.replies[userId] === 'like' && !pair.replies[other.id] && pair.likedAt) {
      sent.push({ id: other.id, name: other.name, likedAt: pair.likedAt })
    }
    if (matched(pair) && other.contact) matches.push({ id: other.id, name: other.name, contact: other.contact })
    if (pair.replies[userId] || pair.replies[other.id] === 'pass') continue
    const myPost = state.posts[userId].find(post => post.id === pair.postIds[userId])
    const theirPost = state.posts[other.id].find(post => post.id === pair.postIds[other.id])
    if (!myPost || !theirPost) continue
    const candidate: Candidate = {
      id: other.id, name: other.name, grade: other.grade, common_tags: pair.tags,
      post: theirPost.text, postedAt: dateFormat.format(new Date(theirPost.createdAt)), myPost,
    }
    if (pair.replies[other.id] === 'like') received.push(candidate)
    else candidates.push(candidate)
  }
  sent.sort((a, b) => Date.parse(b.likedAt) - Date.parse(a.likedAt))
  return { candidates, matches, received, sent }
}

export function addDemoPost(state: DemoState, userId: string, post: Post): DemoState {
  // デモは既存の組み合わせを保ち、まだペアのない部員とだけ新たに組み合わせる。
  const pairs = [...state.pairs]
  for (const other of demoUsers) {
    if (other.id === userId || pairs.some(pair => pair.postIds[userId] && pair.postIds[other.id])) continue
    const latest = state.posts[other.id][0]
    if (latest) pairs.push({ postIds: { [userId]: post.id, [other.id]: latest.id }, tags: [], replies: {} })
  }
  return { posts: { ...state.posts, [userId]: [post, ...state.posts[userId]] }, pairs }
}

export function deleteDemoPost(state: DemoState, userId: string, postId: string): DemoState {
  const remaining = state.posts[userId].filter(post => post.id !== postId)
  return {
    posts: { ...state.posts, [userId]: remaining },
    pairs: state.pairs.filter(pair => pair.postIds[userId] !== postId || matched(pair)),
  }
}

export function replyInDemo(state: DemoState, userId: string, to: string, answer: Reply): DemoState {
  const pairs = state.pairs.map(pair => {
    if (!pair.postIds[userId] || !pair.postIds[to]) return pair
    const likedAt = answer === 'like' ? new Date().toISOString() : pair.likedAt
    return { ...pair, likedAt, replies: { ...pair.replies, [userId]: answer } }
  })
  return { ...state, pairs }
}
