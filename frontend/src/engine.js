const base = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')

export const sections = {
  objectives: 'Objectives',
  deliverables: 'Deliverables',
  confirmed_functional: 'Features',
  confirmed_non_functional: 'Quality requirements',
  technical_constraints: 'Constraints, budget and deadlines',
  dependencies: 'Dependencies and responsibilities',
  unresolved: 'To be confirmed',
  risks_and_ambiguities: 'Risks and ambiguities',
  clarification_questions: 'Questions for the client',
  acceptance_criteria: 'Acceptance criteria',
}

function validate(result, request) {
  const brief = result?.project_brief
  const lists = ['confirmed_requirements', 'unclear_requirements', 'unverified_requirements',
    'missing_information', 'ambiguities', 'risks', 'contradictions', 'clarification_questions']
  const validList = list => Array.isArray(list) && list.every(item => item && typeof item === 'object')
  const hasText = (items, key) => items.every(item => typeof item[key] === 'string')
  if (!brief || result.original_request !== request ||
      !lists.every(key => validList(result[key])) ||
      !Object.keys(sections).every(key => validList(brief[key]) && hasText(brief[key], 'text')) ||
      !hasText(result.clarification_questions, 'question') ||
      !hasText(result.confirmed_requirements, 'description') ||
      !hasText(result.unclear_requirements, 'description') ||
      !hasText(result.missing_information, 'topic') ||
      !result.contradictions.every(row => validList(row.statements) && hasText(row.statements, 'quote')) ||
      (result.validation?.warnings && !Array.isArray(result.validation.warnings))) {
    throw new Error('The server returned an incomplete or mismatched analysis. Please retry.')
  }
  return result
}

export async function analyze(request, signal) {
  let response
  try {
    response = await fetch(base + '/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_request: request }),
      signal,
    })
  } catch {
    throw new Error('Couldn’t reach the analysis service. Check the connection or try a saved example below.')
  }
  if (!response.ok) {
    const messages = {
      422: 'Check the length and content of the request, then try again.',
      429: 'The analysis service is busy. Wait a minute and try again.',
      502: 'The AI service couldn’t finish this request. Try again shortly.',
      504: 'Analysis took too long. Try a shorter request.',
    }
    throw new Error(messages[response.status] || 'The analysis service is unavailable. Retry or preview an example below.')
  }
  return validate(await response.json().catch(() => null), request)
}

export function buildDraft(data) {
  const brief = data.project_brief
  const paragraphs = ['Project brief', brief.overview]
  for (const [key, label] of Object.entries(sections)) {
    if (!brief[key].length) continue
    const lines = brief[key].map(item => {
      const prefix = item.status === 'needs_client_approval' ? '[Proposed] ' : ''
      return '• ' + prefix + item.text
    })
    paragraphs.push([label, ...lines].join('\n'))
  }
  return paragraphs.filter(Boolean).join('\n\n')
}

export function createProject(data, sample, saved = null) {
  const stored = saved?.brief || {}
  const source = saved?.analysis || data
  return {
    id: saved?.id || null,
    data: source,
    sample: Boolean(sample),
    draft: typeof stored.draft === 'string' ? stored.draft : buildDraft(source),
    completed: Array.isArray(stored.completed) ? stored.completed : [],
    questions: Array.isArray(stored.questions) ? stored.questions : source.clarification_questions.map(q => q.question),
  }
}

async function api(path, options = {}) {
  let response
  try {
    response = await fetch(base + path, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(getToken() ? { Authorization: 'Bearer ' + getToken() } : {}), ...(options.headers || {}) },
    })
  } catch {
    throw new Error('Could not reach the BriefReady API.')
  }
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}))
    throw new Error(detail.detail || `BriefReady API error (${response.status}).`)
  }
  return response.status === 204 ? null : response.json()
}

export async function listProjects() {
  return api('/api/v1/projects')
}

export async function saveProject(data, project) {
  return api('/api/v1/projects', {
    method: 'POST',
    body: JSON.stringify({
      name: (data.project_overview || data.original_request.slice(0, 80) || 'Untitled project').slice(0, 160),
      original_request: data.original_request,
      analysis: data,
      brief: {
        draft: project.draft,
        completed: project.completed,
        questions: project.questions,
        project_brief: data.project_brief,
      },
    }),
  })
}

export async function updateProjectBrief(projectId, brief) {
  return api(`/api/v1/projects/${encodeURIComponent(projectId)}/brief?note=Saved%20workspace%20edits`, {
    method: 'PUT',
    body: JSON.stringify(brief),
  })
}


export async function listProposals(projectId) {
  return api(`/api/v1/projects/${encodeURIComponent(projectId)}/proposals`)
}

export async function submitClientReply(projectId, replyText) {
  return api(`/api/v1/projects/${encodeURIComponent(projectId)}/replies`, {
    method: 'POST',
    body: JSON.stringify({ reply_text: replyText }),
  })
}

export async function decideClientProposal(projectId, proposalId, decision, editedBrief = null, note = '') {
  return api(`/api/v1/projects/${encodeURIComponent(projectId)}/proposals/${encodeURIComponent(proposalId)}/decision`, {
    method: 'POST',
    body: JSON.stringify({ decision, edited_brief: editedBrief, note }),
  })
}

export async function assessEvidence(originalRequest, claims) {
  return api('/api/v1/evidence/assess', {
    method: 'POST',
    body: JSON.stringify({ original_request: originalRequest, claims }),
  })
}


// Authentication helpers used by the sign-in screen and authenticated API calls.
const TOKEN_KEY = 'briefready_access_token'

export function getToken() {
  return window.sessionStorage.getItem(TOKEN_KEY)
}

export function clearToken() {
  window.sessionStorage.removeItem(TOKEN_KEY)
}

export async function authenticate(email, password, register = false) {
  const response = await fetch(base + (register ? '/api/v1/auth/register' : '/api/v1/auth/login'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(payload.detail || 'Authentication failed.')
  if (!payload.access_token || !payload.user) throw new Error('The server returned an invalid authentication response.')
  window.sessionStorage.setItem(TOKEN_KEY, payload.access_token)
  return payload.user
}
