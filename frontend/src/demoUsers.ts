export interface DemoUser {
  id: string
  name: string
  grade: string
  post: string
  postedAt: string
  tags: string[]
  discord: string
}

export const demoUsers: DemoUser[] = [
  {
    id: 'demo-a',
    name: 'りく',
    grade: '1回生',
    post: '部室の予約をスマホからできるようにしたい。',
    postedAt: '昨日の投稿',
    tags: ['部室予約'],
    discord: 'riku_demo',
  },
  {
    id: 'demo-b',
    name: 'あおい',
    grade: '2回生',
    post: '空き時間を確認して、利用枠を取れるアプリを作ってみたい',
    postedAt: '2か月前の投稿',
    tags: ['部室予約'],
    discord: 'aoi_demo',
  },
]
