const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options)
  const contentType = res.headers.get('content-type') || ''

  if (!res.ok) {
    let message = `Request failed (${res.status})`
    if (contentType.includes('application/json')) {
      try {
        const err = await res.json()
        message = err.detail || err.message || message
      } catch {
        // ignore JSON parse error
      }
    } else {
      const txt = await res.text()
      if (txt) message = txt.slice(0, 300)
    }
    throw new Error(message)
  }

  if (contentType.includes('application/json')) {
    return res.json()
  }
  return res.text()
}

export const api = {
  getDashboard: () => request('/dashboard/summary'),
  getEnvironment: () => request('/system/environment'),
  seedSample: () => request('/system/seed-sample', { method: 'POST' }),

  // Targets
  listTargets: () => request('/targets'),
  validateTarget: (url) =>
    request('/targets/validate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    }),
  createTarget: (payload) =>
    request('/targets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteTarget: (id) => request(`/targets/${id}`, { method: 'DELETE' }),

  // Assessments
  listAssessments: () => request('/assessments'),
  getAssessment: (id) => request(`/assessments/${id}`),
  compareAssessments: (ids) => request(`/assessments/compare?ids=${ids.join(',')}`),
  createAssessment: (payload) =>
    request('/assessments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateAssessment: (id, payload) =>
    request(`/assessments/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteAssessment: (id) => request(`/assessments/${id}`, { method: 'DELETE' }),

  // Live local checks
  runNmap: (assessmentId) => request(`/assessments/${assessmentId}/run/nmap`, { method: 'POST' }),
  runWhatWeb: (assessmentId) => request(`/assessments/${assessmentId}/run/whatweb`, { method: 'POST' }),
  runHttpCheck: (assessmentId) => request(`/assessments/${assessmentId}/run/http-check`, { method: 'POST' }),

  // Evidence uploads & manual logs
  uploadNmapXml: (assessmentId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/assessments/${assessmentId}/evidence/nmap`, { method: 'POST', body: fd })
  },
  uploadWhatWebJson: (assessmentId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/assessments/${assessmentId}/evidence/whatweb`, { method: 'POST', body: fd })
  },
  importRawHeaders: (assessmentId, raw_headers) =>
    request(`/assessments/${assessmentId}/evidence/http-headers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_headers }),
    }),
  addWiresharkObs: (assessmentId, payload) =>
    request(`/assessments/${assessmentId}/evidence/wireshark`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  importWiresharkJson: (assessmentId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/assessments/${assessmentId}/evidence/wireshark/import`, { method: 'POST', body: fd })
  },
  deleteWiresharkObs: (assessmentId, obsId) =>
    request(`/assessments/${assessmentId}/evidence/wireshark/${obsId}`, { method: 'DELETE' }),

  // Reports
  listReports: () => request('/reports'),
  generateReport: (assessmentId) => request(`/assessments/${assessmentId}/report`, { method: 'POST' }),
  downloadReportUrl: (reportId) => `${API_BASE}/reports/${reportId}/download`,
  deleteReport: (reportId) => request(`/reports/${reportId}`, { method: 'DELETE' }),
}
