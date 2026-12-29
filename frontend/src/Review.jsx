import React, { useEffect, useRef, useState } from 'react'
import { listProposals, submitClientReply, decideClientProposal, assessEvidence } from './engine'
import {
  ArrowLeft, Check, CircleCheck, CircleHelp, ClipboardCheck, Copy, Download,
  FileText, ListChecks, MessagesSquare, Plus, ScanSearch, Search, TriangleAlert,
} from 'lucide-react'

function CopyButton({ text, label }) {
  const [status, setStatus] = useState('')
  useEffect(() => {
    if (!status) return
    const timer = setTimeout(() => setStatus(''), 3000)
    return () => clearTimeout(timer)
  }, [status])
  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setStatus('Copied')
    } catch {
      setStatus('Copy manually')
    }
  }
  return <button className="secondary" disabled={!text.trim()} onClick={copy} aria-live="polite">
    {status === 'Copied' ? <Check/> : <Copy/>}{status || label}
  </button>
}

function Original({ source, focus }) {
  const selected = useRef(null)
  useEffect(() => {
    if (focus) selected.current?.scrollIntoView({ block: 'nearest' })
  }, [focus])
  const chars = Array.from(source) // Python evidence offsets count Unicode code points.
  const start = focus?.evidence_start
  const end = focus?.evidence_end
  return <aside className="panel original">
    <h2><FileText size={18}/>Original request</h2>
    <div className="source">
      {Number.isInteger(start) && Number.isInteger(end)
        ? <>{chars.slice(0, start).join('')}<mark ref={selected}>{chars.slice(start, end).join('')}</mark>{chars.slice(end).join('')}</>
        : source}
    </div>
  </aside>
}

function hasConflictingSource(data, row) {
  return data.contradictions.some(conflict => conflict.statements.some(statement =>
    statement.evidence_valid && Number.isInteger(row.evidence_start) && Number.isInteger(row.evidence_end) &&
    row.evidence_start < statement.evidence_end && statement.evidence_start < row.evidence_end
  ))
}

