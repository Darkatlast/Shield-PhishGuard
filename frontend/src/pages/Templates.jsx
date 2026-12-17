import { useState } from 'react'
import { api } from '../api.js'
import { useApi } from '../hooks.js'

const EMPTY = { name: '', sender_name: '', sender_email: '', subject: '', body_html: '<p>Hi {{FirstName}},</p>\n<p><a href="{{URL}}">Click here</a></p>\n{{Tracker}}', landing_form: false }

export default function Templates() {
  const { data, reload } = useApi('/templates')
  const [f, setF] = useState(EMPTY)
  const [editing, setEditing] = useState(null)
  const [err, setErr] = useState('')
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const save = async (e) => {
    e.preventDefault()
    try {
      await api(editing ? `/templates/${editing}` : '/templates', { method: editing ? 'PUT' : 'POST', body: f })
      setF(EMPTY); setEditing(null); setErr(''); reload()
    } catch (x) { setErr(x.message) }
  }
  return (
    <>
      <h2>{editing ? 'Edit template' : 'New template'}</h2>
      <form className="col" onSubmit={save}>
        <div className="row">
          <input placeholder="Template name" value={f.name} onChange={set('name')} required />
          <input placeholder="Sender name" value={f.sender_name} onChange={set('sender_name')} required />
          <input placeholder="Sender email" value={f.sender_email} onChange={set('sender_email')} required />
        </div>
        <input placeholder="Subject" value={f.subject} onChange={set('subject')} required />
        <textarea rows="8" value={f.body_html} onChange={set('body_html')} required />
        <p className="muted">Placeholders: {'{{FirstName}} {{LastName}} {{Email}} {{URL}} {{Tracker}}'}. The tracking pixel is added automatically if omitted.</p>
        <label className="check"><input type="checkbox" checked={f.landing_form} onChange={set('landing_form')} /> Show a fake sign-in page after the click (typed values are never stored)</label>
        {err && <p className="err">{err}</p>}
        <div className="row"><button>{editing ? 'Save' : 'Create'}</button>{editing && <button type="button" onClick={() => { setEditing(null); setF(EMPTY) }}>Cancel</button>}</div>
      </form>
      <h2>Templates</h2>
      <table>
        <tbody>
          {data?.map((t) => (
            <tr key={t.id}>
              <td><b>{t.name}</b><div className="muted">{t.subject}</div></td><td>{t.sender_name} &lt;{t.sender_email}&gt;</td>
              <td className="actions">
                <button onClick={() => { setEditing(t.id); setF(t) }}>Edit</button>
                <button className="danger" onClick={async () => { try { await api(`/templates/${t.id}`, { method: 'DELETE' }); reload() } catch (x) { setErr(x.message) } }}>Delete</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
