import React from 'react'
import {
  Activity,
  FileDown,
  Globe,
  History,
  LayoutDashboard,
  Network,
  Shield,
  ShieldCheck,
  Target,
  X,
} from 'lucide-react'

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, hint: 'Overview' },
  { id: 'targets', label: 'Target Management', icon: Target, hint: 'Local Scope' },
  { id: 'network', label: 'Network Analysis', icon: Network, hint: 'Nmap' },
  { id: 'website', label: 'Website Analysis', icon: Globe, hint: 'WhatWeb' },
  { id: 'traffic', label: 'Traffic Analysis', icon: Activity, hint: 'Wireshark' },
  { id: 'security', label: 'Security Assessment', icon: ShieldCheck, hint: 'HTTP Headers' },
  { id: 'reports', label: 'Report Generation', icon: FileDown, hint: 'ReportLab PDF' },
  { id: 'history', label: 'Assessment History', icon: History, hint: 'SQLite' },
]

export default function Sidebar({ activePage, onNavigate, mobileOpen, onCloseMobile, env }) {
  const inner = (
    <div className="flex h-full flex-col bg-slate-950 border-r border-slate-800/90">
      <div className="flex items-center justify-between px-5 py-5 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-sky-500 to-cyan-600 shadow-md shadow-sky-900/40">
            <Shield className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-white">WebGuard</div>
            <div className="text-[11px] font-medium text-sky-400">Local Security Lab</div>
          </div>
        </div>
        <button
          onClick={onCloseMobile}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        <div className="px-2 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
          Assessment Modules
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const active = activePage === item.id
          return (
            <button
              key={item.id}
              onClick={() => {
                onNavigate(item.id)
                onCloseMobile()
              }}
              className={`group flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition ${
                active
                  ? 'bg-sky-500/15 text-sky-300 ring-1 ring-inset ring-sky-500/30'
                  : 'text-slate-400 hover:bg-slate-900 hover:text-slate-100'
              }`}
            >
              <span className="flex items-center gap-2.5 font-medium">
                <Icon className={`h-4 w-4 ${active ? 'text-sky-400' : 'text-slate-500 group-hover:text-slate-300'}`} />
                {item.label}
              </span>
              <span
                className={`text-[10px] rounded px-1.5 py-0.5 font-mono ${
                  active ? 'bg-sky-500/20 text-sky-300' : 'bg-slate-900 text-slate-500'
                }`}
              >
                {item.hint}
              </span>
            </button>
          )
        })}
      </nav>

      <div className="border-t border-slate-800/80 p-4">
        <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            Loopback Guard Active
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
            Strictly scoped to <code className="text-slate-200">127.0.0.1</code>,{' '}
            <code className="text-slate-200">localhost</code>, and <code className="text-slate-200">::1</code>.
          </p>
          {env && (
            <div className="mt-2 pt-2 border-t border-slate-800/80 text-[10px] text-slate-500 font-mono">
              {env.is_wsl ? 'Ubuntu WSL' : env.os} • Py {env.python_version}
            </div>
          )}
        </div>
      </div>
    </div>
  )

  return (
    <>
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-64">{inner}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={onCloseMobile} />
          <div className="fixed inset-y-0 left-0 w-72">{inner}</div>
        </div>
      )}
    </>
  )
}
