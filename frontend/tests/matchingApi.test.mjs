import assert from 'node:assert/strict'
import test from 'node:test'
import { demoLists, initialDemo, replyInDemo } from '../src/demoUsers.ts'
import { watchVisible } from '../src/watchVisible.ts'
import { ApiError, deletePost, fetchCandidates, fetchMatches, fetchPosts, saveReply } from '../src/matchingApi.ts'

const signal = new AbortController().signal

test('仮ユーザーがパスすると双方の候補からそのペアだけが消える', () => {
  const state = replyInDemo(initialDemo, 'demo-a', 'demo-c', 'pass')
  assert.deepEqual(demoLists(state, 'demo-a').candidates.map(user => user.id), ['demo-b'])
  assert.deepEqual(demoLists(state, 'demo-c').candidates, [])
})

test('仮ユーザーが「話してみたい」を選ぶと相手は引き続き返事ができる', () => {
  const state = replyInDemo(initialDemo, 'demo-a', 'demo-c', 'like')
  assert.deepEqual(demoLists(state, 'demo-c').candidates.map(user => user.id), ['demo-a'])
  const matched = replyInDemo(state, 'demo-c', 'demo-a', 'like')
  assert.deepEqual(demoLists(matched, 'demo-a').matches.map(item => item.id), ['demo-c'])
  assert.deepEqual(demoLists(matched, 'demo-c').matches.map(item => item.id), ['demo-a'])
})

test('候補の自動更新は重複せず、非表示で休止、復帰で再開、画面を離れると中止する', async t => {
  const doc = Object.assign(new EventTarget(), { hidden: false })
  const timers = new Set()
  globalThis.document = doc
  globalThis.window = {
    setTimeout(fn, delay) {
      assert.equal(delay, 5000)
      timers.add(fn)
      return fn
    },
    clearTimeout(fn) { timers.delete(fn) },
  }
  t.after(() => {
    delete globalThis.document
    delete globalThis.window
  })
  const calls = []
  const stop = watchVisible(async signal => { calls.push(signal) })
  assert.equal(timers.size, 1)
  const change = hidden => {
    doc.hidden = hidden
    doc.dispatchEvent(new Event('visibilitychange'))
  }
  change(true)
  assert.equal(timers.size, 0)
  change(false)
  change(true)
  change(false)
  assert.equal(calls.length, 1)
  await Promise.resolve()
  assert.equal(timers.size, 1)
  stop()
  assert.equal(calls[0].aborted, true)
  change(false)
  assert.equal(timers.size, 0)
  assert.equal(calls.length, 1)
})

test('投稿一覧は新しい順。削除時には選択ユーザーと対象の投稿IDを使う', async t => {
  const send = t.mock.method(globalThis, 'fetch', async url => {
    const request = new URL(url)
    assert.equal(request.pathname, '/posts')
    assert.equal(request.searchParams.get('user_id'), 'A+B')
    return Response.json([
      { post_id: 'one', text: '古い投稿', created_at: '2026-12-17T12:00:00+09:00' },
      { post_id: 'two #2', text: '新しい投稿', created_at: '2026-12-17T08:00:00Z' },
    ])
  })
  const posts = await fetchPosts('A+B', signal)
  assert.deepEqual(posts.map(post => post.text), ['新しい投稿', '古い投稿'])
  send.mock.mockImplementation(async (url, options) => {
    assert.equal(options.method, 'DELETE')
    const request = new URL(url)
    assert.equal(request.pathname, '/posts/two%20%232')
    assert.equal(request.searchParams.get('user_id'), 'A+B')
    return new Response(null, { status: 204 })
  })
  await deletePost('A+B', posts[0].id)
  send.mock.mockImplementation(async () => new Response(null, { status: 403 }))
  await assert.rejects(deletePost('b', posts[0].id), err => err instanceof ApiError && err.status === 403)
})

test('候補ごとに対応する自分の投稿を返し、相手の本文と混同しない', async t => {
  const created_at = '2026-12-15T15:00:00Z'
  t.mock.method(globalThis, 'fetch', async () => Response.json(['b', 'c'].map(id => ({
    user_id: id, name: id, grade: 1, text: '相手' + id, created_at, common_tags: [],
    my_post: { post_id: 'p' + id, text: '自分' + id, created_at },
  }))))
  const rows = await fetchCandidates('a', signal)
  assert.deepEqual(rows.map(c => [c.post, c.myPost.id, c.myPost.text]), [
    ['相手b', 'pb', '自分b'], ['相手c', 'pc', '自分c'],
  ])
})

test('候補はAPIの共通タグだけを使い、日付は日本時間で表示する', async t => {
  t.mock.method(globalThis, 'fetch', async url => {
    const request = new URL(url)
    assert.equal(request.pathname, '/candidates')
    assert.equal(request.searchParams.get('user_id'), 'A+B')
    return Response.json([{
      user_id: 'b', name: 'ラン', grade: 2, common_tags: ['自動化'], text: 'Python と Discord',
      created_at: '2026-12-13T16:30:00Z', contact: 'hidden', answer: 'like',
    }])
  })
  assert.deepEqual(await fetchCandidates('A+B', signal), [{
    id: 'b', name: 'ラン', grade: '2回生', common_tags: ['自動化'],
    post: 'Python と Discord', postedAt: '2026年12月14日',
  }])
})

test('返事の方向と内容を保持し、保存成功と回答済みを区別する', async t => {
  const send = t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(new URL(url).pathname, '/likes')
    assert.equal(options.method, 'POST')
    assert.deepEqual(JSON.parse(options.body), { from_user_id: 'a', to_user_id: 'b', answer: 'like' })
    return Response.json({ like_id: 'a_b' }, { status: 201 })
  })
  assert.equal(await saveReply('a', 'b', 'like'), 'saved')
  send.mock.mockImplementation(async () => new Response(null, { status: 409 }))
  assert.equal(await saveReply('b', 'a', 'pass'), 'answered')
})

test('失敗時や保存IDがないときは成功扱いにしない', async t => {
  const send = t.mock.method(globalThis, 'fetch')
  for (const status of [201, 404, 422, 500]) {
    send.mock.mockImplementation(async () => Response.json({}, { status }))
    await assert.rejects(saveReply('a', 'b', 'pass'))
  }
})

test('マッチは同名でもIDで識別し、旧APIの応答や空配列とエラーを区別する', async t => {
  const get = t.mock.method(globalThis, 'fetch', async () =>
    Response.json([{ name: 'ソラ', contact: 'demo', answer: 'like' }]))
  assert.deepEqual(await fetchMatches('b', signal), [{ name: 'ソラ', contact: 'demo' }])
  get.mock.mockImplementation(async () => Response.json([
    { user_id: 'a', name: 'ソラ', contact: 'one' },
    { user_id: 'c', name: 'ソラ', contact: 'two' },
  ]))
  assert.deepEqual((await fetchMatches('b', signal)).map(item => item.id), ['a', 'c'])
  get.mock.mockImplementation(async () => Response.json([]))
  assert.deepEqual(await fetchMatches('b', signal), [])
  get.mock.mockImplementation(async () => new Response(null, { status: 404 }))
  await assert.rejects(fetchMatches('b', signal))
  get.mock.mockImplementation(async () => Response.json([{ name: 'ソラ', discord: 'old' }]))
  await assert.rejects(fetchMatches('b', signal))
})
