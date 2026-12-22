import React, { useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../api/client'

export default function NewAssessmentModal({ open, onClose, targets, onCreated, onNotify, onGoTargets }) {
  const [targetId, setTargetId] = useState('')
  const [title, setTitle] = useState('')
  const [assessorName, setAssessorName] = useState('Student Researcher')
  const [overallNote, setOverallNote] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!open) return null

  const effectiveTargetId = targetId || (targets[0]?.id ? String(targets[0].id) : '')

  async function handleSubmit(e) {
    e.preventDefault()
    if (!effectiveTargetId) {
      onNotify('error', 'Please add an approved local target first.')
      return
    }
    setSubmitting(true)
    try {
      const created = await api.createAssessment({
        target_id: Number(effectiveTargetId),
        title: title.trim() || 'Local Web Security Assessment',
        assessor_name: assessorName.trim() || 'Student Researcher',
        overall_note: overallNote.trim(),
      })
      onNotify('success', `Assessment #${created.id} created for ${created.target?.url}.`)
      setTitle('')
      setOverallNote('')
      onCreated(created)
      onClose()
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={onClose} />
      <div className="wg-card relative z-10 w-full max-w-lg p-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-base font-bold text-white">Start New Local Assessment</h2>
            <p className="text-xs text-slate-400">Stored in SQLite for evidence collection and PDF reporting.</p>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>

        {targets.length === 0 ? (
          <div className="py-6 text-center">
            <p className="text-sm text-slate-300">No approved local targets exist yet.</p>
            <p className="mt-1 text-xs text-slate-400">
              Add a loopback target like <code className="text-sky-300">http://127.0.0.1:8000/</code> first.
            </p>
            <div className="mt-5 flex justify-center gap-2">
              <button
                type="button"
                onClick={() => {
                  onClose()
                  onGoTargets()
                }}
                className="wg-btn-primary"
              >
                Go to Target Management
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Approved Local Target</label>
              <select
                value={effectiveTargetId}
                onChange={(e) => setTargetId(e.target.value)}
                className="wg-input"
                required
              >
                {targets.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name} ({t.url})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Assessment Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Week 2 Lab Baseline Scan"
                className="wg-input"
                required
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Assessor Name</label>
              <input
                type="text"
                value={assessorName}
                onChange={(e) => setAssessorName(e.target.value)}
                className="wg-input"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Notes (optional)</label>
              <textarea
                rows={3}
                value={overallNote}
                onChange={(e) => setOverallNote(e.target.value)}
                placeholder="Context about your local Ubuntu WSL web server setup..."
                className="wg-input resize-none"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={onClose} className="wg-btn-secondary">
                Cancel
              </button>
              <button type="submit" disabled={submitting} className="wg-btn-primary">
                {submitting ? 'Creating...' : 'Create Assessment'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
