import { useState } from 'react'
import { api } from '../api.js'
import { useApi } from '../hooks.js'

export default function Targets() {
  const groups = useApi('/groups')
  const targets = useApi('/targets')
  const [name, setName] = useState('')
  const [file, setFile] = useState(null)
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState('')
  const reloadAll = () => { groups.reload(); targets.reload() }
  const submit = async (e) => {
    e.preventDefault()
    setErr(''); setMsg(null)
    const form = new FormData()
    form.append('file', file)
    try {
      setMsg(await api(`/groups/import?name=${encodeURIComponent(name)}`, { method: 'POST', form }))
      reloadAll()
    } catch (x) { setErr(x.message) }
  }
  return (
    <>
      <h2>Import employees</h2>
      <form className="row" onSubmit={submit}>
        <input placeholder="Group name" value={name} onChange={(e) => setName(e.target.value)} required />
        <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files[0])} required />
        <button>Import CSV</button>
      </form>
      <p className="muted">Columns: <code>email,first_name,last_name,department</code>. Only addresses on the configured allowed domains are accepted.</p>
      {err && <p className="err">{err}</p>}
      {msg && (
        <div className="card">
          Added {msg.added}. Rejected {msg.rejected.length}.
          {msg.rejected.map((r, i) => <div key={i} className="err">{r.email || '(blank)'}: {r.reason}</div>)}
        </div>
      )}
      <h2>Groups</h2>
      <table>
        <tbody>
          {groups.data?.map((g) => (
            <tr key={g.id}><td>{g.name}</td><td>{g.size} members</td>
              <td className="actions"><button className="danger" onClick={async () => { try { await api(`/groups/${g.id}`, { method: 'DELETE' }); reloadAll() } catch (x) { setErr(x.message) } }}>Delete</button></td></tr>
          ))}
        </tbody>
      </table>
      <h2>Employees ({targets.data?.length ?? 0})</h2>
      <table>
        <thead><tr><th>Email</th><th>Name</th><th>Department</th><th></th></tr></thead>
        <tbody>
          {targets.data?.map((t) => (
            <tr key={t.id}><td>{t.email}</td><td>{t.first_name} {t.last_name}</td><td>{t.department}</td>
              <td className="actions"><button className="danger" onClick={() => api(`/targets/${t.id}`, { method: 'DELETE' }).then(reloadAll)}>Remove</button></td></tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
