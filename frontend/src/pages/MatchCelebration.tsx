import { useEffect, useRef, type CSSProperties } from 'react'
import { Icon } from '../Icon'

interface Props {
  name: string
  onClose: () => void
  onView: () => void
}

export function MatchCelebration({ name, onClose, onView }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current!
    element.showModal()
    return () => element.close()
  }, [])

  return (
    <dialog ref={dialog} className="celebration" aria-labelledby="match-title" onCancel={onClose}>
      <div className="confetti" aria-hidden="true">
        {Array.from({ length: 42 }, (_, i) => (
          <i key={i} style={{
            left: (i * 37 % 100) + '%',
            animationDelay: (i * 83 % 600) + 'ms',
            animationDuration: (1250 + i * 157 % 850) + 'ms',
            '--drift': (i * 47 % 96 - 48) + 'px',
          } as CSSProperties} />
        ))}
      </div>
      <div className="match-symbol"><Icon name="matches" /></div>
      <h2 id="match-title">{name}さんと<br />マッチしました！</h2>
      <p>マッチ一覧でDiscordの連絡先を確認できます。</p>
      <button type="button" className="action-button primary-action" onClick={onView}>マッチ一覧を見る</button>
      <button type="button" className="action-button" onClick={onClose}>候補に戻る</button>
    </dialog>
  )
}
