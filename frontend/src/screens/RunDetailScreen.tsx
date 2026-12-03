import { useCallback, useEffect, useRef, useState } from 'react'
import { evaluateRun, launchRun } from '../api/runs'
import { ChangesPanel, EvaluationPanel, RunStatusBanner } from '../components/run/RunPanels'
import type { ArtifactRunSummary, RunScenario, RunTab } from '../domain/types'
import { useConsole } from '../state/ConsoleContext'

function scenarioFor(run: ArtifactRunSummary): RunScenario {
  if (run.state === 'CONFIGURED' || run.state === 'CREATED') return 'configured'
  if (run.state === 'AGENT_QUEUED' || run.state === 'AGENT_RUNNING') return 'running'
  if (run.state === 'EVALUATOR_QUEUED' || run.state === 'EVALUATOR_RUNNING') return 'grading'
  if (run.state === 'INFRA_FAILURE' || run.state === 'AMBIGUOUS_FAILURE') return 'infra-error'
  if (run.state === 'EVALUATOR_ERROR') return 'grader-error'
  if (run.state === 'AGENT_FAILED') return 'launch-error'
  if (run.hasGraderReport && run.outcome === 'resolved') return 'resolved'
  if (run.hasGraderReport && run.outcome === 'unresolved') return 'unresolved'
  return 'unknown'
}

function duration(value: number | null) { return value === null ? '—' : `${Math.round(value)}s` }
function count(value: number | null | undefined) { return value === null || value === undefined ? '—' : value.toLocaleString() }

