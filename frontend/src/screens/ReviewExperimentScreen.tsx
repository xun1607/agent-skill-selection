import { agents } from '../mocks/data'
import { useConsole } from '../state/ConsoleContext'

export function ReviewExperimentScreen() {
  const { draft, benchmark, task, totalRuns, totalCost, plannedRuns, setScreen, setNotice, saveMock } = useConsole()
  return (
    <div className="review-panel">
      <section className="review-block">
        <h2>{draft.name}</h2><p className="muted">Review snapshot · mock data</p>
        <dl className="summary-list">
          <div><dt>Benchmark</dt><dd>{benchmark.name} · {benchmark.split}<small>{benchmark.revision}</small></dd></div>
          <div><dt>Task</dt><dd>{task?.id}<small>{task?.name}</small></dd></div>
          <div><dt>Agent / model</dt><dd>{agents[draft.agent].label}<small>{draft.model} · requested</small></dd></div>
          <div><dt>API connection</dt><dd>{draft.connection}</dd></div>
          <div><dt>Repetitions</dt><dd>{draft.repetitions} per condition</dd></div>
          <div><dt>Per-run limits</dt><dd>{draft.timeLimit}s · ${draft.costLimit.toFixed(2)} API</dd></div>
        </dl>
      </section>
      <section className="review-block">
        <div className="section-heading"><div><h2>Planned runs</h2><p>{totalRuns} immutable run snapshots will be created.</p></div><strong>${totalCost.toFixed(2)} total limit</strong></div>
        <ol className="run-plan">{plannedRuns.map((run, index) => <li key={`${run.condition}-${run.repetition}`}><span>Run {index + 1}</span><strong>{run.condition}</strong><small>Repetition {run.repetition} · Not started</small></li>)}</ol>
      </section>
      <div className="review-actions">
        <button className="secondary" type="button" onClick={() => { setScreen('configure'); setNotice('') }}>Back to edit</button>
        <button className="secondary" type="button" onClick={saveMock}>Save configuration</button>
        <button className="primary" type="button" disabled title="Launch agent chưa được nối trong React MVP">Run experiment</button>
      </div>
    </div>
  )
}
