import React, { useMemo, useState } from 'react'
import { Columns2, Eye, History as HistoryIcon, Search, Trash2, X } from 'lucide-react'
import { api } from '../api/client'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'

export default function History({ assessments, onSelectAssessment, onNavigate, onRefresh, onNotify }) {
  const [query, setQuery] = useState('')
  const [compareIds, setCompareIds] = useState([])
  const [compareData, setCompareData] = useState(null)
  const [detailModal, setDetailModal] = useState(null)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return assessments
    return assessments.filter(
      (a) =>
        String(a.title || '').toLowerCase().includes(q) ||
        String(a.target_url || '').toLowerCase().includes(q) ||
        String(a.assessor_name || '').toLowerCase().includes(q) ||
        String(a.id).includes(q),
    )
  }, [assessments, query])

  function toggleCompare(id) {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id)
      if (prev.length >= 4) {
        onNotify('info', 'Select up to 4 assessments to compare side by side.')
        return prev
      }
      return [...prev, id]
    })
  }

  async function handleCompare() {
    if (compareIds.length < 2) return
    try {
      const res = await api.compareAssessments(compareIds)
      setCompareData(res.assessments)
    } catch (err) {
      onNotify('error', err.message)
    }
  }

  async function handleInspect(id) {
    try {
      const detail = await api.getAssessment(id)
      setDetailModal(detail)
    } catch (err) {
      onNotify('error', err.message)
    }
  }

  async function handleDelete(a) {
    if (!window.confirm(`Delete assessment #${a.id} ("${a.title}") from SQLite?`)) return
    try {
      await api.deleteAssessment(a.id)
      setCompareIds((prev) => prev.filter((x) => x !== a.id))
      onNotify('info', `Deleted assessment #${a.id}.`)
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message)
    }
  }

  return (
    <div className="space-y-6">
      {/* Toolbar */}
      <div className="wg-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            className="wg-input pl-9"
            placeholder="Filter by title, URL, assessor, or ID..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div className="flex items-center gap-2">
          {compareIds.length >= 2 && (
            <button onClick={handleCompare} className="wg-btn-primary !py-2">
              <Columns2 className="h-4 w-4" />
              Compare ({compareIds.length})
            </button>
          )}
          {compareIds.length > 0 && (
            <button
              onClick={() => {
                setCompareIds([])
                setCompareData(null)
              }}
              className="wg-btn-secondary !py-2"
            >
              Clear
            </button>
          )}
        </div>
      </div>

      {/* Side-by-Side Comparison */}
      {compareData && (
        <div className="wg-card p-5 border-sky-500/30">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white">Side-by-Side Assessment Comparison</h3>
            <button onClick={() => setCompareData(null)} className="text-slate-400 hover:text-white">
              <X className="h-4 w-4" />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2 pr-4 w-40">Metric</th>
                  {compareData.map((a) => (
                    <th key={a.id} className="pb-2 pr-4 font-bold text-white">
                      #{a.id} {a.title}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                <tr>
                  <td className="py-2.5 pr-4 text-slate-400">Target URL</td>
                  {compareData.map((a) => (
                    <td key={a.id} className="py-2.5 pr-4 font-mono text-sky-300">{a.target?.url}</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-slate-400">Header Score</td>
                  {compareData.map((a) => (
                    <td key={a.id} className="py-2.5 pr-4 font-bold text-white">
                      {a.http_result?.score != null ? `${a.http_result.score}/100` : 'Pending'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-slate-400">Open Ports</td>
                  {compareData.map((a) => (
                    <td key={a.id} className="py-2.5 pr-4 text-slate-200">
                      {(a.nmap_result?.ports || [])
                        .filter((p) => p.state === 'open')
                        .map((p) => `${p.port}/${p.protocol}`)
                        .join(', ') || 'None'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-slate-400">Technologies</td>
                  {compareData.map((a) => (
                    <td key={a.id} className="py-2.5 pr-4 text-slate-200">
                      {(a.whatweb_result?.technologies || []).map((t) => t.name).join(', ') || 'None'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-slate-400">Packet Notes</td>
                  {compareData.map((a) => (
                    <td key={a.id} className="py-2.5 pr-4 text-slate-200">
                      {(a.wireshark_observations || []).length}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* History Table */}
      <div className="wg-card p-5">
        <h3 className="text-sm font-bold text-white mb-4">SQLite Assessment History ({filtered.length})</h3>
        {filtered.length === 0 ? (
          <EmptyState
            icon={HistoryIcon}
            title="No matching assessments"
            description="Create a new assessment or load sample lab data from the Dashboard."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="pb-2.5 pr-3 w-8">Cmp</th>
                  <th className="pb-2.5 pr-4">ID / Title</th>
                  <th className="pb-2.5 pr-4">Target</th>
                  <th className="pb-2.5 pr-4">Status</th>
                  <th className="pb-2.5 pr-4">Score</th>
                  <th className="pb-2.5 pr-4">Updated</th>
                  <th className="pb-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {filtered.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-800/40">
                    <td className="py-3 pr-3">
                      <input
                        type="checkbox"
                        checked={compareIds.includes(a.id)}
                        onChange={() => toggleCompare(a.id)}
                        className="h-4 w-4 rounded border-slate-600 bg-slate-900 accent-sky-500"
                      />
                    </td>
                    <td className="py-3 pr-4">
                      <div className="font-semibold text-white">#{a.id} {a.title}</div>
                      <div className="text-[11px] text-slate-500">
                        {a.assessor_name} • {a.wireshark_count || 0} packet note(s) • {a.report_count || 0} PDF(s)
                      </div>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-sky-300">{a.target_url}</td>
                    <td className="py-3 pr-4"><StatusBadge value={a.status} /></td>
                    <td className="py-3 pr-4 font-semibold text-white">
                      {a.header_score != null ? `${a.header_score}/100` : '—'}
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-400">
                      {a.updated_at?.slice(0, 19).replace('T', ' ')}
                    </td>
                    <td className="py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          onClick={() => handleInspect(a.id)}
                          className="wg-btn-secondary !px-2.5 !py-1 !text-xs"
                          title="Inspect stored record"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => {
                            onSelectAssessment(a.id)
                            onNavigate('reports')
                          }}
                          className="wg-btn-secondary !px-2.5 !py-1 !text-xs"
                        >
                          Open
                        </button>
                        <button
                          onClick={() => handleDelete(a)}
                          className="rounded p-1.5 text-slate-500 hover:bg-rose-500/10 hover:text-rose-300"
                          title="Delete assessment"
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

      {/* Stored Detail Modal */}
      {detailModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={() => setDetailModal(null)} />
          <div className="wg-card relative z-10 max-h-[85vh] w-full max-w-3xl overflow-y-auto p-6">
            <div className="flex items-start justify-between border-b border-slate-800 pb-4">
              <div>
                <h2 className="text-base font-bold text-white">
                  #{detailModal.id} — {detailModal.title}
                </h2>
                <p className="mt-0.5 font-mono text-xs text-sky-300">{detailModal.target?.url}</p>
              </div>
              <button onClick={() => setDetailModal(null)} className="rounded p-1 text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-4 text-xs">
              <div>
                <h4 className="font-bold text-slate-200 mb-1">Nmap Summary</h4>
                <p className="text-slate-400">{detailModal.nmap_result?.summary || 'Not recorded.'}</p>
              </div>
              <div>
                <h4 className="font-bold text-slate-200 mb-1">WhatWeb Summary</h4>
                <p className="text-slate-400">{detailModal.whatweb_result?.summary || 'Not recorded.'}</p>
              </div>
              <div>
                <h4 className="font-bold text-slate-200 mb-1">HTTP Header Summary</h4>
                <p className="text-slate-400">{detailModal.http_result?.summary || 'Not recorded.'}</p>
              </div>
              <div>
                <h4 className="font-bold text-slate-200 mb-1">
                  Wireshark Observations ({detailModal.wireshark_observations?.length || 0})
                </h4>
                <ul className="list-disc pl-5 text-slate-400 space-y-1">
                  {(detailModal.wireshark_observations || []).map((o) => (
                    <li key={o.id}>
                      <span className="font-mono text-slate-200">{o.packet_summary}</span> — {o.observation}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="font-bold text-slate-200 mb-1">
                  Recommendations ({detailModal.recommendations?.length || 0})
                </h4>
                <ul className="list-disc pl-5 text-slate-400 space-y-1">
                  {(detailModal.recommendations || []).map((r, i) => (
                    <li key={i}>
                      <strong className="text-slate-200">[{r.source}]</strong> {r.item} — {r.recommendation}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
