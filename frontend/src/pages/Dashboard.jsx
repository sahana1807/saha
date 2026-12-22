import React, { useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  FileDown,
  Network,
  ShieldCheck,
  Sparkles,
  Target,
  Terminal,
  XCircle,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api/client'
import StatCard from '../components/StatCard'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'

export default function Dashboard({ dashboard, onNavigate, onSelectAssessment, onRefresh, onNotify }) {
  const [seeding, setSeeding] = useState(false)

  const metrics = dashboard?.metrics || {}
  const breakdown = dashboard?.header_severity_breakdown || { pass: 0, info: 0, low: 0, medium: 0 }
  const recent = dashboard?.recent_assessments || []
  const env = dashboard?.environment
  const tools = env?.tools || {}

  const chartData = [
    { name: 'Pass', count: breakdown.pass || 0, color: '#10b981' },
    { name: 'Info', count: breakdown.info || 0, color: '#0ea5e9' },
    { name: 'Low', count: breakdown.low || 0, color: '#6366f1' },
    { name: 'Medium', count: breakdown.medium || 0, color: '#f59e0b' },
  ]

  async function handleSeedSample() {
    setSeeding(true)
    try {
      const res = await api.seedSample()
      onNotify('success', res.message)
      await onRefresh(res.detail?.assessment_id)
    } catch (err) {
      onNotify('error', err.message)
    } finally {
      setSeeding(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Intro Banner */}
      <div className="wg-card overflow-hidden border-sky-500/20 bg-gradient-to-r from-slate-900 via-slate-900 to-sky-950/50 p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-sky-500/30 bg-sky-500/10 px-3 py-1 text-xs font-semibold text-sky-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Dvein Innovations • Cyber Security Internship Prototype
            </div>
            <h2 className="mt-3 text-xl font-bold tracking-tight text-white">
              Unified Local Web Security Assessment Workspace
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-slate-300">
              Combine Nmap port scans, WhatWeb technology clues, Wireshark packet observations, and HTTP
              header inspections into SQLite history and ReportLab PDF reports — strictly for approved local lab targets.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5 shrink-0">
            <button onClick={handleSeedSample} disabled={seeding} className="wg-btn-secondary">
              <Sparkles className="h-4 w-4 text-amber-400" />
              {seeding ? 'Loading...' : 'Load Sample Lab Data'}
            </button>
            <button onClick={() => onNavigate('targets')} className="wg-btn-primary">
              Manage Local Targets
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* KPI Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Approved Local Targets"
          value={metrics.targets ?? 0}
          subtext="Loopback hosts only"
          icon={Target}
          accent="sky"
        />
        <StatCard
          label="Assessments Recorded"
          value={metrics.assessments ?? 0}
          subtext={`${metrics.completed_assessments ?? 0} fully completed`}
          icon={Database}
          accent="indigo"
        />
        <StatCard
          label="Open Ports Observed"
          value={metrics.open_ports_observed ?? 0}
          subtext={`${metrics.technologies_detected ?? 0} WhatWeb clues logged`}
          icon={Network}
          accent="amber"
        />
        <StatCard
          label="Avg Header Score"
          value={metrics.average_header_score != null ? `${metrics.average_header_score}%` : '—'}
          subtext={`${metrics.reports_generated ?? 0} PDF reports exported`}
          icon={FileDown}
          accent="emerald"
        />
      </div>

      {/* Charts + Tool Availability */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="wg-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-white">HTTP Header Review Distribution</h3>
              <p className="text-xs text-slate-400">
                Aggregated across stored assessments (observations &amp; review items)
              </p>
            </div>
            <button
              onClick={() => onNavigate('security')}
              className="text-xs font-medium text-sky-400 hover:text-sky-300"
            >
              Inspect Headers &rarr;
            </button>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    color: '#e2e8f0',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={56}>
                  {chartData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="wg-card p-5">
          <div className="flex items-center gap-2 mb-3">
            <Terminal className="h-4 w-4 text-sky-400" />
            <h3 className="text-sm font-bold text-white">Lab Tool Availability</h3>
          </div>
          <p className="text-xs text-slate-400 mb-4">
            Missing CLI tools fall back seamlessly to XML/JSON/text evidence uploads.
          </p>
          <div className="space-y-2.5">
            {['nmap', 'whatweb', 'curl', 'tshark'].map((toolName) => {
              const info = tools[toolName]
              const ok = Boolean(info?.available)
              return (
                <div
                  key={toolName}
                  className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2.5"
                >
                  <div>
                    <div className="font-mono text-xs font-semibold text-slate-200">{toolName}</div>
                    <div className="text-[11px] text-slate-500">
                      {ok ? 'Ready for live local run' : 'Use evidence file import'}
                    </div>
                  </div>
                  {ok ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Available
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                      <XCircle className="h-3.5 w-3.5" /> Import Mode
                    </span>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Recent Assessments */}
      <div className="wg-card p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-white">Recent Assessments</h3>
            <p className="text-xs text-slate-400">Stored in local SQLite database</p>
          </div>
          <button
            onClick={() => onNavigate('history')}
            className="text-xs font-medium text-sky-400 hover:text-sky-300"
          >
            View Full History &rarr;
          </button>
        </div>

        {recent.length === 0 ? (
          <EmptyState
            icon={Activity}
            title="No assessments recorded yet"
            description="Load the sanitized sample lab dataset to preview all charts and PDF reports, or add your own local target (127.0.0.1:8000)."
            action={
              <button onClick={handleSeedSample} disabled={seeding} className="wg-btn-primary">
                <Sparkles className="h-4 w-4" />
                {seeding ? 'Loading...' : 'Load Sample Lab Data'}
              </button>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="pb-2.5 pr-4">Assessment</th>
                  <th className="pb-2.5 pr-4">Target</th>
                  <th className="pb-2.5 pr-4">Nmap</th>
                  <th className="pb-2.5 pr-4">WhatWeb</th>
                  <th className="pb-2.5 pr-4">HTTP</th>
                  <th className="pb-2.5 pr-4">Wireshark</th>
                  <th className="pb-2.5 pr-4">Score</th>
                  <th className="pb-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {recent.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-800/40">
                    <td className="py-3 pr-4">
                      <div className="font-medium text-slate-100">#{a.id} {a.title}</div>
                      <div className="text-[11px] text-slate-500">{a.assessor_name}</div>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-sky-300">{a.target_url}</td>
                    <td className="py-3 pr-4"><StatusBadge value={a.nmap_status} /></td>
                    <td className="py-3 pr-4"><StatusBadge value={a.whatweb_status} /></td>
                    <td className="py-3 pr-4"><StatusBadge value={a.http_status} /></td>
                    <td className="py-3 pr-4"><StatusBadge value={a.wireshark_status} /></td>
                    <td className="py-3 pr-4 font-semibold text-slate-200">
                      {a.header_score != null ? `${a.header_score}/100` : '—'}
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => {
                          onSelectAssessment(a.id)
                          onNavigate('reports')
                        }}
                        className="text-xs font-medium text-sky-400 hover:text-sky-300"
                      >
                        Open &rarr;
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Section 10 Learning Outcome Reminder */}
      <div className="flex items-start gap-3 rounded-xl border border-sky-500/20 bg-sky-500/5 p-4 text-xs text-sky-200/90">
        <AlertTriangle className="h-4 w-4 text-sky-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-sky-300">Interpretation Guideline:</strong> An open port, detected
          technology clue, or missing HTTP security header is an <strong>observation or review item</strong>,
          not automatic proof of an exploitable vulnerability. Always test only your own local lab website.
        </p>
      </div>
    </div>
  )
}
