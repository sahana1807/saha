import React, { useState } from 'react'
import { CheckCircle2, Plus, ShieldAlert, ShieldCheck, Trash2, XCircle } from 'lucide-react'
import { api } from '../api/client'
import EmptyState from '../components/EmptyState'

export default function Targets({ targets, onRefresh, onNotify }) {
  const [name, setName] = useState('')
  const [url, setUrl] = useState('http://127.0.0.1:8000/')
  const [description, setDescription] = useState('')
  const [envNote, setEnvNote] = useState('Ubuntu WSL / Local Python HTTP Server')
  const [submitting, setSubmitting] = useState(false)

  const [testUrl, setTestUrl] = useState('https://example.com')
  const [testResult, setTestResult] = useState(null)
  const [testing, setTesting] = useState(false)

  async function handleAddTarget(e) {
    e.preventDefault()
    setSubmitting(true)
    try {
      const created = await api.createTarget({
        name: name.trim(),
        url: url.trim(),
        description: description.trim(),
        environment_note: envNote.trim(),
      })
      onNotify('success', `Approved local target "${created.name}" (${created.url}) added.`)
      setName('')
      setDescription('')
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete(target) {
    if (!window.confirm(`Delete "${target.name}" and all its associated assessments?`)) return
    try {
      await api.deleteTarget(target.id)
      onNotify('info', `Deleted target "${target.name}".`)
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message)
    }
  }

  async function handleTestScope(value) {
    const candidate = value ?? testUrl
    setTestUrl(candidate)
    setTesting(true)
    try {
      const res = await api.validateTarget(candidate)
      setTestResult(res)
    } catch (err) {
      setTestResult({ allowed: false, message: err.message })
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-5">
        {/* Add Target Form */}
        <div className="wg-card p-5 lg:col-span-3">
          <div className="flex items-center gap-2 mb-1">
            <ShieldCheck className="h-5 w-5 text-emerald-400" />
            <h2 className="text-base font-bold text-white">Add Approved Local Target</h2>
          </div>
          <p className="text-xs text-slate-400 mb-5">
            WebGuard accepts only loopback addresses (<code className="text-slate-200">127.0.0.1</code>,{' '}
            <code className="text-slate-200">localhost</code>, <code className="text-slate-200">::1</code>).
            External domains and LAN IPs are blocked automatically.
          </p>

          <form onSubmit={handleAddTarget} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Target Name</label>
                <input
                  type="text"
                  className="wg-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., WebGuard Lab Site"
                  required
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Local URL</label>
                <input
                  type="text"
                  className="wg-input font-mono"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="http://127.0.0.1:8000/"
                  required
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Environment Note</label>
              <input
                type="text"
                className="wg-input"
                value={envNote}
                onChange={(e) => setEnvNote(e.target.value)}
                placeholder="Ubuntu WSL / Local Python HTTP Server"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Description (optional)</label>
              <textarea
                rows={2}
                className="wg-input resize-none"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Served via: python3 -m http.server 8000 --bind 127.0.0.1"
              />
            </div>

            <button type="submit" disabled={submitting} className="wg-btn-primary">
              <Plus className="h-4 w-4" />
              {submitting ? 'Validating & Saving...' : 'Add Approved Local Target'}
            </button>
          </form>
        </div>

        {/* Scope Guard Verification Card (Section 9) */}
        <div className="wg-card p-5 lg:col-span-2 border-amber-500/20">
          <div className="flex items-center gap-2 mb-1">
            <ShieldAlert className="h-5 w-5 text-amber-400" />
            <h2 className="text-base font-bold text-white">Scope Guard Tester</h2>
          </div>
          <p className="text-xs text-slate-400 mb-4">
            Verify that WebGuard refuses outside/external targets while approving local loopback URLs.
          </p>

          <div className="flex gap-2">
            <input
              type="text"
              className="wg-input font-mono text-xs"
              value={testUrl}
              onChange={(e) => setTestUrl(e.target.value)}
              placeholder="Enter URL to test..."
            />
            <button
              type="button"
              onClick={() => handleTestScope(testUrl)}
              disabled={testing}
              className="wg-btn-secondary shrink-0"
            >
              Test
            </button>
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {['https://example.com', 'http://8.8.8.8/', 'http://192.168.1.10/', 'http://127.0.0.1:8000/'].map(
              (sample) => (
                <button
                  key={sample}
                  type="button"
                  onClick={() => handleTestScope(sample)}
                  className="rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono text-[10px] text-slate-300 hover:border-sky-500/50 hover:text-sky-300"
                >
                  {sample}
                </button>
              ),
            )}
          </div>

          {testResult && (
            <div
              className={`mt-4 rounded-lg border p-3 text-xs ${
                testResult.allowed
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                  : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
              }`}
            >
              <div className="flex items-center gap-2 font-semibold">
                {testResult.allowed ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-rose-400" />
                )}
                {testResult.allowed ? 'ALLOWED — Local Loopback Scope' : 'REFUSED — Outside Approved Scope'}
              </div>
              <p className="mt-1 leading-relaxed opacity-90">{testResult.message}</p>
            </div>
          )}
        </div>
      </div>

      {/* Saved Targets Table */}
      <div className="wg-card p-5">
        <h3 className="text-sm font-bold text-white mb-4">Registered Local Targets ({targets.length})</h3>
        {targets.length === 0 ? (
          <EmptyState
            icon={ShieldCheck}
            title="No local targets registered"
            description="Start your practice server with `python3 -m http.server 8000 --bind 127.0.0.1` and add `http://127.0.0.1:8000/` above."
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {targets.map((t) => (
              <div key={t.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full bg-emerald-400 shrink-0" />
                      <h4 className="truncate font-semibold text-white">{t.name}</h4>
                    </div>
                    <p className="mt-1 font-mono text-xs text-sky-300 break-all">{t.url}</p>
                  </div>
                  <button
                    onClick={() => handleDelete(t)}
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-500/10 hover:text-rose-300"
                    title="Delete target"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                {t.description && <p className="mt-2 text-xs text-slate-400">{t.description}</p>}
                <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                  <span className="rounded bg-slate-900 px-2 py-0.5 font-mono">
                    {t.host}:{t.port}
                  </span>
                  <span className="rounded bg-slate-900 px-2 py-0.5">{t.environment_note}</span>
                  <span className="ml-auto text-slate-400">
                    {t.assessment_count || 0} assessment(s)
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
