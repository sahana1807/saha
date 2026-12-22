import React, { useRef, useState } from 'react'
import { Network, Play, Terminal, Upload } from 'lucide-react'
import { api } from '../api/client'
import AssessmentSelector from '../components/AssessmentSelector'
import EmptyState from '../components/EmptyState'
import StatusBadge from '../components/StatusBadge'

export default function NetworkAnalysis({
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

  const nmapAvailable = Boolean(env?.tools?.nmap?.available)
  const nmapResult = activeDetail?.nmap_result

  async function handleRunLive() {
    if (!selectedId) return
    setRunning(true)
    try {
      const updated = await api.runNmap(selectedId)
      onDetailUpdated(updated)
      onNotify('success', 'Live local Nmap scan completed and saved to SQLite.')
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
      const updated = await api.uploadNmapXml(selectedId, file)
      onDetailUpdated(updated)
      onNotify('success', `Imported Nmap XML evidence from "${file.name}".`)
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
        moduleField="nmap_status"
      />

      {!selectedId ? (
        <EmptyState
          icon={Network}
          title="Select or create an assessment first"
          description="Create a new assessment for your local target so Nmap scan results can be linked and stored in SQLite."
        />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Live Run Card */}
            <div className="wg-card p-5">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-bold text-white">Live Local Nmap Scan</h3>
                <StatusBadge value={nmapAvailable ? 'open' : 'medium'} label={nmapAvailable ? 'CLI Ready' : 'Not Detected'} />
              </div>
              <p className="text-xs text-slate-400 mb-4">
                Runs <code className="text-slate-200">nmap -p &lt;port&gt; -sV -oX - &lt;host&gt;</code> strictly against your approved loopback target.
              </p>
              <button onClick={handleRunLive} disabled={running} className="wg-btn-primary">
                <Play className="h-4 w-4" />
                {running ? 'Running Nmap...' : 'Run Live Nmap Scan'}
              </button>
              {!nmapAvailable && (
                <p className="mt-3 text-[11px] text-amber-300/90">
                  Nmap is not currently installed on this backend PATH. Use the XML evidence importer on the right after scanning inside Ubuntu WSL.
                </p>
              )}
            </div>

            {/* Evidence Import Card */}
            <div className="wg-card p-5">
              <h3 className="text-sm font-bold text-white mb-2">Import Nmap XML Evidence</h3>
              <p className="text-xs text-slate-400 mb-3">
                Upload an <code className="text-slate-200">nmap.xml</code> file (invalid XML is strictly validated and rejected).
              </p>
              <div className="mb-4 rounded-lg border border-slate-800 bg-slate-950 p-2.5 font-mono text-[11px] text-sky-300 flex items-center gap-2 overflow-x-auto">
                <Terminal className="h-3.5 w-3.5 text-slate-500 shrink-0" />
                <code>nmap -p {activeDetail?.target?.port || 8000} -oX nmap.xml {activeDetail?.target?.host || '127.0.0.1'}</code>
              </div>
              <input ref={fileRef} type="file" accept=".xml,text/xml" onChange={handleFileUpload} className="hidden" />
              <button
                type="button"
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
                className="wg-btn-secondary"
              >
                <Upload className="h-4 w-4" />
                {uploading ? 'Validating XML...' : 'Upload nmap.xml'}
              </button>
            </div>
          </div>

          {/* Results */}
          <div className="wg-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="text-sm font-bold text-white">Observed Ports &amp; Service State</h3>
                {nmapResult && (
                  <p className="text-xs text-slate-400 mt-0.5">
                    Source: {nmapResult.source} • Host: <span className="font-mono text-slate-200">{nmapResult.host_address || '—'}</span> ({nmapResult.host_state})
                  </p>
                )}
              </div>
              {nmapResult && (
                <button onClick={() => setShowRaw((s) => !s)} className="wg-btn-secondary !py-1.5 !text-xs">
                  {showRaw ? 'Hide Raw XML' : 'View Raw XML'}
                </button>
              )}
            </div>

            {!nmapResult ? (
              <EmptyState
                icon={Network}
                title="No Nmap results recorded yet"
                description="Run a live local Nmap scan or upload sample_evidence/nmap.xml to view port and service state."
              />
            ) : (
              <div className="space-y-4">
                <div className="rounded-lg border border-sky-500/20 bg-sky-500/5 px-4 py-3 text-xs text-sky-200">
                  {nmapResult.summary}
                </div>

                {nmapResult.ports?.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                          <th className="pb-2.5 pr-4">Port</th>
                          <th className="pb-2.5 pr-4">Protocol</th>
                          <th className="pb-2.5 pr-4">State</th>
                          <th className="pb-2.5 pr-4">Service</th>
                          <th className="pb-2.5">Product / Version / Details</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {nmapResult.ports.map((p, idx) => (
                          <tr key={`${p.port}-${idx}`} className="hover:bg-slate-800/40">
                            <td className="py-3 pr-4 font-mono font-semibold text-white">{p.port}</td>
                            <td className="py-3 pr-4 font-mono text-xs text-slate-300">{p.protocol}</td>
                            <td className="py-3 pr-4"><StatusBadge value={p.state} /></td>
                            <td className="py-3 pr-4 text-slate-200">{p.service}</td>
                            <td className="py-3 text-xs text-slate-400">
                              {[p.product, p.version, p.extrainfo].filter(Boolean).join(' ') || '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">No individual port entries present in the XML output.</p>
                )}

                {showRaw && (
                  <pre className="max-h-72 overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-4 font-mono text-[11px] text-slate-300">
                    {nmapResult.raw_xml}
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
