import assert from 'node:assert/strict'
import test from 'node:test'
import { fetchCandidates, fetchMatches, saveReply } from '../src/matchingApi.ts'

const signal = new AbortController().signal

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

test('マッチ一覧は名前とcontactだけを取り込み、空配列とエラーを区別する', async t => {
  const get = t.mock.method(globalThis, 'fetch', async () =>
    Response.json([{ name: 'ソラ', contact: 'demo', answer: 'like' }]))
  assert.deepEqual(await fetchMatches('b', signal), [{ name: 'ソラ', contact: 'demo' }])
  get.mock.mockImplementation(async () => Response.json([]))
  assert.deepEqual(await fetchMatches('b', signal), [])
  get.mock.mockImplementation(async () => new Response(null, { status: 404 }))
  await assert.rejects(fetchMatches('b', signal))
  get.mock.mockImplementation(async () => Response.json([{ name: 'ソラ', discord: 'old' }]))
  await assert.rejects(fetchMatches('b', signal))
})