export function RunDetailScreen() {
  const { selectedRun, selectedRunDetail: detail, runLoading, runError, refreshSelectedRun, activeTab, setActiveTab, setScreen, setNotice } = useConsole()
  const [copied, setCopied] = useState(false)
  const [budgetConfirmed, setBudgetConfirmed] = useState(false)
  const [actionPending, setActionPending] = useState(false)
  const [actionError, setActionError] = useState('')
  const [autoEvaluate, setAutoEvaluate] = useState(false)
  const evaluationRequested = useRef(false)

  const startAgent = async () => {
    if (!selectedRun || selectedRun.costLimit === null) return
    setActionPending(true); setActionError('')
    try {
      await launchRun(selectedRun.id, selectedRun.costLimit)
      setAutoEvaluate(true)
      await refreshSelectedRun(selectedRun.id)
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Không launch được agent.')
      void refreshSelectedRun(selectedRun.id)
    } finally { setActionPending(false) }
  }

  const startEvaluator = useCallback(async () => {
    if (!selectedRun) return
    setActionPending(true); setActionError('')
    try {
      await evaluateRun(selectedRun.id)
      await refreshSelectedRun(selectedRun.id)
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Không launch được evaluator.')
      setAutoEvaluate(false)
      evaluationRequested.current = false
      void refreshSelectedRun(selectedRun.id)
    } finally { setActionPending(false) }
  }, [selectedRun, refreshSelectedRun])

  useEffect(() => {
    if (!autoEvaluate || detail?.state !== 'AGENT_SUBMITTED' || evaluationRequested.current) return
    evaluationRequested.current = true
    void startEvaluator()
  }, [autoEvaluate, detail?.state, startEvaluator])

  if (!selectedRun) return <div className="empty-panel"><h3>Run not found</h3><p>Return to History and select a run.</p></div>
  const scenario = scenarioFor(selectedRun)
  const copyRunId = async () => { await navigator.clipboard.writeText(selectedRun.id); setCopied(true) }

  return <div className="run-detail">
    <button className="back-link" type="button" onClick={() => { setScreen('history'); setNotice('') }}>← Back to History</button>
    <div className="run-identity"><div className="run-id-block"><span>Run ID</span><code title={selectedRun.id}>…{selectedRun.id.slice(-12)}</code><button className="secondary compact" type="button" onClick={() => void copyRunId()}>{copied ? 'Copied' : 'Copy'}</button><details><summary>View full</summary><code>{selectedRun.id}</code></details></div></div>
    <RunStatusBanner scenario={scenario} />
    {(selectedRun.state === 'CONFIGURED' || selectedRun.state === 'CREATED') && <section className="execution-panel"><div><strong>Xác nhận chạy agent</strong><p>Model {selectedRun.model ?? '—'} · ngân sách tối đa {selectedRun.costLimit === null ? '—' : `$${selectedRun.costLimit.toFixed(2)}`}. Time limit {selectedRun.requestedTimeLimitSeconds ?? '—'}s hiện chưa được enforce.</p></div><label className="budget-confirm"><input type="checkbox" checked={budgetConfirmed} onChange={(event) => setBudgetConfirmed(event.target.checked)} />Tôi xác nhận ngân sách API của run này.</label><button className="primary" type="button" disabled={!budgetConfirmed || selectedRun.costLimit === null || actionPending} onClick={() => void startAgent()}>{actionPending ? 'Đang launch…' : 'Chạy agent'}</button></section>}
    {['AGENT_QUEUED', 'AGENT_RUNNING', 'EVALUATOR_QUEUED', 'EVALUATOR_RUNNING'].includes(selectedRun.state ?? '') && <div className="live-state-note">UI đang tự cập nhật trạng thái từ manifest mỗi 2 giây.</div>}
    {selectedRun.state === 'AGENT_SUBMITTED' && !autoEvaluate && <section className="execution-panel"><div><strong>Patch đã được submit</strong><p>Evaluator dùng Docker và không gọi model API.</p></div><button className="primary" type="button" disabled={actionPending} onClick={() => void startEvaluator()}>{actionPending ? 'Đang launch…' : 'Chạy evaluator'}</button></section>}
    {actionError && <div className="notice execution-error">{actionError}</div>}
    <div className="run-metrics four-columns"><div><span>API cost</span><strong>{selectedRun.cost === null ? '—' : `$${selectedRun.cost.toFixed(4)}`}</strong><small>{selectedRun.cost === null ? 'Chưa có dữ liệu' : `Limit ${selectedRun.costLimit === null ? '—' : `$${selectedRun.costLimit.toFixed(2)}`}`}</small></div><div><span>Elapsed</span><strong>{duration(selectedRun.elapsedSeconds)}</strong><small>Artifact timestamps</small></div><div><span>Model requests</span><strong>{count(detail?.modelRequests ?? selectedRun.modelRequests)}</strong><small>model_stats.api_calls; not tool calls</small></div><div><span>Total tokens</span><strong>{count(detail?.totalTokens ?? selectedRun.totalTokens)}</strong><small>{(detail?.totalTokens ?? selectedRun.totalTokens) === null ? 'Chưa có nguồn trong artifact' : 'Trajectory model stats'}</small></div></div>
    {runError ? <div className="empty-panel warning"><h3>Không tải được run detail</h3><p>{runError}</p></div> : runLoading || !detail ? <div className="empty-panel"><h3>Đang tải chi tiết</h3><p>Trajectory và grader artifacts chỉ được đọc khi mở run.</p></div> : <>
      <div className="tabs" role="tablist" aria-label="Run details">{(['activity', 'changes', 'evaluation', 'config'] as RunTab[]).map((tab) => <button key={tab} className={activeTab === tab ? 'tab active' : 'tab'} type="button" role="tab" aria-selected={activeTab === tab} onClick={() => setActiveTab(tab)}>{tab[0].toUpperCase() + tab.slice(1)}</button>)}</div>
      <div className="tab-content">
        {activeTab === 'activity' && <section><div className="tab-heading"><div><h3>Observed activity</h3><p>Commands và outputs đọc từ trajectory; không hiển thị private reasoning.</p></div></div>{detail.activity.length === 0 ? <div className="empty-panel"><h3>Chưa có dữ liệu</h3><p>Trajectory chưa có activity có thể hiển thị.</p></div> : <div className="activity-list">{detail.activity.map((event) => <article className="activity-event" key={`${event.step}-${event.role}`}><time>#{event.step ?? '—'}</time><div><span className="event-kind">{event.role ?? 'event'}</span>{event.commands.map((command) => <h4 key={command}>{command}</h4>)}{event.content && <details><summary>Open output</summary><pre>{event.content}</pre></details>}</div>{event.returncode !== null && <span className="latest-marker">exit {event.returncode}</span>}</article>)}</div>}</section>}
        {activeTab === 'changes' && <ChangesPanel detail={detail} />}
        {activeTab === 'evaluation' && <EvaluationPanel detail={detail} />}
        {activeTab === 'config' && <section><div className="tab-heading"><div><h3>Run configuration snapshot</h3><p>Metadata đọc từ manifest.</p></div></div><dl className="summary-list config-list"><div><dt>Model</dt><dd>{detail.model ?? '—'}</dd></div><div><dt>Agent</dt><dd>{detail.agent ?? '—'}</dd></div><div><dt>Task</dt><dd>{detail.instanceId ?? detail.taskId ?? '—'}</dd></div><div><dt>Skill condition</dt><dd>{detail.condition ?? '—'}</dd></div><div><dt>Benchmark variant</dt><dd>{detail.benchmarkVariant ?? '—'}<small>Split {detail.split ?? '—'}</small></dd></div><div><dt>Revision</dt><dd>{detail.revision ?? '—'}</dd></div><div><dt>Cost limit</dt><dd>{detail.costLimit === null ? '—' : `$${detail.costLimit.toFixed(2)}`}<small>Truyền qua --cost-limit</small></dd></div><div><dt>Requested time limit</dt><dd>{detail.requestedTimeLimitSeconds === null ? '—' : `${detail.requestedTimeLimitSeconds}s`}<small>Chưa được runner enforce</small></dd></div><div><dt>Raw state</dt><dd>{detail.state ?? '—'}</dd></div></dl></section>}
      </div>
      <div className="run-actions"><button className="secondary" type="button" disabled title="Reuse chưa được nối từ artifact manifest">Reuse configuration</button><button className="secondary" type="button" disabled title="Compare chưa được nối với artifacts thật">Compare</button></div>
    </>}
  </div>
}
