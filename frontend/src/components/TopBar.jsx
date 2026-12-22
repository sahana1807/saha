import React from 'react'
import { Menu, Plus, RefreshCw } from 'lucide-react'
import { NAV_ITEMS } from './Sidebar'

export default function TopBar({ activePage, onOpenMobile, onOpenNewAssessment, onRefresh, refreshing }) {
  const current = NAV_ITEMS.find((i) => i.id === activePage) || NAV_ITEMS[0]

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-slate-800/80 bg-slate-950/85 px-4 py-3.5 backdrop-blur-md sm:px-6 lg:px-8">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onOpenMobile}
          className="rounded-lg border border-slate-800 bg-slate-900 p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
          aria-label="Open navigation"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-lg font-bold tracking-tight text-white">{current.label}</h1>
          <p className="hidden text-xs text-slate-400 sm:block">
            WebGuard — Cyber Security Internship Local Assessment Dashboard
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <button
          onClick={onRefresh}
          disabled={refreshing}
          className="wg-btn-secondary !px-3 !py-2"
          title="Refresh data"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin text-sky-400' : ''}`} />
          <span className="hidden sm:inline">Refresh</span>
        </button>
        <button onClick={onOpenNewAssessment} className="wg-btn-primary !px-3.5 !py-2">
          <Plus className="h-4 w-4" />
          <span className="hidden sm:inline">New Assessment</span>
        </button>
      </div>
    </header>
  )
}