function Findings({ project, patch, focus, setFocus }) {
  const { data, evidenceReviews } = project
  const [previewEvidence, setPreviewEvidence] = useState([])
  const evidence = project.sample ? previewEvidence : Object.values(evidenceReviews)
  function updateEvidence(item, fields) {
    const next = { ...item, ...fields }
    if (project.sample) {
      setPreviewEvidence(rows => rows.map(row => row.claim === item.claim ? next : row))
    } else {
      patch({ evidenceReviews: { ...evidenceReviews, [item.claim]: next } })
    }
  }
  const [checking, setChecking] = useState(false)
  const [evidenceError, setEvidenceError] = useState('')
  async function runEvidenceReview() {
    const claims = [
      ...data.confirmed_requirements.map(item => item.description),
      ...data.unclear_requirements.map(item => item.description),
      ...data.unverified_requirements.map(item => item.description),
    ].filter(Boolean).slice(0, 100)
    if (!claims.length) return
    setChecking(true); setEvidenceError('')
    try {
      const result = await assessEvidence(data.original_request, claims)
      const rows = result.assessments || []
      if (project.sample) setPreviewEvidence(rows)
      else patch({ evidenceReviews: Object.fromEntries(rows.map(row => {
        const saved = Object.hasOwn(evidenceReviews, row.claim) ? evidenceReviews[row.claim] : null
        return [row.claim, { ...row, decision: saved?.decision, reviewedText: saved?.reviewedText }]
      })) })
    } catch (error) { setEvidenceError(error.message) }
    finally { setChecking(false) }
  }
  const groups = [
    { title: 'Confirmed', tone: 'green', icon: CircleCheck, rows: data.confirmed_requirements.filter(row => !hasConflictingSource(data, row)) },
    { title: 'Unclear', tone: 'amber', icon: CircleHelp, rows: [...data.unclear_requirements, ...data.confirmed_requirements
      .filter(row => hasConflictingSource(data, row))
      .map(row => ({ ...row, clarification_needed: 'Resolve the conflicting instructions with the client.' }))] },
    { title: 'Missing', tone: 'red', icon: Search, rows: data.missing_information },
  ]
  const notes = data.validation?.warnings || []
  return <div className="findings">
    <section className="group">
      <div className="result-head">
        <h3>Evidence quality review</h3>
        <button className="secondary" disabled={checking || project.saving} onClick={runEvidenceReview}>
          {checking ? 'Checking…' : 'Classify evidence'}
        </button>
      </div>
      <p className="muted">Compare the explanation with the source. Save the project to keep your review decisions. These decisions do not rewrite the brief.</p>
      {evidenceError && <p className="notice error">{evidenceError}</p>}
      {evidence.map((item, index) => <div className="finding" key={index}>
        <strong>{item.classification.replaceAll('_', ' ')}</strong>
        <p>{item.claim}</p>
        {item.evidence_quote && <blockquote>{item.evidence_quote}</blockquote>}
        {item.explanation && <p>{item.explanation}</p>}
        <small>{item.evidence_valid ? 'Source quote verified' : 'No verifiable source quote'}</small>
        <div className="review-controls">
          <label>Review decision for {item.claim}
            <select value={item.decision || 'pending'} onChange={event =>
              updateEvidence(item, { decision: event.target.value })}>
              <option value="pending">Needs review</option>
              <option value="accepted">Accept</option>
              <option value="edited">Edit</option>
              <option value="rejected">Reject</option>
            </select>
          </label>
          {item.decision === 'edited' && <label>Reviewed wording
            <textarea rows={2} value={item.reviewedText ?? item.claim}
              onChange={event => updateEvidence(item, { reviewedText: event.target.value })}/>
          </label>}
        </div>
      </div>)}
    </section>
    {groups.map(({title, tone, icon: Icon, rows}) => <section key={title} className={'group ' + tone}>
      <h3><Icon size={19}/>{title} <b>{rows.length}</b></h3>
      {!rows.length && <p className="muted">No items identified.</p>}
      {rows.map(row => <div key={row.id} className="finding">
        {row.priority && <span className="priority">{row.priority}</span>}
        <h4>{row.description || row.topic}</h4>
        {(row.clarification_needed || row.why_it_matters) && <p>{row.clarification_needed || row.why_it_matters}</p>}
        {row.evidence_valid && <button className="evidence" aria-pressed={row === focus}
          onClick={() => setFocus(row === focus ? null : row)}>
          <ScanSearch size={16}/>“{row.evidence}”
        </button>}
      </div>)}
    </section>)}
    {!!data.contradictions.length && <section className="group red">
      <h3><TriangleAlert size={18}/>Conflicts to check</h3>
      {data.contradictions.map(conflict => <div className="finding" key={conflict.id}>
        <h4>{conflict.explanation}</h4>
        {conflict.statements.filter(item => item.evidence_valid).map((item, i) =>
          <button key={i} className="evidence" aria-pressed={item === focus} onClick={() => setFocus(item)}>
            <ScanSearch size={16}/>“{item.quote}”
          </button>)}
        <p>{conflict.clarification_required}</p>
      </div>)}
    </section>}
    {!!data.risks.length && <details>
      <summary>Project risks ({data.risks.length})</summary>
      {data.risks.map(row => <div key={row.id} className="finding">
        <span className="priority">{row.priority}</span><h4>{row.description}</h4><p>{row.priority_reason}</p>
      </div>)}
    </details>}
    {!!(notes.length || data.unverified_requirements.length) && <details>
      <summary>Verification notes ({notes.length + data.unverified_requirements.length})</summary>
      {data.unverified_requirements.map(item => <p key={item.id}>Unverified — {item.description}</p>)}
      {notes.map((note, i) => <p key={i}>{note}</p>)}
    </details>}
  </div>
}

