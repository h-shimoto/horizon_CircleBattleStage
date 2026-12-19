import assert from 'node:assert/strict'
import test from 'node:test'
import { demoLists, initialDemo, replyInDemo } from '../src/demoUsers.ts'
import { watchVisible } from '../src/watchVisible.ts'
import { ApiError, deletePost, fetchCandidates, fetchMatches, fetchPosts, fetchSentLikes, markMatchesSeen, sentDateFormat, saveReply } from '../src/matchingApi.ts'

const signal = new AbortController().signal

test('仮ユーザーがパスすると双方の候補からそのペアだけが消える', () => {
  const state = replyInDemo(initialDemo, 'demo-a', 'demo-c', 'pass')
  assert.deepEqual(demoLists(state, 'demo-a').candidates.map(user => user.id), ['demo-b'])
  assert.deepEqual(demoLists(state, 'demo-c').candidates, [])
})

test('仮ユーザーが「話してみたい」を選ぶと相手は引き続き返事ができる', () => {
  const state = replyInDemo(initialDemo, 'demo-a', 'demo-c', 'like')
  assert.deepEqual(demoLists(state, 'demo-c').received.map(user => user.id), ['demo-a'])
  const matched = replyInDemo(state, 'demo-c', 'demo-a', 'like')
  assert.deepEqual(demoLists(matched, 'demo-a').matches.map(item => item.id), ['demo-c'])
  assert.deepEqual(demoLists(matched, 'demo-c').matches.map(item => item.id), ['demo-a'])
})

function mockCandidateStream(t) {
  const doc = Object.assign(new EventTarget(), { hidden: false })
  const timers = new Set()
  const streams = []

  class MockEventSource extends EventTarget {
    static CLOSED = 2
    readyState = 0

    constructor(url) {
      super()
      this.url = url
      streams.push(this)
    }

    close() { this.readyState = MockEventSource.CLOSED }
  }

  let stop
  const globals = { document: doc, EventSource: MockEventSource, window: {
    setTimeout(fn, delay) {
      assert.equal(delay, 10_000)
      timers.add(fn)
      return fn
    },
    clearTimeout(fn) { timers.delete(fn) },
  } }
  const descriptors = new Map()
  for (const [key, value] of Object.entries(globals)) {
    const descriptor = Object.getOwnPropertyDescriptor(globalThis, key)
    Object.defineProperty(globalThis, key, { configurable: true, value })
    descriptors.set(key, descriptor)
  }

  t.after(() => {
    stop?.()
    for (const [key, descriptor] of descriptors) {
      if (descriptor) Object.defineProperty(globalThis, key, descriptor)
      else delete globalThis[key]
    }
  })

  return {
    start(refresh) {
      const watcher = watchVisible(streamUrl, refresh)
      stop = watcher.stop
      return watcher
    },
    timers,
    streams,
    visibility(hidden) {
      doc.hidden = hidden
      doc.dispatchEvent(new Event('visibilitychange'))
    },
    async tick() {
      const [timer] = timers
      assert.ok(timers.delete(timer))
      timer()
      await Promise.resolve()
    },
  }
}

const streamUrl = 'http://127.0.0.1:8000/candidates/stream?user_id=A%2BB'

test('通知で候補を更新し、取得中に届いた変更はまとめて再取得する', async t => {
  const { start, timers, streams } = mockCandidateStream(t)
  const requests = []
  start(signal =>
    new Promise(resolve => { requests.push({ signal, resolve }) }))
  const [stream] = streams
  assert.equal(stream.url, streamUrl)
  assert.equal(requests.length, 0)
  stream.onmessage({ data: 'ping' })
  assert.equal(requests.length, 0)
  stream.dispatchEvent(new Event('changed'))
  stream.onmessage({ data: 'changed' })
  stream.dispatchEvent(new Event('changed'))
  assert.equal(requests.length, 1)
  requests[0].resolve()
  await Promise.resolve()
  assert.equal(requests.length, 2)
  requests[1].resolve()
  await Promise.resolve()
  assert.equal(timers.size, 0)
})

test('切断中や取得失敗後は10秒間隔で再取得し、通知が復旧したら定期取得をやめる', async t => {
  const { start, timers, streams, tick } = mockCandidateStream(t)
  let calls = 0
  start(async () => {
    calls += 1
    if (calls === 1) throw new Error('temporary failure')
  })
  const [stream] = streams
  stream.dispatchEvent(new Event('changed'))
  await Promise.resolve()
  assert.equal(timers.size, 1)
  await tick()
  assert.equal(calls, 2)
  assert.equal(timers.size, 0)

  stream.onerror()
  const [scheduled] = timers
  stream.onerror()
  assert.deepEqual([...timers], [scheduled])
  await tick()
  assert.equal(calls, 3)
  assert.equal(timers.size, 1)

  stream.close()
  stream.onerror()
  await tick()
  assert.equal(streams.length, 2)
  assert.equal(calls, 4)
  streams[1].dispatchEvent(new Event('changed'))
  await Promise.resolve()
  assert.equal(calls, 5)
  assert.equal(timers.size, 0)
})

