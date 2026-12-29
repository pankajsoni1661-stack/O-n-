import React, { useState } from 'react'
import { authenticate } from './engine'

export default function Auth({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault()
    setBusy(true); setError('')
    try {
      const user = await authenticate(email, password, mode === 'register')
      onAuthenticated(user)
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  return <main className="home auth-page">
    <section className="composer auth-card">
      <h1>Welcome to <em>BriefReady</em></h1>
      <p className="muted">Sign in to securely access your saved project briefs.</p>
      <form onSubmit={submit} className="auth-form">
        <label htmlFor="auth-email">Email address</label>
        <input id="auth-email" type="email" autoComplete="email" required maxLength={254}
          value={email} onChange={e => setEmail(e.target.value)} />
        <label htmlFor="auth-password">Password</label>
        <input id="auth-password" type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
          required minLength={mode === 'register' ? 12 : 1} maxLength={128}
          value={password} onChange={e => setPassword(e.target.value)} />
        {mode === 'register' && <p className="muted">Use at least 12 characters. Choose a unique password.</p>}
        {error && <p className="notice error" role="alert">{error}</p>}
        <button className="primary" type="submit" disabled={busy}>{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}</button>
      </form>
      <p className="auth-switch">{mode === 'login' ? 'New to BriefReady?' : 'Already have an account?'}
        <button className="plain" onClick={() => {setMode(mode === 'login' ? 'register' : 'login');setError('')}}>
          {mode === 'login' ? 'Create account' : 'Sign in'}
        </button>
      </p>
    </section>
  </main>
}
