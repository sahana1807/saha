import React from 'react'

const STYLES = {
  completed: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  pass: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  open: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  partial: 'border-sky-500/30 bg-sky-500/10 text-sky-300',
  info: 'border-sky-500/30 bg-sky-500/10 text-sky-300',
  low: 'border-indigo-500/30 bg-indigo-500/10 text-indigo-300',
  medium: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  attention: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  in_progress: 'border-slate-600/50 bg-slate-700/30 text-slate-300',
  pending: 'border-slate-700 bg-slate-800/60 text-slate-400',
  error: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
  closed: 'border-slate-700 bg-slate-800/60 text-slate-400',
  filtered: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
}

export default function StatusBadge({ value, label }) {
  const key = String(value || 'pending').toLowerCase()
  const cls = STYLES[key] || STYLES.pending
  const text = label || String(value || 'Pending').replace(/_/g, ' ')
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${cls}`}>
      {text}
    </span>
  )
}
