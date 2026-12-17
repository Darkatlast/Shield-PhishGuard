import { useApi } from '../hooks.js'

const Stat = ({ label, value }) => (
  <div className="stat"><div className="num">{value}</div><div className="muted">{label}</div></div>
)

export default function Dashboard() {
  const { data: d, error } = useApi('/dashboard')
  if (error) return <p className="err">{error}</p>
  if (!d) return <p>Loading…</p>
  return (
    <>
      <h2>Overview</h2>
      <div className="stats">
        <Stat label="Campaigns" value={d.campaigns} />
        <Stat label="Emails sent" value={d.emails_sent} />
        <Stat label="Open rate" value={`${d.open_rate}%`} />
        <Stat label="Click rate" value={`${d.click_rate}%`} />
        <Stat label="Submit rate" value={`${d.submit_rate}%`} />
        <Stat label="Report rate" value={`${d.report_rate}%`} />
        <Stat label="Training done" value={`${d.training_completed}/${d.training_assigned}`} />
      </div>
      <h2>Per-user risk scores</h2>
      <table>
        <thead><tr><th>User</th><th>Department</th><th>Clicks</th><th>Submitted</th><th>Reported</th><th>Trained</th><th>Risk</th></tr></thead>
        <tbody>
          {d.risk_scores.map((s) => (
            <tr key={s.target_id}>
              <td>{s.name || s.email}<div className="muted">{s.name && s.email}</div></td>
              <td>{s.department}</td><td>{s.clicks}</td><td>{s.submissions}</td><td>{s.reports}</td><td>{s.trainings_completed}</td>
              <td><span className="bar"><i className={s.level} style={{ width: `${s.score}%` }} /></span> {s.score} <span className={`pill ${s.level}`}>{s.level}</span></td>
            </tr>
          ))}
          {!d.risk_scores.length && <tr><td colSpan="7" className="muted">No users yet. Import a group under Targets.</td></tr>}
        </tbody>
      </table>
    </>
  )
}
