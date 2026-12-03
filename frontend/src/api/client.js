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
  corridorOverview: () => request('/corridor/overview'),
  simulateCorridor: (payload) =>
    request('/corridor/simulate', { method: 'POST', body: JSON.stringify(payload) }),
  causalDid: (payload) =>
    request('/causal/did', { method: 'POST', body: JSON.stringify(payload) }),
  getHarmonizer: () => request('/harmonizer'),
  addHarmonizerRecord: (payload) =>
    request('/harmonizer/records', { method: 'POST', body: JSON.stringify(payload) }),
  getValidation: () => request('/validation'),
  pdfUrl: ({ alignmentId, climateScenario, mitigations }) => {
    const params = new URLSearchParams({
      alignment_id: alignmentId,
      climate_scenario: climateScenario,
      permeable_shoulders: String(Boolean(mitigations.permeable_shoulders)),
      drainage_viaducts: String(Boolean(mitigations.drainage_viaducts)),
      green_buffers: String(Boolean(mitigations.green_buffers)),
    })
    return `${API_BASE}/report/pdf?${params.toString()}`
  },
}
