import { formatMockDate } from '../domain/runPresentation'
import { useConsole } from '../state/ConsoleContext'

function stage(state: string | null) {
  if (state === 'AGENT_RUNNING') return 'Agent running'
  if (state === 'EVALUATOR_RUNNING') return 'Grading'
  if (state === 'INFRA_FAILURE') return 'Infrastructure error'
  if (state === 'CREATED') return 'Created'
  return state ? 'Finished' : '—'
}

export function HistoryScreen() {
  const { runs, runsLoading, runsError, savedDrafts, historyFilters: filters, setHistoryFilters: setFilters, openHistoryRun, openSavedDraft } = useConsole()
  const models = [...new Set(runs.map((run) => run.model).filter((value): value is string => Boolean(value)))]
  const conditions = [...new Set(runs.map((run) => run.condition).filter((value): value is string => Boolean(value)))]
  const filteredRuns = runs.filter((run) => {
    const query = filters.query.trim().toLowerCase()
    const result = run.outcome ?? 'Unknown'
    return (!query || run.id.toLowerCase().includes(query) || (run.taskId ?? '').toLowerCase().includes(query) || (run.instanceId ?? '').toLowerCase().includes(query))
      && (!filters.model || run.model === filters.model)
      && (!filters.condition || run.condition === filters.condition)
      && (!filters.stage || stage(run.state) === filters.stage)
      && (!filters.result || result.toLowerCase() === filters.result.toLowerCase())
  })

  return <div className="history-panel">
    <section className="history-filters" aria-label="Run filters">
      <label className="history-search">Search experiment or task<input type="search" value={filters.query} placeholder="Run ID or task" onChange={(event) => setFilters({ ...filters, query: event.target.value })} /></label>
      <label>Model<select value={filters.model} onChange={(event) => setFilters({ ...filters, model: event.target.value })}><option value="">All models</option>{models.map((model) => <option key={model}>{model}</option>)}</select></label>
      <label>Skill condition<select value={filters.condition} onChange={(event) => setFilters({ ...filters, condition: event.target.value })}><option value="">All conditions</option>{conditions.map((condition) => <option key={condition}>{condition}</option>)}</select></label>
      <label>Run stage<select value={filters.stage} onChange={(event) => setFilters({ ...filters, stage: event.target.value })}><option value="">All stages</option><option>Created</option><option>Agent running</option><option>Grading</option><option>Finished</option><option>Infrastructure error</option></select></label>
      <label>Result<select value={filters.result} onChange={(event) => setFilters({ ...filters, result: event.target.value })}><option value="">All results</option><option>Resolved</option><option>Unresolved</option><option>Unknown</option></select></label>
    </section>
    <div className="history-toolbar"><p>{runsLoading ? 'Loading runs…' : `${filteredRuns.length} of ${runs.length} runs · newest first`}</p><button className="primary" type="button" disabled title="Compare chưa được nối với artifacts thật">Compare 2 runs</button></div>
    {runsError ? <div className="empty-panel warning"><h3>Không tải được runs</h3><p>{runsError}</p></div> : runsLoading ? <div className="empty-panel"><h3>Đang tải runs</h3><p>Chỉ metadata tóm tắt đang được đọc.</p></div> : runs.length === 0 ? <div className="empty-panel"><h3>Chưa có dữ liệu</h3><p>Không tìm thấy manifest trong artifacts/console.</p></div> : filteredRuns.length === 0 ? <div className="empty-panel"><h3>Không có run phù hợp</h3><p>Hãy thay đổi tìm kiếm hoặc bộ lọc.</p></div> :
      <div className="history-table-wrap"><table className="history-table"><thead><tr><th aria-label="Compare unavailable"></th><th>Time</th><th>Experiment</th><th>Task</th><th>Agent / model</th><th>Skill condition</th><th>Rep.</th><th>Stage</th><th>Result</th></tr></thead><tbody>{filteredRuns.map((run) => <tr key={run.id}><td><input type="checkbox" disabled title="Compare chưa được nối" /></td><td>{run.createdAt ? <time dateTime={run.createdAt}>{formatMockDate(run.createdAt)}</time> : '—'}</td><td><button className="table-link" type="button" onClick={() => openHistoryRun(run)}>{run.id}</button><small>Artifact run</small></td><td><code>{run.instanceId ?? run.taskId ?? '—'}</code></td><td>{run.agent ?? '—'}<small>{run.model ?? '—'}</small></td><td>{run.condition ?? '—'}</td><td>—</td><td><span className="table-status">{stage(run.state)}</span></td><td>{run.outcome ?? 'Chưa xác định'}</td></tr>)}</tbody></table></div>}
    <section className="drafts-section"><div className="section-heading"><div><h2>Saved configurations &amp; drafts</h2><p>Drafts are local configuration, not artifact runs.</p></div></div>{savedDrafts.length === 0 ? <div className="empty-panel compact-empty"><h3>Chưa có dữ liệu</h3><p>Chưa có cấu hình được lưu trong phiên này.</p></div> : <div className="draft-list">{savedDrafts.map((saved) => <article key={saved.id}><div><strong>{saved.config.name}</strong><span>Saved {formatMockDate(saved.savedAt)} · {saved.config.taskId}</span></div><button className="secondary" type="button" onClick={() => openSavedDraft(saved)}>Continue in S01</button></article>)}</div>}</section>
  </div>
}