function Draft({ project, patch }) {
  function download() {
    const url = URL.createObjectURL(new Blob([project.draft], {type: 'text/plain;charset=utf-8'}))
    const link = document.createElement('a')
    link.href = url
    link.download = 'BriefReady-project-brief.txt'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <>
    <div className="result-head">
      <h2>Project brief</h2>
      <div className="actions">
        <CopyButton text={project.draft} label="Copy brief"/>
        <button disabled={!project.draft.trim()} className="secondary" onClick={download}><Download/>Download</button>
      </div>
    </div>
    <p className="muted">Edit this draft before sharing. Your changes apply to this document only.</p>
    <textarea className="draft" aria-label="Edit project brief" value={project.draft} onChange={e => patch({draft: e.target.value})}/>
  </>
}

function Questions({ project, patch }) {
  const { questions, data } = project
  const formatted = questions.map(text => text.trim()).filter(Boolean).map((q, i) => `${i + 1}. ${q}`).join('\n\n')
  return <>
    <div className="result-head">
      <h2>Client questions</h2><CopyButton text={formatted} label="Copy questions"/>
    </div>
    <p className="muted">Edit these before sending. Clear a question to skip it when copying.</p>
    {questions.map((question, i) => {
      const item = data.clarification_questions[i]
      return <div className="question" key={item.id}>
        <label htmlFor={item.id}>Question {i + 1}<span className="priority">{item.priority}</span>
          <span className="priority">{project.questionStatuses[item.id] || 'open'}</span></label>
        <textarea id={item.id} rows={3} value={question} onChange={event =>
          patch({ questions: questions.map((value, j) => i === j ? event.target.value : value) })}/>
        {item.reason && <p>{item.reason}</p>}
      </div>
    })}
    {!questions.length && <p className="mt-5">The engine returned no questions for this request.</p>}
  </>
}

function Checklist({ project, patch }) {
  const { completed, data } = project
  const items = data.confirmed_requirements.filter(row => {
    const evidence = Object.hasOwn(project.evidenceReviews, row.description) && project.evidenceReviews[row.description]
    const heldForReview = evidence && (
      ['edited', 'rejected'].includes(evidence.decision) ||
      (evidence.classification !== 'directly_stated' && evidence.decision !== 'accepted')
    )
    return !heldForReview && !hasConflictingSource(data, row) &&
      row.evidence_valid && ['deliverable', 'functional'].includes(row.category)
  })
  return <>
    <div className="result-head"><h2>Delivery checklist</h2><span>{items.filter(item => completed.includes(item.id)).length} of {items.length} done</span></div>
    {data.contradictions.length > 0 && <p className="muted">Items with conflicting source statements are held back for clarification.</p>}
    {!items.length && <p className="muted">The engine found no confirmed deliverables or features to check off.</p>}
    {['deliverable', 'functional'].map(type => {
      const rows = items.filter(item => item.category === type)
      if (!rows.length) return null
      return <section className="checklist" key={type}>
        <h3>{type === 'deliverable' ? 'Confirmed deliverables' : 'Confirmed features'}</h3>
        {rows.map(row => <label key={row.id}>
          <input type="checkbox" checked={completed.includes(row.id)}
            onChange={e => patch({ completed: e.target.checked
              ? [...completed, row.id] : completed.filter(id => row.id !== id) })}/>
          <span>{row.description}</span>
        </label>)}
      </section>
    })}
  </>
}


function ClientReplies({ project, patch }) {
  const [reply, setReply] = useState('')
  const [questionId, setQuestionId] = useState('')
  const [proposals, setProposals] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [review, setReview] = useState(null)
  const blocked = busy || project.dirty || project.saving

  async function refresh() {
    setProposals(await listProposals(project.id))
  }
  useEffect(() => {
    let active = true
    if (project.id) listProposals(project.id).then(rows => {
      if (active) setProposals(rows)
    }).catch(err => { if (active) setError(err.message) })
    return () => { active = false }
  }, [project.id])

  async function submit(event) {
    event.preventDefault()
    if (blocked || reply.trim().length < 2) return
    setBusy(true)
    setError('')
    try {
      await submitClientReply(project.id, reply.trim(), questionId)
      setReply('')
      await refresh()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  async function decide(proposal, decision) {
    if (blocked) return
    setBusy(true)
    setError('')
    try {
      const edited = decision === 'edit' ? { draft: review.text } : null
      const result = await decideClientProposal(project.id, proposal.id, decision, edited, review?.status)
      if (result.brief_updated) {
        patch({
          draft: result.brief.draft,
          questionStatuses: result.brief.question_statuses || {},
          version: result.version,
          updatedAt: result.updated_at,
        }, false)
      }
      setReview(null)
      await refresh()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  if (!project.id) return <p className="muted">Save this project before reviewing client replies.</p>
  return <section className="client-replies">
    <h2>Client reply review</h2>
    <p className="muted">Compare the proposed wording with the current brief before approving it.</p>
    {(project.dirty || project.saving) && <p role="status">Save your changes before working with replies.</p>}
    <form onSubmit={submit} className="review-controls">
      <label>Question the client answered
        <select value={questionId} onChange={event => setQuestionId(event.target.value)}>
          <option value="">General reply</option>
          {project.data.clarification_questions.map((question, i) => project.questions[i]?.trim() &&
            <option key={question.id} value={question.id}>{project.questions[i]}</option>)}
        </select>
      </label>
      <label htmlFor="client-reply">Client’s reply</label>
      <textarea id="client-reply" rows={4} value={reply} onChange={event => setReply(event.target.value)}
        placeholder="Paste the client's reply…" maxLength={10000} />
      <button className="primary" type="submit" disabled={blocked || reply.trim().length < 2}>
        {busy ? 'Working…' : 'Interpret reply'}
      </button>
    </form>
    {error && <p className="notice error" role="alert">{error}</p>}
    <h3>Saved proposals</h3>
    {!proposals.length && <p className="muted">No client replies have been submitted yet.</p>}
    {proposals.map(proposal => {
      const selected = review?.id === proposal.id
      const stale = proposal.base_version !== project.version
      const pending = proposal.status === 'pending'
      return <article className="finding" key={proposal.id}>
        <strong>Proposal · {proposal.status}</strong>
        {proposal.question_text && <p>Question: {proposal.question_text}</p>}
        {proposal.reply_text && <blockquote>{proposal.reply_text}</blockquote>}
        {proposal.changes.map((change, index) => <div key={index} className="reply-change">
          <strong>{String(change.section || 'Suggested change')}</strong>
          {change.current_value != null && <p>Before: {String(change.current_value)}</p>}
          {change.proposed_value != null && <p>After: {String(change.proposed_value)}</p>}
          {change.rationale && <p>{String(change.rationale)}</p>}
        </div>)}
        {pending && stale && <p role="status">The brief changed since this proposal was created. Reject it and interpret the reply again.</p>}
        {pending && <div className="actions">
          <button className="secondary" disabled={blocked || stale} onClick={() =>
            setReview({ id: proposal.id, text: proposal.proposed_brief.draft || project.draft, status: 'open' })
          }>Compare and review</button>
          <button className="secondary" disabled={blocked} onClick={() => decide(proposal, 'reject')}>Reject</button>
        </div>}
        {pending && selected && !stale && <div className="review-controls">
          <div className="brief-comparison">
            <label>Current brief<textarea readOnly rows={8} value={project.draft}/></label>
            <label>Proposed brief<textarea rows={8} value={review.text} onChange={event =>
              setReview({ ...review, text: event.target.value })}/></label>
          </div>
          {proposal.question_id && <label>Question status after approval
            <select value={review.status} onChange={event => setReview({ ...review, status: event.target.value })}>
              <option value="open">Open</option>
              <option value="partial">Partly answered</option>
              <option value="resolved">Resolved</option>
            </select>
          </label>}
          <button className="primary" disabled={blocked || !review.text.trim()} onClick={() =>
            decide(proposal, review.text === proposal.proposed_brief.draft ? 'accept' : 'edit')
          }>Approve brief</button>
        </div>}
      </article>
    })}
  </section>
}

const tabs = [
  ['Analysis', ScanSearch], ['Brief', FileText], ['Questions', MessagesSquare], ['Checklist', ListChecks], ['Client replies', MessagesSquare],
]

export default function Review({ project, edit, start, patch, save }) {
  const [tab, setTab] = useState('Analysis')
  const [focus, setFocus] = useState(null)
  const { data, sample } = project
  return <main className="review">
    <div className="review-nav">
      <button className="plain" onClick={edit}><ArrowLeft size={17}/>Edit request</button>
      <button className="secondary" onClick={start}><Plus/>New brief</button>
    </div>
    <h1>Request review</h1>
    {!sample && <section className="project-save panel" aria-label="Project settings">
      <label>Project name
        <input maxLength={160} value={project.name} disabled={project.saving}
          onChange={event => patch({ name: event.target.value })}/>
      </label>
      <label>Project status
        <select value={project.status} disabled={project.saving}
          onChange={event => patch({ status: event.target.value })}>
          <option>Draft</option><option>Waiting for client</option><option>Ready for review</option>
        </select>
      </label>
      <button className="primary" onClick={save} disabled={project.saving || !project.dirty}>
        {project.saving ? 'Saving…' : project.id ? 'Save changes' : 'Save project'}
      </button>
      <span role="status">{project.dirty ? 'Unsaved changes' : 'Saved'}</span>
      {project.saveError && <p className="notice error" role="alert">{project.saveError}</p>}
    </section>}
    {sample && <div className="notice"><ClipboardCheck/>Saved Gemini example. Edit the request and select Analyze request for a live result.</div>}
    {data.metadata?.mock && <div className="notice error"><TriangleAlert/>Test mode. The server returned simulated results. Configure the backend with a live provider such as Groq.</div>}
    <div className="review-layout">
      <Original source={data.original_request} focus={focus}/>
      <section className="panel results">
        <div className="tabs" role="group" aria-label="Review sections">
          {tabs.map(([label, Icon]) => <button key={label} aria-pressed={tab === label} onClick={() => {
            setTab(label)
            setFocus(null)
          }}><Icon size={17}/>{label}</button>)}
        </div>
        <fieldset className="result-body" disabled={project.saving}>
          {tab === 'Analysis' && <Findings project={project} patch={patch} focus={focus} setFocus={setFocus}/>}
          {tab === 'Brief' && <Draft project={project} patch={patch}/>}
          {tab === 'Questions' && <Questions project={project} patch={patch}/>}
          {tab === 'Checklist' && <Checklist project={project} patch={patch}/>}
          {tab === 'Client replies' && <ClientReplies project={project} patch={patch} />}
        </fieldset>
      </section>
    </div>
  </main>
}
