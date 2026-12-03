import { formatMockDate } from '../domain/runPresentation'
import { TrajectoryTransferReview } from './TrajectoryTransferReview'
import { useConsole } from '../state/ConsoleContext'

function money(value: number | null) {
  return value === null ? '—' : `$${value.toFixed(4)}`
}

function duration(value: number | null) {
  return value === null ? '—' : `${Math.round(value)}s`
}

function outcome(value: 'resolved' | 'unresolved' | null, state: string | null) {
  if (state === 'CONFIGURED' || state === 'CREATED') return 'Chưa chạy'
  if (state === 'AGENT_QUEUED' || state === 'AGENT_RUNNING') return 'Đang chạy'
  if (state === 'AGENT_SUBMITTED') return 'Chờ chấm'
  if (state === 'EVALUATOR_QUEUED' || state === 'EVALUATOR_RUNNING') return 'Đang chấm'
  if (state === 'AGENT_FAILED') return 'Launch error'
  if (state === 'EVALUATOR_ERROR') return 'Grader error'
  return value ? value[0].toUpperCase() + value.slice(1) : 'Chưa xác định'
}

function outcomeClass(value: 'resolved' | 'unresolved' | null, state: string | null) {
  if (state === 'CONFIGURED' || state === 'CREATED') return 'configured'
  if (['AGENT_QUEUED', 'AGENT_RUNNING', 'AGENT_SUBMITTED', 'EVALUATOR_QUEUED', 'EVALUATOR_RUNNING'].includes(state ?? '')) return 'running'
  if (state === 'AGENT_FAILED' || state === 'EVALUATOR_ERROR') return 'grader-error'
  return value ?? 'unknown'
}

