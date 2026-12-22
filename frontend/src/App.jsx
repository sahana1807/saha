import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api/client'
import Sidebar from './components/Sidebar'
import TopBar from './components/TopBar'
import Toast from './components/Toast'
import NewAssessmentModal from './components/NewAssessmentModal'
import Dashboard from './pages/Dashboard'
import Targets from './pages/Targets'
import NetworkAnalysis from './pages/NetworkAnalysis'
import WebsiteAnalysis from './pages/WebsiteAnalysis'
import TrafficAnalysis from './pages/TrafficAnalysis'
import SecurityAssessment from './pages/SecurityAssessment'
import Reports from './pages/Reports'
import History from './pages/History'

export default function App() {
  const [activePage, setActivePage] = useState('dashboard')
  const [mobileOpen, setMobileOpen] = useState(false)
  const [newModalOpen, setNewModalOpen] = useState(false)

  const [dashboard, setDashboard] = useState(null)
  const [targets, setTargets] = useState([])
  const [assessments, setAssessments] = useState([])
  const [reports, setReports] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [activeDetail, setActiveDetail] = useState(null)

  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [backendError, setBackendError] = useState('')
  const [toast, setToast] = useState(null)

  const notify = useCallback((type, message) => {
    setToast({ type, message })
  }, [])

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 5000)
    return () => clearTimeout(timer)
  }, [toast])

  const loadAll = useCallback(
    async (preferId) => {
      setRefreshing(true)
      try {
        const [dash, tList, aList, rList] = await Promise.all([
          api.getDashboard(),
          api.listTargets(),
          api.listAssessments(),
          api.listReports(),
        ])
        setDashboard(dash)
        setTargets(tList)
        setAssessments(aList)
        setReports(rList)
        setBackendError('')

        const targetId = preferId ?? selectedId ?? aList[0]?.id ?? null
        if (targetId && aList.some((a) => a.id === targetId)) {
          setSelectedId(targetId)
          const detail = await api.getAssessment(targetId)
          setActiveDetail(detail)
        } else if (aList[0]) {
          setSelectedId(aList[0].id)
          const detail = await api.getAssessment(aList[0].id)
          setActiveDetail(detail)
        } else {
          setSelectedId(null)
          setActiveDetail(null)
        }
      } catch (err) {
        setBackendError(err.message || 'Unable to reach FastAPI backend on http://127.0.0.1:8001.')
      } finally {
        setLoading(false)
        setRefreshing(false)
      }
    },
    [selectedId],
  )

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleSelectAssessment(id) {
    setSelectedId(id)
    try {
      const detail = await api.getAssessment(id)
      setActiveDetail(detail)
    } catch (err) {
      notify('error', err.message)
    }
  }

  async function handleDetailUpdated(updated) {
    setActiveDetail(updated)
    setSelectedId(updated.id)
    const [dash, aList] = await Promise.all([api.getDashboard(), api.listAssessments()])
    setDashboard(dash)
    setAssessments(aList)
  }

  function renderPage() {
    switch (activePage) {
      case 'targets':
        return <Targets targets={targets} onRefresh={() => loadAll()} onNotify={notify} />
      case 'network':
        return (
          <NetworkAnalysis
            assessments={assessments}
            selectedId={selectedId}
            onSelectAssessment={handleSelectAssessment}
            activeDetail={activeDetail}
            onDetailUpdated={handleDetailUpdated}
            env={dashboard?.environment}
            onNotify={notify}
          />
        )
      case 'website':
        return (
          <WebsiteAnalysis
            assessments={assessments}
            selectedId={selectedId}
            onSelectAssessment={handleSelectAssessment}
            activeDetail={activeDetail}
            onDetailUpdated={handleDetailUpdated}
            env={dashboard?.environment}
            onNotify={notify}
          />
        )
      case 'traffic':
        return (
          <TrafficAnalysis
            assessments={assessments}
            selectedId={selectedId}
            onSelectAssessment={handleSelectAssessment}
            activeDetail={activeDetail}
            onDetailUpdated={handleDetailUpdated}
            onNotify={notify}
          />
        )
      case 'security':
        return (
          <SecurityAssessment
            assessments={assessments}
            selectedId={selectedId}
            onSelectAssessment={handleSelectAssessment}
            activeDetail={activeDetail}
            onDetailUpdated={handleDetailUpdated}
            onNotify={notify}
          />
        )
      case 'reports':
        return (
          <Reports
            assessments={assessments}
            selectedId={selectedId}
            onSelectAssessment={handleSelectAssessment}
            activeDetail={activeDetail}
            reports={reports}
            onRefresh={() => loadAll()}
            onNotify={notify}
          />
        )
      case 'history':
        return (
          <History
            assessments={assessments}
            onSelectAssessment={handleSelectAssessment}
            onNavigate={setActivePage}
            onRefresh={() => loadAll()}
            onNotify={notify}
          />
        )
      default:
        return (
          <Dashboard
            dashboard={dashboard}
            onNavigate={setActivePage}
            onSelectAssessment={handleSelectAssessment}
            onRefresh={(id) => loadAll(id)}
            onNotify={notify}
          />
        )
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        env={dashboard?.environment}
      />

      <div className="lg:pl-64 flex flex-col min-h-screen">
        <TopBar
          activePage={activePage}
          onOpenMobile={() => setMobileOpen(true)}
          onOpenNewAssessment={() => setNewModalOpen(true)}
          onRefresh={() => loadAll()}
          refreshing={refreshing}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {backendError && (
            <div className="mb-6 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
              <strong className="font-semibold">Backend Connection Error:</strong> {backendError}
              <p className="mt-1 text-xs text-rose-300/80">
                Start the FastAPI backend via <code className="rounded bg-slate-950 px-1.5 py-0.5 font-mono">uvicorn app.main:app --reload --port 8001</code> inside <code className="font-mono">backend/</code>.
              </p>
            </div>
          )}

          {loading ? (
            <div className="flex h-64 items-center justify-center">
              <div className="text-sm text-slate-400 animate-pulse">Loading WebGuard workspace...</div>
            </div>
          ) : (
            renderPage()
          )}
        </main>

        <footer className="border-t border-slate-800/80 px-6 py-3 text-center text-[11px] text-slate-500">
          WebGuard v1.0.0 • Dvein Innovations Cyber Security Internship • Strictly for authorized local lab targets (127.0.0.1 / localhost / ::1)
        </footer>
      </div>

      <NewAssessmentModal
        open={newModalOpen}
        onClose={() => setNewModalOpen(false)}
        targets={targets}
        onCreated={(created) => {
          loadAll(created.id)
          setActivePage('network')
        }}
        onNotify={notify}
        onGoTargets={() => setActivePage('targets')}
      />

      <Toast toast={toast} onDismiss={() => setToast(null)} />
    </div>
  )
}
