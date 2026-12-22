import React, { useState } from 'react'
import { FileText, Play, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import AssessmentSelector from '../components/AssessmentSelector'
import EmptyState from '../components/EmptyState'
import StatusBadge from '../components/StatusBadge'

const SAMPLE_CURL = `HTTP/1.0 200 OK
Server: SimpleHTTP/0.6 Python/3.12.3
Date: Tue, 22 Dec 2026 06:01:15 GMT
Content-type: text/html
Content-Length: 1094`

export default function SecurityAssessment({
  assessments,
  selectedId,
  onSelectAssessment,
  activeDetail,
  onDetailUpdated,
  onNotify,
}) {
  const [rawHeaders, setRawHeaders] = useState('')
  const [checking, setChecking] = useState(false)
  const [parsing, setParsing] = useState(false)

  const httpResult = activeDetail?.http_result

  async function handleLiveCheck() {
    if (!selectedId) return
    setChecking(true)
    try {
      const updated = await api.runHttpCheck(selectedId)
      onDetailUpdated(updated)
      onNotify('success', `Live HTTP header check completed (Score: ${updated.http_result?.score}/100).`)
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setChecking(false)
    }
  }

  async function handleImportRaw(e) {
    e.preventDefault()
    if (!selectedId || !rawHeaders.trim()) return
    setParsing(true)
    try {
      const updated = await api.importRawHeaders(selectedId, rawHeaders)
      onDetailUpdated(updated)
      onNotify('success', `Parsed HTTP headers (Score: ${updated.http_result?.score}/100).`)
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setParsing(false)
    }
  }

  const scoreColor =
    !httpResult
      ? 'text-slate-400'
      : httpResult.score >= 80
        ? 'text-emerald-400'
        : httpResult.score >= 50
          ? 'text-amber-400'
          : 'text-rose-400'

  return (
    <div className="space-y-6">
      <AssessmentSelector
        assessments={assessments}
        selectedId={selectedId}
        onChange={onSelectAssessment}
        moduleField="http_status"
      />

      {!selectedId ? (
        <EmptyState
          icon={ShieldCheck}
          title="Select or create an assessment first"
          description="Choose an assessment to inspect HTTP response headers and review security recommendations."
        />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Live Fetch */}
            <div className="wg-card p-5">
              <h3 className="text-sm font-bold text-white mb-2">Live Local HTTP Inspection</h3>
              <p className="text-xs text-slate-400 mb-4">
                Sends a safe local <code className="text-slate-200">HEAD</code>/<code className="text-slate-200">GET</code> request to{' '}
                <code className="text-sky-300">{activeDetail?.target?.url}</code> (external redirects blocked).
                Gracefully reports if the local server is stopped.
              </p>
              <button onClick={handleLiveCheck} disabled={checking} className="wg-btn-primary">
                <Play className="h-4 w-4" />
                {checking ? 'Inspecting Headers...' : 'Run Live HTTP Header Check'}
              </button>

              {httpResult && (
                <div className="mt-5 flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Header Hygiene Score
                    </div>
                    <p className="mt-1 text-xs text-slate-300">{httpResult.summary}</p>
                    <p className="mt-1 font-mono text-[11px] text-slate-500">
                      {httpResult.status_line} • {httpResult.source}
                    </p>
                  </div>
                  <div className={`text-3xl font-extrabold tabular-nums ${scoreColor}`}>
                    {httpResult.score}
                    <span className="text-sm font-normal text-slate-500">/100</span>
                  </div>
                </div>
              )}
            </div>

            {/* Manual curl -I Input */}
            <div className="wg-card p-5">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-bold text-white">Paste <code className="text-sky-300">curl -I</code> Output</h3>
                <button
                  type="button"
                  onClick={() => setRawHeaders(SAMPLE_CURL)}
                  className="text-[11px] font-medium text-sky-400 hover:text-sky-300"
                >
                  Load Example
                </button>
              </div>
              <form onSubmit={handleImportRaw} className="space-y-3">
                <textarea
                  rows={5}
                  className="wg-input font-mono text-xs resize-none"
                  value={rawHeaders}
                  onChange={(e) => setRawHeaders(e.target.value)}
                  placeholder={`HTTP/1.0 200 OK\nServer: SimpleHTTP/0.6 Python/3.12.3\nContent-type: text/html`}
                  required
                />
                <button type="submit" disabled={parsing} className="wg-btn-secondary">
                  <FileText className="h-4 w-4" />
                  {parsing ? 'Analyzing...' : 'Analyze Pasted Headers'}
                </button>
              </form>
            </div>
          </div>

          {/* Findings Table */}
          <div className="wg-card p-5">
            <h3 className="text-sm font-bold text-white mb-4">Security Header Review &amp; Recommendations</h3>
            {!httpResult ? (
              <EmptyState
                icon={ShieldCheck}
                title="No HTTP header analysis recorded yet"
                description="Run a live check against your local server or paste `curl -I http://127.0.0.1:8000/` output above."
              />
            ) : (
              <div className="space-y-6">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                        <th className="pb-2.5 pr-4">Header</th>
                        <th className="pb-2.5 pr-4">Severity</th>
                        <th className="pb-2.5 pr-4">Actual Value</th>
                        <th className="pb-2.5 pr-4">Observation</th>
                        <th className="pb-2.5">Suggested Improvement</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {(httpResult.findings || []).map((f, idx) => (
                        <tr key={`${f.header}-${idx}`} className="hover:bg-slate-800/40">
                          <td className="py-3 pr-4 font-mono text-xs font-semibold text-white whitespace-nowrap">
                            {f.header}
                          </td>
                          <td className="py-3 pr-4">
                            <StatusBadge value={f.severity} label={f.severity === 'pass' ? 'Pass' : f.severity} />
                          </td>
                          <td className="py-3 pr-4 font-mono text-xs text-slate-300 max-w-[200px] break-words">
                            {f.actual_value}
                          </td>
                          <td className="py-3 pr-4 text-xs text-slate-300">{f.observation}</td>
                          <td className="py-3 text-xs text-sky-200/90">{f.recommendation}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Actual Raw Headers */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">
                    Actual Observed HTTP Response Headers
                  </h4>
                  <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-950/70">
                    <table className="w-full text-left text-xs">
                      <tbody className="divide-y divide-slate-800/70">
                        {Object.entries(httpResult.headers || {}).map(([k, v]) => (
                          <tr key={k}>
                            <td className="px-3 py-2 font-mono font-semibold text-sky-300 w-56">{k}</td>
                            <td className="px-3 py-2 font-mono text-slate-200 break-all">{v}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
