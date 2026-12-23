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

export function createProject(data, sample) {
  return {
    data,
    sample,
    draft: buildDraft(data),
    completed: [],
    questions: data.clarification_questions.map(q => q.question),
  }
}
