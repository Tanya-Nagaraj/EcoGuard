const API_BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    const errText = await res.text()
    let message = `API Error (${res.status})`
    try {
      const parsed = JSON.parse(errText)
      message = parsed.detail || message
    } catch {
      if (errText) message = errText
    }
    throw new Error(message)
  }
  return res.json()
}

export const api = {
  health: () => request('/health'),
  dashboard: () => request('/dashboard'),
  listProjects: () => request('/projects'),
  getProject: (id) => request(`/projects/${id}`),
  createProject: (payload) =>
    request('/projects', { method: 'POST', body: JSON.stringify(payload) }),
  compareRoutes: (id, payload) =>
    request(`/projects/${id}/routes/compare`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  simulateClimate: (id, scenario) =>
    request(`/projects/${id}/climate-simulate`, {
      method: 'POST',
      body: JSON.stringify({ scenario }),
    }),
  askAssistant: (id, question) =>
    request(`/projects/${id}/assistant`, {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),
  getSettings: () => request('/settings'),
  updateSettings: (payload) =>
    request('/settings', { method: 'POST', body: JSON.stringify(payload) }),
  pdfUrl: (id) => `${API_BASE}/projects/${id}/report/pdf`,
}
