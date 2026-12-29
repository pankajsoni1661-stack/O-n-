
import React, { useRef, useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight, ArrowUpRight, CircleHelp, Clipboard, FileText, History,
  LayoutGrid, LoaderCircle, LockKeyhole, Monitor, Paperclip, PenLine,
  Smartphone, Sparkles, Trash2, X, CircleAlert,
} from 'lucide-react'
import '@fontsource-variable/dm-sans/wght.css'
import '@fontsource-variable/source-serif-4/wght-italic.css'
import './style.css'
import samples from './examples.json'
import {
  analyze,
  createProject,
  listProjects,
  saveProject,
  getToken,
  clearToken,
} from './engine'
import Auth from './Auth'
import { Plane, Notes } from './Artwork'
import Review from './Review'

const examples = [
  { icon: Monitor, title: 'Landing page', sample: samples[1], tone: 'blue' },
  { icon: Smartphone, title: 'Fitness app', sample: samples[0], tone: 'purple' },
  { icon: LayoutGrid, title: 'Web & mobile suite', sample: samples[2], tone: 'orange' },
]

// Generate a short, readable title for a project card.
function getProjectTitle(item) {
  const rawName =
    typeof item?.name === 'string' ? item.name.trim() : ''

  const originalRequest =
    typeof item?.data?.original_request === 'string'
      ? item.data.original_request.trim()
      : ''

  // Prefer the saved name, falling back to the original request.
  const source = (rawName || originalRequest)
    .split(/MOCK OUTPUT:/i)[0]
    .replace(/\s+/g, ' ')
    .trim()

  if (!source) return 'Untitled project'

  // Use the first sentence rather than displaying the entire request.
  const firstSentence = source.match(/^.*?[.!?](?:\s|$)/)?.[0]?.trim()
  const title = firstSentence || source

  return title.length > 85
    ? title.slice(0, 82).trimEnd() + '...'
    : title
}

// Identify old test-mode projects so they don't appear in My Projects.
function isMockProject(item) {
  const name = String(item?.name || '').trim()
  const request = String(item?.data?.original_request || '').trim()

  return (
    item?.data?.metadata?.mock === true ||
    /^MOCK OUTPUT\s*:/i.test(name) ||
    /^MOCK OUTPUT\s*:/i.test(request)
  )
}

function Dialog({ title, close, children }) {
  const ref = useRef(null)

  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog
      ref={ref}
      onCancel={close}
      aria-label={title}
      onClick={event => {
        if (event.target === ref.current) close()
      }}
    >
      <div className="dialog-body">
        <div className="flex items-center justify-between gap-3">
          <h2>{title}</h2>
          <button className="icon-btn" aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}

