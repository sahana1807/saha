import React, { useState } from 'react'
import { CheckCircle2, Circle, Download, FileDown, FileText, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import AssessmentSelector from '../components/AssessmentSelector'
import EmptyState from '../components/EmptyState'

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  return `${(bytes / 1024).toFixed(1)} KB`
}

export default function Reports({
  assessments,
  selectedId,
  onSelectAssessment,
  activeDetail,
  reports,
  onRefresh,
  onNotify,
}) {
  const [generating, setGenerating] = useState(false)

  const checklist = [
    { label: 'Network Analysis (Nmap)', done: activeDetail?.nmap_status === 'completed' },
    { label: 'Website Analysis (WhatWeb)', done: activeDetail?.whatweb_status === 'completed' },
    { label: 'Traffic Analysis (Wireshark)', done: activeDetail?.wireshark_status === 'completed' },
    { label: 'Security Assessment (HTTP Headers)', done: activeDetail?.http_status === 'completed' },
  ]

  async function handleGenerate() {
    if (!selectedId) return
    setGenerating(true)
    try {
      const report = await api.generateReport(selectedId)
      onNotify('success', `Generated PDF report: ${report.filename}`)
      await onRefresh()
      window.open(api.downloadReportUrl(report.id), '_blank', 'noopener')
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setGenerating(false)
    }
  }

  async function handleDelete(reportId) {
    if (!window.confirm('Delete this generated PDF report?')) return
    try {
      await api.deleteReport(reportId)
      onNotify('info', 'Report deleted.')
      await onRefresh()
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
      />

      {activeDetail && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="wg-card p-5 lg:col-span-2">
            <div className="flex items-center gap-2 mb-1">
              <FileDown className="h-5 w-5 text-sky-400" />
              <h3 className="text-base font-bold text-white">Generate ReportLab PDF Report</h3>
            </div>
            <p className="text-xs text-slate-400 mb-5">
              Exports a formatted A4 PDF report containing target metadata, Nmap ports, WhatWeb clues,
              Wireshark observations, actual HTTP header values, recommendations, and Section 10 scope disclaimer.
            </p>

            <div className="grid gap-3 sm:grid-cols-2 mb-5">
              {checklist.map((item) => (
                <div
                  key={item.label}
                  className={`flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-xs ${
                    item.done
                      ? 'border-emerald-500/25 bg-emerald-500/5 text-emerald-200'
                      : 'border-slate-800 bg-slate-950/60 text-slate-400'
                  }`}
                >
                  {item.done ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  ) : (
                    <Circle className="h-4 w-4 text-slate-600 shrink-0" />
                  )}
                  {item.label}
                </div>
              ))}
            </div>

            <button onClick={handleGenerate} disabled={generating} className="wg-btn-primary">
              <FileDown className="h-4 w-4" />
              {generating ? 'Building PDF via ReportLab...' : 'Generate & Download PDF Report'}
            </button>
          </div>

          <div className="wg-card p-5">
            <h4 className="text-sm font-bold text-white mb-3">Report Snapshot</h4>
            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Assessment</dt>
                <dd className="font-semibold text-white">#{activeDetail.id}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Target</dt>
                <dd className="font-mono text-sky-300 truncate">{activeDetail.target?.url}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Header Score</dt>
                <dd className="font-semibold text-white">
                  {activeDetail.http_result?.score != null ? `${activeDetail.http_result.score}/100` : 'Pending'}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Open Ports</dt>
                <dd className="text-slate-200">
                  {(activeDetail.nmap_result?.ports || []).filter((p) => p.state === 'open').length}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Tech Clues</dt>
                <dd className="text-slate-200">
                  {(activeDetail.whatweb_result?.technologies || []).length}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Packet Notes</dt>
                <dd className="text-slate-200">{(activeDetail.wireshark_observations || []).length}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Recommendations</dt>
                <dd className="text-slate-200">{(activeDetail.recommendations || []).length}</dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {/* Exported PDF Archive */}
      <div className="wg-card p-5">
        <h3 className="text-sm font-bold text-white mb-4">Generated PDF Reports ({reports.length})</h3>
        {reports.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No PDF reports generated yet"
            description="Select an assessment above and click 'Generate & Download PDF Report' to export your first ReportLab PDF."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="pb-2.5 pr-4">Filename</th>
                  <th className="pb-2.5 pr-4">Assessment</th>
                  <th className="pb-2.5 pr-4">Target</th>
                  <th className="pb-2.5 pr-4">Score</th>
                  <th className="pb-2.5 pr-4">Size</th>
                  <th className="pb-2.5 pr-4">Generated</th>
                  <th className="pb-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/40">
                    <td className="py-3 pr-4 font-mono text-xs text-slate-200">{r.filename}</td>
                    <td className="py-3 pr-4 text-xs text-slate-300">#{r.assessment_id} {r.assessment_title}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-sky-300">{r.target_url}</td>
                    <td className="py-3 pr-4 text-xs font-semibold text-white">
                      {r.header_score != null ? `${r.header_score}/100` : '—'}
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-400">{formatBytes(r.file_size)}</td>
                    <td className="py-3 pr-4 text-xs text-slate-400">{r.generated_at?.slice(0, 19).replace('T', ' ')}</td>
                    <td className="py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <a
                          href={api.downloadReportUrl(r.id)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="wg-btn-secondary !px-2.5 !py-1 !text-xs"
                        >
                          <Download className="h-3.5 w-3.5" />
                          PDF
                        </a>
                        <button
                          onClick={() => handleDelete(r.id)}
                          className="rounded p-1.5 text-slate-500 hover:bg-rose-500/10 hover:text-rose-300"
                          title="Delete report"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
