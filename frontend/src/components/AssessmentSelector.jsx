import React from 'react'
import { ClipboardList } from 'lucide-react'
import StatusBadge from './StatusBadge'

export default function AssessmentSelector({ assessments, selectedId, onChange, moduleField }) {
  const active = assessments.find((a) => String(a.id) === String(selectedId))

  return (
    <div className="wg-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-3 min-w-0">
        <div className="rounded-lg border border-slate-700 bg-slate-800 p-2 text-sky-400 shrink-0">
          <ClipboardList className="h-4 w-4" />
        </div>
        <div className="min-w-0">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Active Assessment Context
          </label>
          {assessments.length === 0 ? (
            <p className="text-sm text-slate-300">No assessments created yet.</p>
          ) : (
            <select
              value={selectedId || ''}
              onChange={(e) => onChange(Number(e.target.value))}
              className="mt-1 max-w-md rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm font-medium text-white outline-none focus:border-sky-500"
            >
              {assessments.map((a) => (
                <option key={a.id} value={a.id}>
                  #{a.id} — {a.title} ({a.target_url})
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {active && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-md bg-slate-800 px-2.5 py-1 font-mono text-xs text-slate-300">
            {active.target_url}
          </span>
          {moduleField && <StatusBadge value={active[moduleField]} />}
        </div>
      )}
    </div>
  )
}