export function HistoryScreen() {
  const { runs, runsLoading, runsError, savedDrafts, historyFilters: filters, setHistoryFilters: setFilters, openHistoryRun, openSavedDraft, setScreen, setSelectedExperimentId } = useConsole()
  const [experiments, setExperiments] = useState<PilotExperimentSummary[]>([])
  const [experimentError, setExperimentError] = useState('')
  useEffect(() => { void fetchExperiments().then(setExperiments).catch((error: Error) => setExperimentError(error.message)) }, [])
  const models = [...new Set(runs.flatMap((run) => run.model ? [run.model] : []))]
  const agents = [...new Set(runs.flatMap((run) => run.agent ? [run.agent] : []))]
  const conditions = [...new Set(runs.flatMap((run) => run.condition ? [run.condition] : []))]
  const tasks = [...new Set(runs.flatMap((run) => run.instanceId || run.taskId ? [run.instanceId ?? run.taskId as string] : []))]
  const filteredRuns = runs.filter((run) => {
    const query = filters.query.trim().toLowerCase()
    const taskIdentity = run.instanceId ?? run.taskId
    return (!query || run.id.toLowerCase().includes(query) || (taskIdentity ?? '').toLowerCase().includes(query))
      && (!filters.model || run.model === filters.model)
      && (!filters.agent || run.agent === filters.agent)
      && (!filters.condition || run.condition === filters.condition)
      && (!filters.task || taskIdentity === filters.task)
  })

  return <div className="history-panel">
    <section className="experiment-history-section">
      <div className="section-heading"><div><h2>Experiments</h2><p>Nhóm Control và Treatment theo experiment. Dữ liệu pilot đọc trực tiếp từ artifacts.</p></div></div>
      {experimentError && <div className="empty-panel warning"><h3>Không đọc được Experiment History</h3><p>{experimentError}</p></div>}
      {!experimentError && experiments.length === 0 && <div className="empty-panel"><p>Chưa có experiment pilot khả dụng.</p></div>}
      {experiments.map((experiment) => <button className="experiment-history-card" type="button" key={experiment.id} onClick={() => { setSelectedExperimentId(experiment.id); setScreen('experiment') }}>
        <span><strong>{experiment.name}</strong><small>{experiment.id} · {experiment.startedAt}</small><small>{experiment.objective}</small></span>
        <span><b>{experiment.instanceId}</b><small>{experiment.benchmark} · {experiment.agent} · {experiment.model}</small><small>Skill: {experiment.skill}</small></span>
        <span className="experiment-outcomes">{experiment.runs.map((run) => <small key={run.id}>{run.id}: {run.resolved ? 'Resolved' : 'Unresolved'}</small>)}<strong>${experiment.cost.toFixed(4)}</strong></span>
      </button>)}
    </section>
    <TrajectoryTransferReview />
    <div className="section-heading"><div><h2>Local console runs</h2><p>Các run riêng trong artifacts/console.</p></div></div>
    <section className="history-filters" aria-label="Run filters">
      <label className="history-search">Search run or task<input type="search" value={filters.query} placeholder="Run ID or task" onChange={(event) => setFilters({ ...filters, query: event.target.value })} /></label>
      <label>Model<select value={filters.model} onChange={(event) => setFilters({ ...filters, model: event.target.value })}><option value="">All models</option>{models.map((model) => <option key={model}>{model}</option>)}</select></label>
      <label>Agent<select value={filters.agent} onChange={(event) => setFilters({ ...filters, agent: event.target.value })}><option value="">All agents</option>{agents.map((agent) => <option key={agent}>{agent}</option>)}</select></label>
      <label>Skill condition<select value={filters.condition} onChange={(event) => setFilters({ ...filters, condition: event.target.value })}><option value="">All conditions</option>{conditions.map((condition) => <option key={condition}>{condition}</option>)}</select></label>
      <label>Task<select value={filters.task} onChange={(event) => setFilters({ ...filters, task: event.target.value })}><option value="">All tasks</option>{tasks.map((task) => <option key={task}>{task}</option>)}</select></label>
    </section>
    <div className="history-toolbar"><p>{runsLoading ? 'Loading runs…' : `${filteredRuns.length} of ${runs.length} runs · newest first`}</p><button className="primary" type="button" disabled title="Compare chưa được nối với artifacts thật">Compare 2 runs</button></div>
    {runsError ? <div className="empty-panel warning"><h3>Không tải được runs</h3><p>{runsError}</p></div> : runsLoading ? <div className="empty-panel"><h3>Đang tải runs</h3><p>Chỉ metadata tóm tắt đang được đọc.</p></div> : runs.length === 0 ? <div className="empty-panel"><h3>Chưa có dữ liệu</h3><p>Không tìm thấy manifest trong artifacts/console.</p></div> : filteredRuns.length === 0 ? <div className="empty-panel"><h3>Không có run phù hợp</h3><p>Hãy thay đổi tìm kiếm hoặc bộ lọc.</p></div> :
      <div className="history-table-wrap"><table className="history-table"><thead><tr><th>Model / Agent</th><th>Task</th><th>Skill condition</th><th>Outcome</th><th>API cost</th><th>Elapsed</th><th>Run</th></tr></thead><tbody>{filteredRuns.map((run) => <tr key={run.id}><td><button className="table-link" type="button" onClick={() => openHistoryRun(run)}>{run.model ?? '—'}</button><small>{run.agent ?? '—'}</small></td><td><code>{run.instanceId ?? run.taskId ?? '—'}</code><small>{[run.benchmarkVariant, run.split].filter(Boolean).join(' · ') || '—'}</small></td><td>{run.condition ?? '—'}</td><td><span className={`table-status ${outcomeClass(run.outcome, run.state)}`}>{outcome(run.outcome, run.state)}</span></td><td>{money(run.cost)}</td><td>{duration(run.elapsedSeconds)}</td><td>{run.createdAt ? <time dateTime={run.createdAt}>{formatMockDate(run.createdAt)}</time> : '—'}<small title={run.id}>{run.id.slice(-12)}</small></td></tr>)}</tbody></table></div>}
    <section className="drafts-section"><div className="section-heading"><div><h2>Saved configurations &amp; drafts</h2><p>Drafts are local configuration, not artifact runs.</p></div></div>{savedDrafts.length === 0 ? <div className="empty-panel compact-empty"><h3>Chưa có dữ liệu</h3><p>Chưa có cấu hình được lưu trong phiên này.</p></div> : <div className="draft-list">{savedDrafts.map((saved) => <article key={saved.id}><div><strong>{saved.config.name}</strong><span>Saved {formatMockDate(saved.savedAt)} · {saved.config.taskId}</span></div><button className="secondary" type="button" onClick={() => openSavedDraft(saved)}>Continue in S01</button></article>)}</div>}</section>
  </div>
}
import { useEffect, useState } from 'react'
import { fetchExperiments, type PilotExperimentSummary } from '../api/experiments'
