import React, { createContext, useContext, useState, useCallback } from 'react'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react'

type ToastType = 'success' | 'error' | 'info'

interface ToastItem {
  id: number
  type: ToastType
  message: string
}

interface ToastCtx {
  showToast: (message: string, type?: ToastType) => void
  success: (message: string) => void
  error: (message: string) => void
  info: (message: string) => void
}

const ToastContext = createContext<ToastCtx>({
  showToast: () => {},
  success: () => {},
  error: () => {},
  info: () => {},
})

let nextId = 1

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([])

  const remove = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const showToast = useCallback(
    (message: string, type: ToastType = 'info') => {
      const id = nextId++
      setToasts((prev) => [...prev.slice(-4), { id, type, message }])
      setTimeout(() => remove(id), 4500)
    },
    [remove]
  )

  const success = useCallback((m: string) => showToast(m, 'success'), [showToast])
  const error = useCallback((m: string) => showToast(m, 'error'), [showToast])
  const info = useCallback((m: string) => showToast(m, 'info'), [showToast])

  return (
    <ToastContext.Provider value={{ showToast, success, error, info }}>
      {children}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="fixed bottom-4 right-4 z-[100] flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role="status"
            className={`pointer-events-auto flex items-start gap-3 rounded-xl px-4 py-3 text-sm font-medium shadow-soft border transition ${
              toast.type === 'success'
                ? 'bg-forest text-white border-forest-dark'
                : toast.type === 'error'
                ? 'bg-red-700 text-white border-red-800'
                : 'bg-white text-ink border-gray-200'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5 text-agri-soft" />
            ) : toast.type === 'error' ? (
              <AlertCircle className="h-5 w-5 shrink-0 mt-0.5 text-red-200" />
            ) : (
              <Info className="h-5 w-5 shrink-0 mt-0.5 text-agri-medium" />
            )}
            <span className="flex-1">{toast.message}</span>
            <button
              type="button"
              onClick={() => remove(toast.id)}
              aria-label="Dismiss notification"
              className="opacity-80 hover:opacity-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export const useToast = () => useContext(ToastContext)
