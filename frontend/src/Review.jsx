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

function Findings({ data, focus, setFocus }) {
  const [evidence, setEvidence] = useState([])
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
      setEvidence(result.assessments || [])
    } catch (error) { setEvidenceError(error.message) }
    finally { setChecking(false) }
  }
  const groups = [
    { title: 'Confirmed', tone: 'green', icon: CircleCheck, rows: data.confirmed_requirements },
    { title: 'Unclear', tone: 'amber', icon: CircleHelp, rows: data.unclear_requirements },
    { title: 'Missing', tone: 'red', icon: Search, rows: data.missing_information },
  ]
  const notes = data.validation?.warnings || []
  return <div className="findings">
    <section className="group">
      <div className="result-head">
        <h3>Evidence quality review</h3>
        <button className="secondary" disabled={checking} onClick={runEvidenceReview}>
          {checking ? 'Checking…' : 'Classify evidence'}
        </button>
      </div>
      <p className="muted">AI classifications are advisory. Source quotes are checked separately; review every result.</p>
      {evidenceError && <p className="notice error">{evidenceError}</p>}
      {evidence.map((item, index) => <div className="finding" key={index}>
        <strong>{item.classification.replaceAll('_', ' ')}</strong>
        <p>{item.claim}</p>
        {item.evidence_quote && <blockquote>{item.evidence_quote}</blockquote>}
        <small>{item.evidence_valid ? 'Source quote verified' : 'No verifiable source quote'}</small>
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
        <label htmlFor={item.id}>Question {i + 1}<span className="priority">{item.priority}</span></label>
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
  const items = data.confirmed_requirements.filter(row =>
    row.evidence_valid && ['deliverable', 'functional'].includes(row.category))
  return <>
    <div className="result-head"><h2>Delivery checklist</h2><span>{completed.length} of {items.length} done</span></div>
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
  const [proposals, setProposals] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [editId, setEditId] = useState(null)
  const [editText, setEditText] = useState('')

  async function refresh() {
    if (project.id) setProposals(await listProposals(project.id))
  }
  useEffect(() => {
    let active = true
    if (project.id) listProposals(project.id).then(rows => {
      if (active) setProposals(rows)
    }).catch(err => setError(err.message))
    return () => { active = false }
  }, [project.id])

  async function submit(event) {
    event.preventDefault()
    if (!project.id || !reply.trim()) return
    setBusy(true); setError('')
    try {
      await submitClientReply(project.id, reply.trim())
      setReply('')
      await refresh()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  async function decide(proposal, decision) {
    setBusy(true); setError('')
    try {
      let edited = null
      if (decision === 'edit') {
        try { edited = JSON.parse(editText) }
        catch { throw new Error('Edited brief must be valid JSON.') }
        if (!edited || Array.isArray(edited) || typeof edited !== 'object')
          throw new Error('Edited brief must be a JSON object.')
      }
      const decisionResult = await decideClientProposal(project.id, proposal.id, decision, edited,
        decision === 'edit' ? 'Human-reviewed edited proposal' : 'Human reviewer decision')
      if (decisionResult.brief_updated && decisionResult.brief) {
        patch({
          draft: decisionResult.brief.draft ?? project.draft,
          completed: decisionResult.brief.completed ?? project.completed,
          questions: decisionResult.brief.questions ?? project.questions,
        }, false)
      }
      setEditId(null); setEditText('')
      await refresh()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  if (!project.id) return <p className="muted">Save this analysis to the server before reviewing client replies. Saved analyses can accept replies and retain decisions.</p>
  return <section className="client-replies">
    <h2>Client reply review</h2>
    <p className="muted">Submit a client response. AI will prepare a proposal; it will not change the active brief until you approve it.</p>
    <form onSubmit={submit}>
      <label htmlFor="client-reply">Client's reply</label>
      <textarea id="client-reply" rows={4} value={reply} onChange={event => setReply(event.target.value)}
        placeholder="Paste the client's feedback or requested changes…" />
      <button className="primary" type="submit" disabled={busy || reply.trim().length < 2}>
        {busy ? 'Working…' : 'Interpret reply'}
      </button>
    </form>
    {error && <p className="notice error" role="alert">{error}</p>}
    <h3>Saved proposals</h3>
    {!proposals.length && <p className="muted">No client replies have been submitted yet.</p>}
    {proposals.map(proposal => <article className="finding" key={proposal.id}>
      <div className="flex items-center justify-between gap-2">
        <strong>Proposal · {proposal.status}</strong>
        <span className="priority">v{proposal.id.slice(0, 8)}</span>
      </div>
      <p>{(proposal.changes || []).length} suggested change(s)</p>
      <pre className="proposal-json">{JSON.stringify(proposal.changes, null, 2)}</pre>
      {proposal.status === 'pending' && <>
        <div className="actions">
          <button className="secondary" disabled={busy} onClick={() => decide(proposal, 'accept')}>Accept</button>
          <button className="secondary" disabled={busy} onClick={() => decide(proposal, 'reject')}>Reject</button>
          <button className="secondary" disabled={busy} onClick={() => {
            setEditId(proposal.id)
            setEditText(JSON.stringify(proposal.proposed_brief, null, 2))
          }}>Edit before accepting</button>
        </div>
        {editId === proposal.id && <>
          <label>Edited proposed brief (JSON)</label>
          <textarea rows={10} value={editText} onChange={event => setEditText(event.target.value)} />
          <button className="primary" disabled={busy} onClick={() => decide(proposal, 'edit')}>Save edited brief</button>
        </>}
      </>}
      {proposal.decision_note && <p className="muted">Decision note: {proposal.decision_note}</p>}
    </article>)}
  </section>
}

const tabs = [
  ['Analysis', ScanSearch], ['Brief', FileText], ['Questions', MessagesSquare], ['Checklist', ListChecks], ['Client replies', MessagesSquare],
]

export default function Review({ project, edit, start, patch }) {
  const [tab, setTab] = useState('Analysis')
  const [focus, setFocus] = useState(null)
  const { data, sample } = project
  return <main className="review">
    <div className="review-nav">
      <button className="plain" onClick={edit}><ArrowLeft size={17}/>Edit request</button>
      <button className="secondary" onClick={start}><Plus/>New brief</button>
    </div>
    <h1>Request review</h1>
    {sample && <div className="notice"><ClipboardCheck/>Saved Gemini example. Edit the request and select Analyze request for a live result.</div>}
    {data.metadata?.mock && <div className="notice error"><TriangleAlert/>Test mode. The server returned simulated results. Switch the backend to Gemini for a real analysis.</div>}
    <div className="review-layout">
      <Original source={data.original_request} focus={focus}/>
      <section className="panel results">
        <div className="tabs" role="group" aria-label="Review sections">
          {tabs.map(([label, Icon]) => <button key={label} aria-pressed={tab === label} onClick={() => {
            setTab(label)
            setFocus(null)
          }}><Icon size={17}/>{label}</button>)}
        </div>
        <div className="result-body">
          {tab === 'Analysis' && <Findings data={data} focus={focus} setFocus={setFocus}/>}
          {tab === 'Brief' && <Draft project={project} patch={patch}/>}
          {tab === 'Questions' && <Questions project={project} patch={patch}/>}
          {tab === 'Checklist' && <Checklist project={project} patch={patch}/>}
          {tab === 'Client replies' && <ClientReplies project={project} patch={patch} />}
        </div>
      </section>
    </div>
  </main>
}
