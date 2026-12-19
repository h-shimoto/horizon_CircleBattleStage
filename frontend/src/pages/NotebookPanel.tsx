import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { Icon } from '../Icon'

export function NotebookPanel({ title, onClose, locked = false, children }: {
  title: string
  onClose: () => void
  locked?: boolean
  children: ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return (
    <dialog ref={dialog} className="notebook-panel" aria-labelledby="panel-title"
      onCancel={event => {
        if (event.target !== event.currentTarget) return
        event.preventDefault()
        if (!locked) onClose()
      }}>
      <header className="panel-heading">
        <h2 id="panel-title">{title}</h2>
        <button type="button" className="panel-close" aria-label="閉じる" disabled={locked} onClick={onClose}>
          <Icon name="close" />
        </button>
      </header>
      {children}
    </dialog>
  )
}
