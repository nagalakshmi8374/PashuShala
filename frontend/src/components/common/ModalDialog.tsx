import React, { useEffect, useId, useRef } from 'react'
import { X } from 'lucide-react'

interface ModalDialogProps {
  open: boolean
  onClose: () => void
  title: string
  children: React.ReactNode
  maxWidthClass?: string
}

/**
 * Accessible modal dialog built on the native HTML <dialog> element.
 * Inherits focus containment, Esc dismissal, inert background, and top-layer stacking natively.
 */
export const ModalDialog: React.FC<ModalDialogProps> = ({
  open,
  onClose,
  title,
  children,
  maxWidthClass = 'max-w-xl',
}) => {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) {
      dialog.showModal()
    } else if (!open && dialog.open) {
      dialog.close()
    }
  }, [open])

  // Fallback light dismiss when clicking outside the dialog panel
  const handlePointerDown = (e: React.PointerEvent<HTMLDialogElement>) => {
    const dialog = ref.current
    if (!dialog) return
    const r = dialog.getBoundingClientRect()
    const outside =
      e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom
    if (outside) {
      onClose()
    }
  }

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={() => onClose()}
      onPointerDown={handlePointerDown}
      className={`${maxWidthClass} rounded-2xl`}
    >
      <div className="bg-white rounded-2xl shadow-soft border border-gray-200 overflow-hidden max-h-[88vh] flex flex-col">
        <div className="flex items-center justify-between gap-4 px-5 py-4 border-b border-gray-100 bg-cream">
          <h1 id={titleId} className="text-lg font-bold text-ink">
            {title}
          </h1>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-lg p-1.5 text-muted hover:text-ink hover:bg-gray-100 transition"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </dialog>
  )
}
