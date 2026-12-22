import React, { useRef, useState } from 'react'
import { Globe, Play, Terminal, Upload } from 'lucide-react'
import { api } from '../api/client'
import AssessmentSelector from '../components/AssessmentSelector'
import EmptyState from '../components/EmptyState'
import StatusBadge from '../components/StatusBadge'

export default function WebsiteAnalysis({
  assessments,
  selectedId,
  onSelectAssessment,
  activeDetail,
  onDetailUpdated,
  env,
  onNotify,
}) {
  const fileRef = useRef(null)
  const [running, setRunning] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [showRaw, setShowRaw] = useState(false)

  const whatwebAvailable = Boolean(env?.tools?.whatweb?.available)
  const whatwebResult = activeDetail?.whatweb_result

  async function handleRunLive() {
    if (!selectedId) return
    setRunning(true)
    try {
      const updated = await api.runWhatWeb(selectedId)
      onDetailUpdated(updated)
      onNotify('success', 'Live WhatWeb analysis completed and saved to SQLite.')
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setRunning(false)
    }
  }

  async function handleFileUpload(e) {
    const file = e.target.files?.[0]
    if (!file || !selectedId) return
    setUploading(true)
    try {
      const updated = await api.uploadWhatWebJson(selectedId, file)
      onDetailUpdated(updated)
      onNotify('success', `Imported WhatWeb JSON evidence from "${file.name}".`)
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  return (
    <div className="space-y-6">
      <AssessmentSelector
        assessments={assessments}
        selectedId={selectedId}
        onChange={onSelectAssessment}
        moduleField="whatweb_status"
      />

      {!selectedId ? (
        <EmptyState
          icon={Globe}
          title="Select or create an assessment first"
          description="Choose an assessment to store WhatWeb technology clues for your local website."
        />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="wg-card p-5">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-bold text-white">Live Local WhatWeb Scan</h3>
                <StatusBadge
                  value={whatwebAvailable ? 'open' : 'medium'}
                  label={whatwebAvailable ? 'CLI Ready' : 'Not Detected'}
                />
              </div>
              <p className="text-xs text-slate-400 mb-4">
                Identifies web server, runtime, HTML markup, and response clues strictly for your approved local target.
              </p>
              <button onClick={handleRunLive} disabled={running} className="wg-btn-primary">
                <Play className="h-4 w-4" />
                {running ? 'Running WhatWeb...' : 'Run Live WhatWeb Scan'}
              </button>
              {!whatwebAvailable && (
                <p className="mt-3 text-[11px] text-amber-300/90">
                  WhatWeb is not detected in this environment. Generate <code className="text-amber-200">whatweb.json</code> in WSL/Linux and upload it on the right.
                </p>
              )}
            </div>

            <div className="wg-card p-5">
              <h3 className="text-sm font-bold text-white mb-2">Import WhatWeb JSON Evidence</h3>
              <p className="text-xs text-slate-400 mb-3">
                Supports both JSON array and line-delimited JSON output from <code className="text-slate-200">--log-json</code>.
              </p>
              <div className="mb-4 rounded-lg border border-slate-800 bg-slate-950 p-2.5 font-mono text-[11px] text-sky-300 flex items-center gap-2 overflow-x-auto">
                <Terminal className="h-3.5 w-3.5 text-slate-500 shrink-0" />
                <code>whatweb --log-json=whatweb.json {activeDetail?.target?.url || 'http://127.0.0.1:8000/'}</code>
              </div>
              <input ref={fileRef} type="file" accept=".json,application/json" onChange={handleFileUpload} className="hidden" />
              <button
                type="button"
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
                className="wg-btn-secondary"
              >
                <Upload className="h-4 w-4" />
                {uploading ? 'Validating JSON...' : 'Upload whatweb.json'}
              </button>
            </div>
          </div>

          <div className="wg-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="text-sm font-bold text-white">Detected Technology Clues</h3>
                {whatwebResult && (
                  <p className="text-xs text-slate-400 mt-0.5">
                    Source: {whatwebResult.source} • HTTP Status: {whatwebResult.http_status ?? 'N/A'}
                  </p>
                )}
              </div>
              {whatwebResult && (
                <button onClick={() => setShowRaw((s) => !s)} className="wg-btn-secondary !py-1.5 !text-xs">
                  {showRaw ? 'Hide Raw JSON' : 'View Raw JSON'}
                </button>
              )}
            </div>

            {!whatwebResult ? (
              <EmptyState
                icon={Globe}
                title="No WhatWeb results recorded yet"
                description="Run a live scan or upload sample_evidence/whatweb.json to inspect detected technology clues."
              />
            ) : (
              <div className="space-y-4">
                <div className="rounded-lg border border-sky-500/20 bg-sky-500/5 px-4 py-3 text-xs text-sky-200">
                  {whatwebResult.summary}
                </div>

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {(whatwebResult.technologies || []).map((tech, idx) => (
                    <div
                      key={`${tech.name}-${idx}`}
                      className="rounded-xl border border-slate-800 bg-slate-950/70 p-4"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-white">{tech.name}</span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-sky-300">
                          {tech.category}
                        </span>
                      </div>
                      <p className="mt-2 font-mono text-xs text-slate-300 break-words">{tech.details}</p>
                    </div>
                  ))}
                </div>

                {showRaw && (
                  <pre className="max-h-72 overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-4 font-mono text-[11px] text-slate-300">
                    {whatwebResult.raw_json}
                  </pre>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
