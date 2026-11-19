import { ChangesPanel, EvaluationPanel, RunProgress, RunStatusBanner } from '../components/run/RunPanels'
import type { ArtifactRunSummary, RunScenario, RunTab } from '../domain/types'
import { useConsole } from '../state/ConsoleContext'

function scenarioFor(run: ArtifactRunSummary): RunScenario {
  if (run.state === 'AGENT_RUNNING') return 'running'
  if (run.state === 'EVALUATOR_RUNNING') return 'grading'
  if (run.state === 'INFRA_FAILURE' || run.state === 'AMBIGUOUS_FAILURE') return 'infra-error'
  if (run.state === 'EVALUATOR_ERROR') return 'grader-error'
  if (run.hasGraderReport && run.outcome === 'resolved') return 'resolved'
  if (run.hasGraderReport && run.outcome === 'unresolved') return 'unresolved'
  return 'unknown'
}

function value(value: string | number | null | undefined, suffix = '') { return value === null || value === undefined || value === '' ? '—' : `${value}${suffix}` }

export function RunDetailScreen() {
  const { selectedRun, selectedRunDetail: detail, runLoading, runError, activeTab, setActiveTab, setScreen, setNotice } = useConsole()
  if (!selectedRun) return <div className="empty-panel"><h3>Run not found</h3><p>Return to History and select a run.</p></div>
  const scenario = scenarioFor(selectedRun)
  return <div className="run-detail">
    <button className="back-link" type="button" onClick={() => { setScreen('history'); setNotice('') }}>← Back to History</button>
    <div className="run-identity"><div><p className="eyebrow">{selectedRun.id}</p><h2>{selectedRun.condition ?? '—'}</h2><p>{selectedRun.agent ?? '—'} · {selectedRun.model ?? '—'} · repetition —</p></div></div>
    <RunStatusBanner scenario={scenario} /><RunProgress scenario={scenario} />
    <div className="run-metrics"><div><span>Elapsed</span><strong>{value(selectedRun.elapsedSeconds === null ? null : Math.round(selectedRun.elapsedSeconds), 's')}</strong></div><div><span>API cost</span><strong>{selectedRun.cost === null ? '—' : `$${selectedRun.cost.toFixed(4)}`} / {selectedRun.costLimit === null ? '—' : `$${selectedRun.costLimit.toFixed(2)}`}</strong><small>{selectedRun.cost === null ? 'Chưa có dữ liệu' : 'Trajectory model stats'}</small></div><div><span>Last update</span><strong>{value(selectedRun.updatedAt)}</strong><small>Artifact timestamp</small></div></div>
    {runError ? <div className="empty-panel warning"><h3>Không tải được run detail</h3><p>{runError}</p></div> : runLoading || !detail ? <div className="empty-panel"><h3>Đang tải chi tiết</h3><p>Trajectory và grader artifacts chỉ được đọc khi mở run.</p></div> : <>
      <div className="tabs" role="tablist" aria-label="Run details">{(['activity', 'changes', 'evaluation', 'config'] as RunTab[]).map((tab) => <button key={tab} className={activeTab === tab ? 'tab active' : 'tab'} type="button" role="tab" aria-selected={activeTab === tab} onClick={() => setActiveTab(tab)}>{tab[0].toUpperCase() + tab.slice(1)}</button>)}</div>
      <div className="tab-content">
        {activeTab === 'activity' && <section><div className="tab-heading"><div><h3>Observed activity</h3><p>Commands và outputs đọc từ trajectory; không hiển thị private reasoning.</p></div></div>{detail.activity.length === 0 ? <div className="empty-panel"><h3>Chưa có dữ liệu</h3><p>Trajectory chưa có activity có thể hiển thị.</p></div> : <div className="activity-list">{detail.activity.map((event) => <article className="activity-event" key={`${event.step}-${event.role}`}><time>#{event.step ?? '—'}</time><div><span className="event-kind">{event.role ?? 'event'}</span>{event.commands.map((command) => <h4 key={command}>{command}</h4>)}{event.content && <details><summary>Open output</summary><pre>{event.content}</pre></details>}</div>{event.returncode !== null && <span className="latest-marker">exit {event.returncode}</span>}</article>)}</div>}</section>}
        {activeTab === 'changes' && <ChangesPanel detail={detail} />}
        {activeTab === 'evaluation' && <EvaluationPanel detail={detail} />}
        {activeTab === 'config' && <section><div className="tab-heading"><div><h3>Run configuration snapshot</h3><p>Metadata đọc từ manifest.</p></div></div><dl className="summary-list config-list"><div><dt>Task</dt><dd>{detail.instanceId ?? detail.taskId ?? '—'}<small>{detail.revision ?? '—'}</small></dd></div><div><dt>Agent / model</dt><dd>{detail.agent ?? '—'}<small>{detail.model ?? '—'}</small></dd></div><div><dt>Skill condition</dt><dd>{detail.condition ?? '—'}</dd></div><div><dt>Repetition</dt><dd>—</dd></div><div><dt>Cost limit</dt><dd>{detail.costLimit === null ? '—' : `$${detail.costLimit.toFixed(2)}`}</dd></div><div><dt>Raw state</dt><dd>{detail.state ?? '—'}</dd></div></dl></section>}
      </div>
      <div className="run-actions"><button className="secondary" type="button" disabled title="Reuse chưa được nối từ artifact manifest">Reuse configuration</button><button className="secondary" type="button" disabled title="Compare chưa được nối với artifacts thật">Compare</button></div>
    </>}
  </div>
}
