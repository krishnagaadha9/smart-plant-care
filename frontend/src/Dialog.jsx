import { useEffect, useRef } from 'react'

export default function Dialog({ title, onClose, children }) {
  const dialog = useRef(null)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])

  return (
    <dialog
      ref={dialog}
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      className="m-auto max-h-[92dvh] w-[min(36rem,calc(100vw-1.5rem))] rounded-2xl bg-paper p-5 text-ink backdrop:bg-ink/60 sm:p-7"
    >
      <h2 id="dialog-title" className="font-display text-2xl font-semibold text-forest">
        {title}
      </h2>
      {children}
    </dialog>
  )
}
