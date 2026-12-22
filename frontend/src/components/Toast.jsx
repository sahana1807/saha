import React from 'react'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

export default function Toast({ toast, onDismiss }) {
  if (!toast) return null

  const variants = {
    success: {
      border: 'border-emerald-500/40 bg-slate-900',
      icon: <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0" />,
      text: 'text-emerald-200',
    },
    error: {
      border: 'border-rose-500/40 bg-slate-900',
      icon: <AlertCircle className="h-5 w-5 text-rose-400 shrink-0" />,
      text: 'text-rose-200',
    },
    info: {
      border: 'border-sky-500/40 bg-slate-900',
      icon: <Info className="h-5 w-5 text-sky-400 shrink-0" />,
      text: 'text-sky-200',
    },
  }
  const style = variants[toast.type] || variants.info

  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-md animate-fade-in">
      <div className={`flex items-start gap-3 rounded-xl border p-3.5 shadow-2xl ${style.border}`}>
        {style.icon}
        <p className={`text-sm leading-snug ${style.text}`}>{toast.message}</p>
        <button
          onClick={onDismiss}
          className="ml-2 rounded p-0.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          aria-label="Dismiss notification"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}