function Composer({ text, setText, openResult }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const input = useRef(null)
  const file = useRef(null)
  const pending = useRef(null)

  const cleaned = text.replace(/\r\n?/g, '\n').replaceAll('\0', '').trim()
  const length = Array.from(cleaned).length

  const selected = examples.find(
    example => example.sample.original_request === cleaned
  )

  useEffect(() => () => pending.current?.abort(), [])

  function update(value) {
    setText(value)
    setError('')
  }

  async function paste() {
    try {
      const clipboard = await navigator.clipboard.readText()
      if (!clipboard) throw new Error()

      const field = input.current
      const start = field.selectionStart

      update(
        text.slice(0, start) + clipboard + text.slice(field.selectionEnd)
      )

      field.focus()

      requestAnimationFrame(() =>
        field.setSelectionRange(
          start + clipboard.length,
          start + clipboard.length
        )
      )
    } catch {
      setError('Paste directly into the request box using Ctrl+V or ⌘V.')
      input.current.focus()
    }
  }

  async function upload(event) {
    const selectedFile = event.target.files[0]
    event.target.value = ''

    if (!selectedFile) return

    if (!/\.(txt|md)$/i.test(selectedFile.name) || selectedFile.size > 100000) {
      setError('Choose a .txt or .md file under 100 KB.')
      return
    }

    try {
      const contents = await selectedFile.text()

      if (!contents.trim()) throw new Error()

      update(contents)
      input.current.focus()
    } catch {
      setError('Couldn’t read that file. Paste the request directly instead.')
    }
  }

  async function submit(event) {
    event.preventDefault()

    if (pending.current) return

    if (
      length < 10 ||
      length > 20000 ||
      !/[\p{L}\p{N}]/u.test(cleaned)
    ) {
      setError(
        'Enter 10 to 20,000 characters, including at least one letter or number.'
      )
      input.current.focus()
      return
    }

    const controller = new AbortController()
    pending.current = controller

    setBusy(true)
    setError('')

    const timer = setTimeout(() => {
      controller.abort()
      setError('The request timed out. Please try again.')
    }, 120000)

    try {
      const data = await analyze(cleaned, controller.signal)

      if (!controller.signal.aborted) {
        openResult(data, false)
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err.message)
      }
    } finally {
      clearTimeout(timer)
      pending.current = null
      setBusy(false)
    }
  }

  return (
    <main className="home">
      <div className="intro">
        <Plane />
        <h1>
          Turn client requests into <em>clear briefs.</em>
        </h1>
        <p>
          Spot vague wording, find missing details, and draft an editable
          project brief.
        </p>
        <Notes />
      </div>

      <form onSubmit={submit} className="composer" aria-busy={busy}>
        <div className="composer-head">
          <label htmlFor="request">
            <FileText size={20} />
            Client request
          </label>

          <div className="flex items-center gap-1">
            {text && (
              <button
                type="button"
                disabled={busy}
                onClick={() => update('')}
                className="plain"
              >
                Clear
              </button>
            )}

            <input
              hidden
              type="file"
              ref={file}
              accept=".txt,.md"
              onChange={upload}
            />

            <button
              type="button"
              className="plain"
              disabled={busy}
              onClick={() => file.current.click()}
              title="Upload a .txt or .md file"
            >
              <Paperclip size={16} />
              Upload file
            </button>

            <span className="divider" />

            <button
              type="button"
              className="plain"
              disabled={busy}
              onClick={paste}
            >
              <Clipboard size={16} />
              Paste
            </button>
          </div>
        </div>

        <textarea
          id="request"
          ref={input}
          value={text}
          disabled={busy}
          onChange={event => update(event.target.value)}
          onKeyDown={event => {
            if (
              (event.ctrlKey || event.metaKey) &&
              event.key === 'Enter'
            ) {
              event.currentTarget.form.requestSubmit()
            }
          }}
          aria-describedby="count privacy"
          placeholder={'Paste a client email, chat message, or project description here…\n\nFor example, “We need a modern online store with user login and payments. Can you have it ready ASAP?”'}
        />

        <div className="composer-end">
          <span
            id="count"
            className={length > 20000 ? 'danger' : ''}
          >
            {length.toLocaleString('en-US')} / 20,000
          </span>

          <div className="actions">
            {selected && !busy && (
              <button
                className="preview"
                type="button"
                title="Open a saved Gemini response without contacting the server"
                onClick={() => openResult(selected.sample, true)}
              >
                Preview saved result
              </button>
            )}

            {busy && (
              <button
                type="button"
                className="plain"
                onClick={() => pending.current?.abort()}
              >
                Cancel
              </button>
            )}

            <button className="primary" type="submit" disabled={busy}>
              {busy ? (
                <>
                  <LoaderCircle className="animate-spin" />
                  Analyzing…
                </>
              ) : (
                <>
                  <Sparkles size={19} />
                  Analyze request
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </div>
        </div>
      </form>

      {error && (
        <div className="notice error" role="alert">
          <CircleAlert />
          {error}
        </div>
      )}

      <section className="examples" aria-label="Example requests">
        <h2>Try an example</h2>

        <div className="grid gap-3 sm:grid-cols-3">
          {examples.map(({ icon: Icon, title, sample, tone }) => (
            <button
              key={title}
              type="button"
              disabled={busy}
              className={'example ' + tone}
              aria-pressed={sample === selected?.sample}
              onClick={() => {
                update(sample.original_request)
                input.current.focus()
              }}
            >
              <span>
                <Icon size={20} />
              </span>
              {title}
              <ArrowUpRight size={17} />
            </button>
          ))}
        </div>
      </section>

      <p className="privacy" id="privacy">
        <LockKeyhole size={15} />
        Remove sensitive details before sending a request for AI analysis.
      </p>
    </main>
  )
}

function App() {
  const [text, setText] = useState('')
  const [authenticated, setAuthenticated] = useState(Boolean(getToken()))
  const [projects, setProjects] = useState([])
  const [active, setActive] = useState(null)
  const [modal, setModal] = useState('')
  const [view, setView] = useState('workspace')
  const [loadError, setLoadError] = useState('')
  const [loadingProjects, setLoadingProjects] = useState(false)
  const [reloadCount, setReloadCount] = useState(0)

  const project = active === null ? null : projects[active]

  // Load the logged-in user's saved projects from the backend.
  useEffect(() => {
    if (!authenticated) {
      setLoadError('')
      setLoadingProjects(false)
      setProjects([])
      setActive(null)
      return
    }

    let cancelled = false
    setLoadingProjects(true)
    setLoadError('')
    listProjects()
      .then(rows => {
        if (!cancelled && Array.isArray(rows)) {
          setProjects(
            previous => [...previous.filter(item => !item.id || item.dirty), ...rows
              .filter(row => !previous.some(item => item.id === row.id && item.dirty))
              .map(row => createProject(row.analysis, false, row))]
          )
        }
      })
      .catch(error => { if (!cancelled) setLoadError(error.message) })
      .finally(() => { if (!cancelled) setLoadingProjects(false) })

    return () => {
      cancelled = true
    }
  }, [authenticated, reloadCount])

  const hasUnsavedWork = projects.some(item => item.dirty || item.saving)
  useEffect(() => {
    if (!hasUnsavedWork) return
    function warnBeforeClose(event) {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', warnBeforeClose)
    return () => window.removeEventListener('beforeunload', warnBeforeClose)
  }, [hasUnsavedWork])

  function navigate(index) {
    setActive(index)
    setView('workspace')
    setModal('')
    window.scrollTo(0, 0)
  }

  function openResult(data, sample) {
    setProjects(previous => [createProject(data, sample), ...previous])
    navigate(0)
  }

  function editRequest() {
    if (project) setText(project.data.original_request)
    navigate(null)
  }

  function patch(fields, markDirty = true) {
    setProjects(previous => previous.map(item => {
      if (item.workspaceKey !== project?.workspaceKey) return item
      return {
        ...item,
        ...fields,
        dirty: item.dirty || (markDirty && !item.sample),
        editRevision: item.editRevision + Number(markDirty && !item.sample),
      }
    }))
  }

  async function saveWorkspace() {
    if (!project || project.sample || project.saving || !project.dirty) return
    const key = project.workspaceKey
    const replace = fields => setProjects(previous =>
      previous.map(item => item.workspaceKey === key ? { ...item, ...(typeof fields === "function" ? fields(item) : fields) } : item)
    )
    if (!project.name.trim()) {
      replace({ saveError: 'Enter a project name.' })
      return
    }
    replace({ saving: true, saveError: '' })
    try {
      const saved = await saveProject(project)
      replace(item => ({
        id: saved.id, version: saved.version, updatedAt: saved.updated_at,
        dirty: item.editRevision !== project.editRevision, saving: false,
      }))
    } catch (error) {
      replace({ saving: false, saveError: error.message })
    }
  }

  // Authentication screen.
  if (!authenticated) {
    return (
      <>
        <header className="mast">
          <div className="mast-inner">
            <div className="brand">
              <img src="/brief.svg" alt="" />
              BriefReady
            </div>
          </div>
        </header>

        <Auth onAuthenticated={() => setAuthenticated(true)} />
      </>
    )
  }

  // Only real, saved, non-test projects appear in My Projects.
  const savedProjects = projects
    .map((item, index) => ({ item, index }))
    .filter(({ item }) =>
      (Boolean(item.id) || item.dirty) &&
      !item.sample &&
      !isMockProject(item)
    )

  return (
    <>
      <header className="mast">
        <div className="mast-inner">
          <button className="brand" onClick={editRequest}>
            <img src="/brief.svg" alt="" />
            BriefReady
          </button>

          <nav>
            <button
              className={view === 'workspace' ? 'current' : ''}
              aria-current={view === 'workspace' ? 'page' : undefined}
              onClick={editRequest}
            >
              <PenLine size={17} />
              Workspace
            </button>

            <button
              className={view === 'projects' ? 'current' : ''}
              aria-current={view === 'projects' ? 'page' : undefined}
              onClick={() => {
                setView('projects')
                setActive(null)
                setModal('')
                window.scrollTo(0, 0)
              }}
            >
              <LayoutGrid size={17} />
              My Projects
            </button>

            <button
              onClick={() => setModal('Recent briefs')}
              aria-label="Recent briefs"
            >
              <History size={18} />
              <span>Recent briefs</span>
            </button>
          </nav>

          <div className="mast-actions">
            <button
              className="help"
              onClick={() => setModal('How it works')}
              aria-label="How it works"
            >
              <CircleHelp size={18} />
              <span>How it works</span>
            </button>

            <button
              className="plain"
              onClick={() => {
                if (projects.some(item => item.saving)) return
                if (hasUnsavedWork && !window.confirm('Sign out and discard unsaved project changes?')) return
                clearToken()
                setAuthenticated(false)
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      {loadError && <div className="notice error" role="alert">
        Could not load saved projects. {loadError}
        <button className="secondary" onClick={() => setReloadCount(count => count + 1)}>Retry</button>
      </div>}
      {/* My Projects page */}
      {view === 'projects' ? (
        <main className="home projects-page">
          <div className="intro">
            <h1>
              Your <em>projects.</em>
            </h1>

            <p>
              View and continue working on your saved client requests.
            </p>
          </div>

          <section className="projects-section">
            <div className="projects-heading">
              <h2>Saved projects ({savedProjects.length})</h2>
            </div>

            {loadingProjects ? <p role="status">Loading saved projects…</p> : savedProjects.length === 0 ? (
              <p className="empty-projects">
                No saved projects yet. Analyze a client request to get started.
              </p>
            ) : (
              <div className="projects-grid">
                {savedProjects.map(({ item, index }) => (
                  <button
                    key={item.workspaceKey}
                    type="button"
                    className="project-card"
                    onClick={() => navigate(index)}
                    title={getProjectTitle(item)}
                  >
                    <span className="project-icon">
                      <FileText size={22} />
                    </span>

                    <span className="project-name">
                      {getProjectTitle(item)}
                      <small>{item.status} · {item.dirty ? 'Unsaved changes' :
                        item.updatedAt ? new Date(item.updatedAt).toLocaleString() : 'New project'}</small>
                    </span>

                    <ArrowUpRight
                      size={18}
                      className="project-arrow"
                    />
                  </button>
                ))}
              </div>
            )}
          </section>
        </main>
      ) : project ? (
        // Existing project review screen.
        <Review
          key={project.workspaceKey}
          project={project}
          patch={patch}
          save={saveWorkspace}
          edit={editRequest}
          start={() => {
            setText('')
            navigate(null)
          }}
        />
      ) : (
        // Existing request composer.
        <Composer
          text={text}
          setText={setText}
          openResult={openResult}
        />
      )}

      {/* Dialogs */}
      {modal && (
        <Dialog
          title={modal}
          close={() => setModal('')}
        >
          {modal === 'How it works' ? (
            <div className="help-text">
              <h3>Start with the client’s words</h3>
              <p>
                Paste a message or upload a .txt or .md file.
                Analyze request sends the text to the connected AI service.
                Example requests also offer a saved Gemini result you can
                preview offline.
              </p>

              <h3>Check the findings</h3>
              <p>
                Select a confirmed or unclear item to see the source
                highlighted. Review the interpretation, then check the
                missing decisions and any conflicting instructions.
              </p>

              <h3>Prepare your response</h3>
              <p>
                Copy the questions for your client. Review the checklist,
                then save the project to keep your edits between sessions.
                Download the brief when you need a text copy.
              </p>
            </div>
          ) : (
            <>
              <p className="muted my-4">
                Recent briefs from your current workspace session.
              </p>

              {!projects.length && (
                <p>Your analyzed requests and previews will appear here.</p>
              )}

              {projects.map((item, index) => (
                <div className="recent" key={item.id || index}>
                  <button onClick={() => navigate(index)}>
                    <small>
                      {item.sample
                        ? 'Example'
                        : item.data.metadata?.mock
                          ? 'Test output'
                          : 'Analysis'}
                    </small>

                    <span className="line-clamp-2">
                      {item.data.original_request}
                    </span>
                  </button>

                  <button
                    className="icon-btn"
                    aria-label={'Remove brief ' + (index + 1)}
                    onClick={() => {
                      if (item.saving) return
                      if (item.dirty && !window.confirm('Remove this brief and discard unsaved changes?')) return
                      setProjects(previous => previous.filter((_, i) => i !== index))

                      if (index === active) {
                        setActive(null)
                        setText('')
                      } else if (active !== null && index < active) {
                        setActive(active - 1)
                      }
                    }}
                  >
                    <Trash2 size={17} />
                  </button>
                </div>
              ))}
            </>
          )}
        </Dialog>
      )}
    </>
  )
}

createRoot(document.getElementById('root')).render(<App />)
