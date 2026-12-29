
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

// Generate a clean project name using the original client request.
// Generate a short, clean title from the original client request.
function getProjectName(data) {
  const originalRequest =
    typeof data?.original_request === 'string'
      ? data.original_request.trim()
      : '';

  const cleanRequest = originalRequest
    .split(/MOCK OUTPUT:/i)[0]
    .replace(/\s+/g, ' ')
    .trim();

  if (!cleanRequest) return 'Untitled project';

  // Use only the first sentence as the project name.
  const firstSentence = cleanRequest.match(/^.*?[.!?](?:\s|$)/)?.[0]?.trim();
  const name = firstSentence || cleanRequest;

  return name.length > 90
    ? name.slice(0, 87).trimEnd() + '...'
    : name;
}

function validate(result, request) {
  const brief = result?.project_brief

  const lists = [
    'confirmed_requirements',
    'unclear_requirements',
    'unverified_requirements',
    'missing_information',
    'ambiguities',
    'risks',
    'contradictions',
    'clarification_questions',
  ]

  const validList = list =>
    Array.isArray(list) &&
    list.every(item => item && typeof item === 'object')

  const hasText = (items, key) =>
    items.every(item => typeof item[key] === 'string')

  if (
    !result ||
    !brief ||
    result.original_request !== request ||
    !lists.every(key => validList(result[key])) ||
    !Object.keys(sections).every(
      key =>
        validList(brief[key]) &&
        hasText(brief[key], 'text')
    ) ||
    !hasText(result.clarification_questions, 'question') ||
    !hasText(result.confirmed_requirements, 'description') ||
    !hasText(result.unclear_requirements, 'description') ||
    !hasText(result.missing_information, 'topic') ||
    !result.contradictions.every(
      row =>
        validList(row.statements) &&
        hasText(row.statements, 'quote')
    ) ||
    (
      result.validation?.warnings !== undefined &&
      !Array.isArray(result.validation.warnings)
    )
  ) {
    throw new Error(
      'The server returned an incomplete or mismatched analysis. Please retry.'
    )
  }

  return result
}

export async function analyze(request, signal) {
  let response

  try {
    response = await fetch(base + '/analyze', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        project_request: request,
      }),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') {
      throw error
    }

    throw new Error(
      'Could not connect to the backend. Check that the backend is running.'
    )
  }

  const payload = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = payload?.detail

    const errorMessage =
      typeof detail === 'string'
        ? detail
        : detail?.message ||
          `Analysis failed with HTTP ${response.status}.`

    throw new Error(errorMessage)
  }

  return validate(payload, request)
}

export function buildDraft(data) {
  const brief = data.project_brief
  const paragraphs = ['Project brief', brief.overview]

  for (const [key, label] of Object.entries(sections)) {
    if (!brief[key].length) continue

    const lines = brief[key].map(item => {
      const prefix =
        item.status === 'needs_client_approval'
          ? '[Proposed] '
          : ''

      return '• ' + prefix + item.text
    })

    paragraphs.push([label, ...lines].join('\n'))
  }

  return paragraphs.filter(Boolean).join('\n\n')
}

export function createProject(data, sample, saved = null) {
  const stored = saved?.brief || {};
  const source = saved?.analysis || data || {};

  return {
    id: saved?.id || null,
    workspaceKey: saved?.id || crypto.randomUUID(),

    name: saved?.name || getProjectName(source),
    version: saved?.version ?? null,
    updatedAt: saved?.updated_at ?? null,
    status: stored.status || 'Draft',
    questionStatuses: stored.question_statuses || {},
    evidenceReviews: stored.evidence_reviews || {},
    dirty: !saved && !sample,
    editRevision: 0,
    saving: false,
    saveError: '',

    data: source,
    sample: Boolean(sample),

    draft:
      typeof stored.draft === 'string'
        ? stored.draft
        : buildDraft(source),

    completed: Array.isArray(stored.completed)
      ? stored.completed
      : [],

    questions: Array.isArray(stored.questions)
      ? stored.questions
      : (source.clarification_questions || []).map(q => q.question),
  };
}

async function api(path, options = {}) {
  let response

  try {
    response = await fetch(base + path, {
      ...options,
      headers: {
        'Content-Type': 'application/json',

        ...(getToken()
          ? { Authorization: 'Bearer ' + getToken() }
          : {}),

        ...(options.headers || {}),
      },
    })
  } catch {
    throw new Error('Could not reach the BriefReady API.')
  }

  if (!response.ok) {
    const detail = await response.json().catch(() => ({}))

    throw new Error(
      typeof detail.detail === 'string'
        ? detail.detail
        : `BriefReady API error (${response.status}).`
    )
  }

  return response.status === 204
    ? null
    : response.json()
}

export async function listProjects() {
  return api('/api/v1/projects')
}

function workspaceBrief(project) {
  return {
    draft: project.draft,
    completed: project.completed,
    questions: project.questions,
    project_brief: project.data.project_brief,
    question_statuses: project.questionStatuses,
    evidence_reviews: project.evidenceReviews,
    status: project.status,
  }
}

export async function saveProject(project) {
  const brief = workspaceBrief(project)
  if (project.id) {
    const query = new URLSearchParams({ expected_version: project.version, name: project.name })
    const result = await api(
      `/api/v1/projects/${encodeURIComponent(project.id)}/brief?${query}`,
      { method: 'PUT', body: JSON.stringify(brief) },
    )
    return { ...result, id: project.id }
  }
  return api('/api/v1/projects', {
    method: 'POST',
    body: JSON.stringify({
      name: project.name,
      original_request: project.data.original_request,
      analysis: project.data,
      brief,
    }),
  })
}

export async function listProposals(projectId) {
  return api(
    `/api/v1/projects/${encodeURIComponent(projectId)}/proposals`
  )
}

export async function submitClientReply(projectId, replyText, questionId) {
  return api(
    `/api/v1/projects/${encodeURIComponent(projectId)}/replies`,
    {
      method: 'POST',
      body: JSON.stringify({
        reply_text: replyText,
        question_id: questionId || null,
      }),
    }
  )
}

export async function decideClientProposal(
  projectId,
  proposalId,
  decision,
  editedBrief = null,
  questionStatus = 'open'
) {
  return api(
    `/api/v1/projects/${encodeURIComponent(projectId)}/proposals/${encodeURIComponent(proposalId)}/decision`,
    {
      method: 'POST',
      body: JSON.stringify({
        decision,
        edited_brief: editedBrief,
        question_status: questionStatus,
      }),
    }
  )
}

export async function assessEvidence(originalRequest, claims) {
  return api('/api/v1/evidence/assess', {
    method: 'POST',
    body: JSON.stringify({
      original_request: originalRequest,
      claims,
    }),
  })
}

// Authentication helpers
const TOKEN_KEY = 'briefready_access_token'

export function getToken() {
  return window.sessionStorage.getItem(TOKEN_KEY)
}

export function clearToken() {
  window.sessionStorage.removeItem(TOKEN_KEY)
}

export async function authenticate(email, password, register = false) {
  const response = await fetch(
    base + (
      register
        ? '/api/v1/auth/register'
        : '/api/v1/auth/login'
    ),
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        email,
        password,
      }),
    }
  )

  const payload = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      payload.detail || 'Authentication failed.'
    )
  }

  if (!payload.access_token || !payload.user) {
    throw new Error(
      'The server returned an invalid authentication response.'
    )
  }

  window.sessionStorage.setItem(
    TOKEN_KEY,
    payload.access_token
  )

  return payload.user
}
