import { useState } from 'react'
import { getToken, setToken, login } from './api.js'
import Dashboard from './pages/Dashboard.jsx'
import Campaigns from './pages/Campaigns.jsx'
import Templates from './pages/Templates.jsx'
import Targets from './pages/Targets.jsx'
import Training from './pages/Training.jsx'
import Audit from './pages/Audit.jsx'

const TABS = { Dashboard, Campaigns, Templates, Targets, Training, Audit }

function Login({ onDone }) {
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [err, setErr] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    try {
      await login(u, p)
      onDone()
    } catch (x) {
      setErr(x.message)
    }
  }
  return (
    <form className="card login" onSubmit={submit}>
      <h1>Shield PhishGuard</h1>
      <p className="muted">Authorised internal security awareness testing only.</p>
      <input placeholder="Username" value={u} onChange={(e) => setU(e.target.value)} autoFocus />
      <input type="password" placeholder="Password" value={p} onChange={(e) => setP(e.target.value)} />
      {err && <p className="err">{err}</p>}
      <button>Sign in</button>
    </form>
  )
}

export default function App() {
  const [authed, setAuthed] = useState(!!getToken())
  const [tab, setTab] = useState('Dashboard')
  if (!authed) return <Login onDone={() => setAuthed(true)} />
  const Page = TABS[tab]
  return (
    <>
      <header>
        <b>Shield PhishGuard</b>
        <nav>
          {Object.keys(TABS).map((t) => (
            <button key={t} className={t === tab ? 'on' : ''} onClick={() => setTab(t)}>{t}</button>
          ))}
        </nav>
        <button className="link" onClick={() => { setToken(null); setAuthed(false) }}>Sign out</button>
      </header>
      <main><Page /></main>
    </>
  )
}