test('タブ非表示と画面終了で接続・取得を中止し、復帰時に接続し直す', async t => {
  const { start, streams, timers, visibility } = mockCandidateStream(t)
  const signals = []
  const watcher = start(async signal => { signals.push(signal) })
  const [first] = streams
  first.dispatchEvent(new Event('changed'))
  visibility(true)
  assert.equal(first.readyState, 2)
  assert.equal(signals[0].aborted, true)
  assert.equal(timers.size, 0)
  first.dispatchEvent(new Event('changed'))
  assert.equal(signals.length, 1)

  visibility(false)
  const second = streams[1]
  second.dispatchEvent(new Event('changed'))
  assert.equal(signals.length, 2)
  watcher.stop()
  await Promise.resolve()
  assert.equal(second.readyState, 2)
  assert.equal(signals[1].aborted, true)
  assert.equal(timers.size, 0)
  visibility(false)
  assert.equal(streams.length, 2)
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

test('マッチの is_new は true のときだけ返す', async t => {
  const member = { name: 'ソラ', contact: 'demo' }
  t.mock.method(globalThis, 'fetch', async () => Response.json([
    { ...member, user_id: 'a', is_new: false },
    { ...member, user_id: 'b', is_new: true },
  ]))
  assert.deepEqual(await fetchMatches('c', signal), [
    { ...member, id: 'a' },
    { ...member, id: 'b', is_new: true },
  ])
})

test('表示した相手だけ既読にし、追加のマッチも同じユーザーで送れる', async t => {
  const calls = []
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(new URL(url).pathname, '/matches/seen')
    assert.equal(options.method, 'POST')
    calls.push(JSON.parse(options.body))
    return new Response(null, { status: 204 })
  })
  await markMatchesSeen('a', [], signal)
  await markMatchesSeen('a', ['b'], signal)
  await markMatchesSeen('a', ['c'], signal)
  assert.deepEqual(calls, [
    { user_id: 'a', match_user_ids: ['b'] },
    { user_id: 'a', match_user_ids: ['c'] },
  ])
})

test('送信一覧は返事待ちの人をAPI順に保持し、送信日時を日本時間で表示する', async t => {
  const row = { user_id: 'u06', name: 'イオ', liked_at: '2026-12-19T06:24:00Z' }
  t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(new URL(url).pathname, '/likes/sent')
    assert.equal(new URL(url).searchParams.get('user_id'), '部員 & 1')
    return Response.json([row, { ...row, user_id: 'u01', name: 'リク', contact: 'private' }])
  })
  const items = await fetchSentLikes('部員 & 1', signal)
  assert.deepEqual(items, [
    { id: 'u06', name: 'イオ', likedAt: row.liked_at },
    { id: 'u01', name: 'リク', likedAt: row.liked_at },
  ])
  assert.equal(sentDateFormat.format(new Date(items[0].likedAt)), '2026/12/19 15:24')
  assert.equal(sentDateFormat.format(new Date('2026-12-19T15:01:00Z')), '2026/12/20 00:01')
})

test('返事待ち0件と取得エラーを区別する', async t => {
  const responses = [Response.json([]), new Response(null, { status: 404 }),
    Response.json([{ user_id: 'u06', name: 'イオ', liked_at: 'invalid' }])]
  t.mock.method(globalThis, 'fetch', async () => responses.shift())
  assert.deepEqual(await fetchSentLikes('u01', signal), [])
  await assert.rejects(fetchSentLikes('u01', signal), e => e instanceof ApiError && e.status === 404)
  await assert.rejects(fetchSentLikes('u01', signal), /Invalid sent like/)
})

test('送った本人だけに表示し、マッチ・パスのどちらでも返事待ちから消える', () => {
  const sent = replyInDemo(initialDemo, 'demo-a', 'demo-c', 'like')
  const pending = demoLists(sent, 'demo-a').sent
  assert.deepEqual(pending.map(person => person.id), ['demo-c'])
  assert.ok(Number.isFinite(Date.parse(pending[0].likedAt)))
  assert.deepEqual(demoLists(sent, 'demo-c').sent, [])
  for (const reply of ['like', 'pass']) {
    const after = replyInDemo(sent, 'demo-c', 'demo-a', reply)
    assert.deepEqual(demoLists(after, 'demo-a').sent, [])
    assert.deepEqual(demoLists(after, 'demo-c').sent, [])
    assert.equal(demoLists(after, 'demo-a').matches.length, reply === 'like' ? 1 : 0)
  }
})
