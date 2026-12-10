import { useEffect, useState } from 'react'
import type { DemoUser } from '../demoUsers'

interface CandidatesPageProps {
  candidates: DemoUser[]
  currentPost: string
  onReply: (id: string, reply: 'like' | 'pass') => void
}

interface CandidateTagsResult {
  requestBody: string
  commonTags: Record<string, string[]> | null
}

export function CandidatesPage({ candidates, currentPost, onReply }: CandidatesPageProps) {
  const [result, setResult] = useState<CandidateTagsResult>()
  const requestBody = candidates.length > 0 ? JSON.stringify({
    post: currentPost,
    candidates: Object.fromEntries(candidates.map((member) => [member.id, member.post])),
  }) : ''
  const currentResult = result?.requestBody === requestBody ? result : undefined

  useEffect(() => {
    if (!requestBody) return

    const controller = new AbortController()

    async function fetchCommonTags() {
      try {
        const response = await fetch('/api/candidate-tags', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: requestBody,
          signal: controller.signal,
        })
        if (!response.ok) throw new Error('Could not load common tags')

        const { common_tags } = await response.json() as { common_tags: Record<string, string[]> }
        if (!controller.signal.aborted) {
          setResult({ requestBody, commonTags: common_tags })
        }
      } catch {
        if (!controller.signal.aborted) {
          setResult({ requestBody, commonTags: null })
        }
      }
    }

    void fetchCommonTags()
    return () => controller.abort()
  }, [requestBody])

  if (candidates.length === 0) {
    return <p className="members-empty" role="status">今は候補の部員がいません。</p>
  }

  return (
    <>
      {currentResult?.commonTags === null && (
        <p role="status">共通タグを取得できませんでした。</p>
      )}
      <ul className="candidate-list" aria-label="候補の部員">
        {candidates.map((member) => {
          const commonTags = currentResult?.commonTags?.[member.id] ?? []

          return (
            <li key={member.id} className="candidate-card">
              <article aria-label={member.name + 'の詳細'}>
                <div className="member-heading">
                  <span className="member-avatar large" aria-hidden="true">{member.name.slice(0, 1)}</span>
                  <div className="member-info">
                    <h2>{member.name}</h2>
                    <span>{member.grade}・{member.postedAt}</span>
                  </div>
                </div>
                {commonTags.length > 0 && (
                  <ul className="candidate-tags" aria-label="共通タグ">
                    {commonTags.map((tag) => <li key={tag}>#{tag}</li>)}
                  </ul>
                )}
                <blockquote className="member-post">「{member.post}」</blockquote>
                <div className="candidate-actions">
                  <button type="button" className="action-button primary-action"
                    onClick={() => onReply(member.id, 'like')}>
                    話してみたい
                  </button>
                  <button type="button" className="action-button secondary-action"
                    onClick={() => onReply(member.id, 'pass')}>
                    今回はパス
                  </button>
                </div>
              </article>
            </li>
          )
        })}
      </ul>
    </>
  )
}
