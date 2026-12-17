import { useState } from 'react'
import { api } from '../api.js'
import { useApi, fmt } from '../hooks.js'

export default function Training() {
  const mods = useApi('/training')
  const asg = useApi('/training/assignments')
  const [f, setF] = useState({ title: '', content_html: '' })
  const [err, setErr] = useState('')
  const save = async (e) => {
    e.preventDefault()
    try { await api('/training', { method: 'POST', body: f }); setF({ title: '', content_html: '' }); mods.reload() } catch (x) { setErr(x.message) }
  }
  return (
    <>
      <h2>New training module</h2>
      <form className="col" onSubmit={save}>
        <input placeholder="Title" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} required />
        <textarea rows="6" placeholder="Content (HTML)" value={f.content_html} onChange={(e) => setF({ ...f, content_html: e.target.value })} required />
        {err && <p className="err">{err}</p>}
        <button>Create</button>
      </form>
      <h2>Modules</h2>
      <table><tbody>{mods.data?.map((m) => <tr key={m.id}><td>{m.title}</td></tr>)}</tbody></table>
      <h2>Assignments</h2>
      <table>
        <thead><tr><th>Employee</th><th>Module</th><th>Assigned</th><th>Completed</th></tr></thead>
        <tbody>{asg.data?.map((a) => <tr key={a.id}><td>{a.email}</td><td>{a.module}</td><td>{fmt(a.assigned_at)}</td><td>{fmt(a.completed_at)}</td></tr>)}</tbody>
      </table>
    </>
  )
}
