import { agents } from '../mocks/data'
import { useConsole } from '../state/ConsoleContext'

export function ReviewExperimentScreen() {
  const { draft, benchmark, task, totalRuns, totalCost, plannedRuns, setScreen, setNotice, saveMock, createRunConfiguration, preparingRun } = useConsole()
  return (
    <div className="review-panel">
      <section className="review-block">
        <h2>{draft.name}</h2><p className="muted">Research design · {draft.taskId === 'pytest-dev__pytest-7236' ? 'retained pilot, read-only' : 'local run configuration'}</p>
        <dl className="summary-list">
          <div><dt>Benchmark</dt><dd>{benchmark.name} · {benchmark.split}<small>{benchmark.revision}</small></dd></div>
          <div><dt>Research objective</dt><dd>{draft.objective || 'Not specified'}</dd></div>
          <div><dt>Task</dt><dd>{task?.id}<small>{task?.name}</small></dd></div>
          <div><dt>Agent / model</dt><dd>{agents[draft.agent].label}<small>{draft.model} · requested</small></dd></div>
          <div><dt>API connection</dt><dd>{draft.connection}</dd></div>
          <div><dt>Repetitions</dt><dd>{draft.repetitions} per condition</dd></div>
          <div><dt>Per-run limits</dt><dd>{draft.stepLimit} steps · ${draft.costLimit.toFixed(2)} API · time limit not enforced</dd></div>
        </dl>
      </section>
      <section className="review-block">
        <div className="section-heading"><div><h2>{draft.taskId === 'pytest-dev__pytest-7236' ? 'Pilot conditions' : 'Planned runs'}</h2><p>{draft.taskId === 'pytest-dev__pytest-7236' ? 'Existing pair; no new agent run will be created.' : `${totalRuns} run configuration(s) proposed.`}</p></div><strong>${totalCost.toFixed(2)} nominal limit</strong></div>
        <ol className="run-plan">{plannedRuns.map((run, index) => <li key={`${run.condition}-${run.repetition}`}><span>Run {index + 1}</span><strong>{run.condition}</strong><small>Repetition {run.repetition} · Not started</small></li>)}</ol>
      </section>
      <div className="review-actions">
        {draft.taskId !== 'pytest-dev__pytest-7236' && (draft.fixedSkill || !draft.noSkill || draft.repetitions !== 1) && <p className="field-note">Console runner hiện chỉ tạo một No Skill run; paired Fixed Skill launch chưa được hỗ trợ.</p>}
        <button className="secondary" type="button" onClick={() => { setScreen('configure'); setNotice('') }}>Back to edit</button>
        <button className="secondary" type="button" onClick={saveMock}>Save configuration</button>
        <button className="primary" type="button" onClick={() => void createRunConfiguration()} disabled={preparingRun || (draft.taskId !== 'pytest-dev__pytest-7236' && (draft.fixedSkill || draft.noSkill === false || draft.repetitions !== 1))}>{preparingRun ? 'Đang kiểm tra…' : draft.taskId === 'pytest-dev__pytest-7236' ? 'Mở pilot đã có' : 'Tạo cấu hình No Skill'}</button>
      </div>
    </div>
  )
}
