import { useApi, fmt } from '../hooks.js'

export default function Audit() {
  const { data } = useApi('/audit')
  return (
    <>
      <h2>Audit log</h2>
      <table>
        <thead><tr><th>When</th><th>Who</th><th>Action</th><th>Detail</th></tr></thead>
        <tbody>{data?.map((a) => <tr key={a.id}><td>{fmt(a.created_at)}</td><td>{a.actor}</td><td>{a.action}</td><td>{a.detail}</td></tr>)}</tbody>
      </table>
    </>
  )
}
