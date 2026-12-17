import { useState } from 'react'
import { api } from '../api.js'
import { useApi, fmt } from '../hooks.js'

function Detail({ id, onBack }) {
  const { data: c, reload } = useApi(`/campaigns/${id}`)
  if (!c) return <p>Loading…</p>
  const s = c.stats
  return (
    <>
      <button className="link" onClick={onBack}>← Back</button>
      <h2>{c.name} <span className="pill">{c.status}</span></h2>
      <p className="muted">Template: {c.template} · Group: {c.group} · Launched: {fmt(c.launched_at)} {c.authorised_by && `by ${c.authorised_by}`}</p>
      <div className="stats">
        {['targets', 'sent', 'failed', 'opened', 'clicked', 'submitted', 'reported'].map((k) => (
          <div className="stat" key={k}><div className="num">{s[k]}</div><div className="muted">{k}</div></div>
        ))}
      </div>
      <button onClick={reload}>Refresh</button>
      <table>
        <thead><tr><th>Recipient</th><th>Send</th><th>Opened</th><th>Clicked</th><th>Submitted</th><th>Reported</th></tr></thead>
        <tbody>
          {c.results?.map((r) => (
            <tr key={r.email}>
              <td>{r.email}</td><td title={r.send_error}>{r.send_status}</td>
              <td>{fmt(r.opened_at)}</td><td>{fmt(r.clicked_at)}</td><td>{fmt(r.submitted_at)}</td><td>{fmt(r.reported_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

export default function Campaigns() {
  const camps = useApi('/campaigns')
  const tpls = useApi('/templates')
  const groups = useApi('/groups')
  const mods = useApi('/training')
  const [form, setForm] = useState({ name: '', template_id: '', group_id: '', training_module_id: '' })
  const [open, setOpen] = useState(null)
  const [err, setErr] = useState('')
  const [auth, setAuth] = useState({})

  if (open) return <Detail id={open} onBack={() => { setOpen(null); camps.reload() }} />

  const run = async (fn) => {
    setErr('')
    try { await fn(); camps.reload() } catch (e) { setErr(e.message) }
  }
  const create = (e) => {
    e.preventDefault()
    run(() => api('/campaigns', { method: 'POST', body: {
      name: form.name, template_id: +form.template_id, group_id: +form.group_id,
      training_module_id: form.training_module_id ? +form.training_module_id : null } }))
  }
  const Sel = ({ k, items, label, optional, text = 'name' }) => (
    <select value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} required={!optional}>
      <option value="">{label}</option>
      {items?.map((i) => <option key={i.id} value={i.id}>{i[text]}</option>)}
    </select>
  )
  return (
    <>
      <h2>New campaign</h2>
      <form className="row" onSubmit={create}>
        <input placeholder="Campaign name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        <Sel k="template_id" items={tpls.data} label="Template…" />
        <Sel k="group_id" items={groups.data} label="Target group…" />
        <Sel k="training_module_id" items={mods.data} label="Training (default)" optional text="title" />
        <button>Create draft</button>
      </form>
      {err && <p className="err">{err}</p>}
      <h2>Campaigns</h2>
      <table>
        <thead><tr><th>Name</th><th>Status</th><th>Sent</th><th>Clicked</th><th>Submitted</th><th></th></tr></thead>
        <tbody>
          {camps.data?.map((c) => (
            <tr key={c.id}>
              <td><button className="link" onClick={() => setOpen(c.id)}>{c.name}</button></td>
              <td><span className="pill">{c.status}</span></td>
              <td>{c.stats.sent}/{c.stats.targets}</td><td>{c.stats.clicked}</td><td>{c.stats.submitted}</td>
              <td className="actions">
                {c.status === 'draft' && (
                  <>
                    <label className="check"><input type="checkbox" checked={!!auth[c.id]} onChange={(e) => setAuth({ ...auth, [c.id]: e.target.checked })} /> I have written authorisation</label>
                    <button disabled={!auth[c.id]} onClick={() => run(() => api(`/campaigns/${c.id}/launch`, { method: 'POST', body: { authorised: true } }))}>Launch</button>
                  </>
                )}
                <button className="danger" onClick={() => confirm(`Delete "${c.name}"?`) && run(() => api(`/campaigns/${c.id}`, { method: 'DELETE' }))}>Delete</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
