import React, { useRef, useState } from 'react'
import { Activity, Info, Plus, Trash2, Upload } from 'lucide-react'
import { api } from '../api/client'
import AssessmentSelector from '../components/AssessmentSelector'
import EmptyState from '../components/EmptyState'

const INITIAL_FORM = {
  frame_number: '',
  timestamp: '',
  source_ip: '127.0.0.1',
  source_port: '',
  destination_ip: '127.0.0.1',
  destination_port: '8000',
  protocol: 'HTTP',
  display_filter: 'tcp.port == 8000',
  packet_summary: '',
  observation: '',
  wsl_note: '',
}

export default function TrafficAnalysis({
  assessments,
  selectedId,
  onSelectAssessment,
  activeDetail,
  onDetailUpdated,
  onNotify,
}) {
  const fileRef = useRef(null)
  const [form, setForm] = useState(INITIAL_FORM)
  const [saving, setSaving] = useState(false)
  const [importing, setImporting] = useState(false)

  const observations = activeDetail?.wireshark_observations || []

  async function handleSubmit(e) {
    e.preventDefault()
    if (!selectedId) return
    setSaving(true)
    try {
      const payload = {
        frame_number: form.frame_number ? Number(form.frame_number) : null,
        timestamp: form.timestamp.trim(),
        source_ip: form.source_ip.trim() || '127.0.0.1',
        source_port: form.source_port ? Number(form.source_port) : null,
        destination_ip: form.destination_ip.trim() || '127.0.0.1',
        destination_port: form.destination_port ? Number(form.destination_port) : null,
        protocol: form.protocol.trim().toUpperCase(),
        display_filter: form.display_filter.trim() || 'tcp.port == 8000',
        packet_summary: form.packet_summary.trim(),
        observation: form.observation.trim(),
        wsl_note: form.wsl_note.trim(),
      }
      const updated = await api.addWiresharkObs(selectedId, payload)
      onDetailUpdated(updated)
      setForm({ ...INITIAL_FORM, destination_port: String(activeDetail?.target?.port || 8000) })
      onNotify('success', 'Wireshark packet observation logged.')
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleImportJson(e) {
    const file = e.target.files?.[0]
    if (!file || !selectedId) return
    setImporting(true)
    try {
      const updated = await api.importWiresharkJson(selectedId, file)
      onDetailUpdated(updated)
      onNotify('success', `Imported Wireshark observations from "${file.name}".`)
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setImporting(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  async function handleDelete(obsId) {
    try {
      const updated = await api.deleteWiresharkObs(selectedId, obsId)
      onDetailUpdated(updated)
      onNotify('info', 'Removed Wireshark observation.')
    } catch (err) {
      onNotify('error', err.message)
    }
  }

  return (
    <div className="space-y-6">
      <AssessmentSelector
        assessments={assessments}
        selectedId={selectedId}
        onChange={onSelectAssessment}
        moduleField="wireshark_status"
      />

      {/* WSL Capture Tip */}
      <div className="flex items-start gap-3 rounded-xl border border-sky-500/20 bg-sky-500/5 p-4 text-xs text-sky-200">
        <Info className="h-4 w-4 text-sky-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          Use display filter <code className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-sky-300">tcp.port == {activeDetail?.target?.port || 8000}</code> in
          Wireshark to inspect your local lab traffic. If Windows Wireshark cannot see Ubuntu WSL loopback packets, document that
          limitation in the WSL Note field or import sanitized observations (<code className="text-sky-300">sample_evidence/wireshark_observations.json</code>).
        </p>
      </div>

      {!selectedId ? (
        <EmptyState
          icon={Activity}
          title="Select or create an assessment first"
          description="Attach manual Wireshark packet observations to an active local assessment."
        />
      ) : (
        <div className="grid gap-6 xl:grid-cols-5">
          {/* Manual Entry Form */}
          <div className="wg-card p-5 xl:col-span-2">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-bold text-white">Log Packet Observation</h3>
              <div>
                <input ref={fileRef} type="file" accept=".json,application/json" onChange={handleImportJson} className="hidden" />
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  disabled={importing}
                  className="wg-btn-secondary !px-2.5 !py-1.5 !text-xs"
                >
                  <Upload className="h-3.5 w-3.5" />
                  {importing ? 'Importing...' : 'Import JSON'}
                </button>
              </div>
            </div>

            <form onSubmit={handleSubmit} className="space-y-3">
              <div className="grid grid-cols-3 gap-2.5">
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Frame #</label>
                  <input
                    type="number"
                    min="1"
                    className="wg-input"
                    value={form.frame_number}
                    onChange={(e) => setForm({ ...form, frame_number: e.target.value })}
                    placeholder="4"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Protocol</label>
                  <select
                    className="wg-input"
                    value={form.protocol}
                    onChange={(e) => setForm({ ...form, protocol: e.target.value })}
                  >
                    <option value="TCP">TCP</option>
                    <option value="HTTP">HTTP</option>
                    <option value="TLS">TLS</option>
                    <option value="DNS">DNS</option>
                    <option value="ICMP">ICMP</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Timestamp</label>
                  <input
                    type="text"
                    className="wg-input font-mono text-xs"
                    value={form.timestamp}
                    onChange={(e) => setForm({ ...form, timestamp: e.target.value })}
                    placeholder="0.0014"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Source IP</label>
                  <input
                    type="text"
                    className="wg-input font-mono text-xs"
                    value={form.source_ip}
                    onChange={(e) => setForm({ ...form, source_ip: e.target.value })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Source Port</label>
                  <input
                    type="number"
                    min="1"
                    max="65535"
                    className="wg-input font-mono text-xs"
                    value={form.source_port}
                    onChange={(e) => setForm({ ...form, source_port: e.target.value })}
                    placeholder="54312"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Dest IP</label>
                  <input
                    type="text"
                    className="wg-input font-mono text-xs"
                    value={form.destination_ip}
                    onChange={(e) => setForm({ ...form, destination_ip: e.target.value })}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-slate-400">Dest Port</label>
                  <input
                    type="number"
                    min="1"
                    max="65535"
                    className="wg-input font-mono text-xs"
                    value={form.destination_port}
                    onChange={(e) => setForm({ ...form, destination_port: e.target.value })}
                    placeholder="8000"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Display Filter</label>
                <input
                  type="text"
                  className="wg-input font-mono text-xs"
                  value={form.display_filter}
                  onChange={(e) => setForm({ ...form, display_filter: e.target.value })}
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Packet Summary</label>
                <input
                  type="text"
                  className="wg-input"
                  value={form.packet_summary}
                  onChange={(e) => setForm({ ...form, packet_summary: e.target.value })}
                  placeholder="e.g., GET / HTTP/1.1"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Security Observation</label>
                <textarea
                  rows={2}
                  className="wg-input resize-none"
                  value={form.observation}
                  onChange={(e) => setForm({ ...form, observation: e.target.value })}
                  placeholder="e.g., Plaintext HTTP request observed on local loopback."
                  required
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">WSL / Capture Note (optional)</label>
                <input
                  type="text"
                  className="wg-input"
                  value={form.wsl_note}
                  onChange={(e) => setForm({ ...form, wsl_note: e.target.value })}
                  placeholder="Captured on lo interface in Ubuntu WSL."
                />
              </div>

              <button type="submit" disabled={saving} className="wg-btn-primary w-full">
                <Plus className="h-4 w-4" />
                {saving ? 'Saving Observation...' : 'Add Packet Observation'}
              </button>
            </form>
          </div>

          {/* Recorded Observations List */}
          <div className="wg-card p-5 xl:col-span-3">
            <h3 className="text-sm font-bold text-white mb-4">
              Recorded Packet Observations ({observations.length})
            </h3>
            {observations.length === 0 ? (
              <EmptyState
                icon={Activity}
                title="No Wireshark observations logged"
                description="Add a manual packet observation on the left or import sample_evidence/wireshark_observations.json."
              />
            ) : (
              <div className="space-y-3">
                {observations.map((obs) => (
                  <div
                    key={obs.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/70 p-4"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded bg-sky-500/15 px-2 py-0.5 font-mono text-[11px] font-semibold text-sky-300">
                          {obs.protocol}
                        </span>
                        {obs.frame_number != null && (
                          <span className="font-mono text-xs text-slate-400">Frame #{obs.frame_number}</span>
                        )}
                        <span className="font-mono text-xs text-slate-300">
                          {obs.source_ip}{obs.source_port ? `:${obs.source_port}` : ''} &rarr;{' '}
                          {obs.destination_ip}{obs.destination_port ? `:${obs.destination_port}` : ''}
                        </span>
                      </div>
                      <button
                        onClick={() => handleDelete(obs.id)}
                        className="rounded p-1 text-slate-500 hover:bg-rose-500/10 hover:text-rose-300"
                        title="Delete observation"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <p className="mt-2 font-mono text-xs font-semibold text-white">{obs.packet_summary}</p>
                    <p className="mt-1 text-xs leading-relaxed text-slate-300">{obs.observation}</p>
                    <div className="mt-2 flex flex-wrap gap-2 text-[10px] text-slate-500">
                      <span className="rounded bg-slate-900 px-2 py-0.5 font-mono">Filter: {obs.display_filter}</span>
                      {obs.timestamp && <span className="rounded bg-slate-900 px-2 py-0.5 font-mono">t={obs.timestamp}s</span>}
                      {obs.wsl_note && <span className="italic text-slate-400">{obs.wsl_note}</span>}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
