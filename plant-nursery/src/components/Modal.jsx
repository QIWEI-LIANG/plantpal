import { useEffect, useRef } from 'react'

let openDialogs = 0
let previousOverflow = ''

export default function Modal({ title, children, onClose, t, className = '' }) {
  const dialogRef = useRef(null)
  const closeRef = useRef(onClose)
  useEffect(() => {
    closeRef.current = onClose
  }, [onClose])
  useEffect(() => {
    const dialog = dialogRef.current
    const previousFocus = document.activeElement
    dialog.showModal()
    if (openDialogs === 0) {
      previousOverflow = document.documentElement.style.overflow
      document.documentElement.style.overflow = 'hidden'
    }
    openDialogs += 1
    const trapTab = event => {
      if (event.key !== 'Tab' || event.target.closest('dialog') !== dialog) return
      const controls = [...dialog.querySelectorAll('button, a[href], input, select, textarea, summary, [tabindex]:not([tabindex="-1"])')]
        .filter(element => !element.disabled && element.getClientRects().length)
      const first = controls[0]
      const last = controls[controls.length - 1]
      if (!first) { event.preventDefault(); dialog.focus(); return }
      if ((event.shiftKey && document.activeElement === first) || (!event.shiftKey && document.activeElement === last)) {
        event.preventDefault()
        ;(event.shiftKey ? last : first).focus()
      }
    }
    dialog.addEventListener('keydown', trapTab)
    const close = () => closeRef.current()
    dialog.addEventListener('cancel', close)
    return () => {
      dialog.removeEventListener('cancel', close)
      dialog.removeEventListener('keydown', trapTab)
      dialog.close()
      openDialogs -= 1
      if (openDialogs === 0) document.documentElement.style.overflow = previousOverflow
      if (previousFocus?.isConnected) previousFocus.focus()
    }
  }, [])
  return (
    <dialog
      ref={dialogRef}
      className={`modal ${className}`}
      aria-label={title}
      onClick={(event) => {
        if (event.target === event.currentTarget && /compact-dialog|confirm-dialog/.test(className)) onClose()
      }}
    >
      <div className="modal-header">
        <h2>{title}</h2>
        <button
          autoFocus
          className="icon-button close-button"
          onClick={onClose}
          aria-label={t('关闭弹窗', 'Close dialog')}
        >
          ×
        </button>
      </div>
      <div className="modal-body">{children}</div>
    </dialog>
  )
}
