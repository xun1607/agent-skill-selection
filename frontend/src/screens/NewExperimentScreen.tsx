import { useRef } from 'react'
import { agents, benchmarks } from '../mocks/data'
import { useConsole } from '../state/ConsoleContext'

export function NewExperimentScreen() {
  const {
    draft, errors, benchmark, totalRuns, totalCost, totalTime,
    updateDraft, changeBenchmark, changeAgent, saveMock, review,
  } = useConsole()
  const fileInput = useRef<HTMLInputElement>(null)

  return (
    <form onSubmit={(event) => event.preventDefault()} noValidate>
      <fieldset>
        <legend>Experiment</legend>
        <label>Name <span aria-hidden="true">*</span>
          <input value={draft.name} onChange={(event) => updateDraft('name', event.target.value)} aria-invalid={Boolean(errors.name)} />
          {errors.name && <span className="field-error">{errors.name}</span>}
        </label>
      </fieldset>

      <fieldset>
        <legend>Benchmark &amp; task</legend>
        <div className="field-grid">
          <label>Benchmark
            <select value={draft.benchmarkId} onChange={(event) => changeBenchmark(event.target.value)}>
              {benchmarks.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <div className="read-only-field"><span>Split / revision</span><strong>{benchmark.split} · {benchmark.revision}</strong><small>Mock revision for layout review</small></div>
        </div>
        <label>Task <span aria-hidden="true">*</span>
          <select value={draft.taskId} onChange={(event) => updateDraft('taskId', event.target.value)} aria-invalid={Boolean(errors.taskId)}>
            <option value="">Select a task</option>
            {benchmark.tasks.map((item) => <option key={item.id} value={item.id}>{item.id} · {item.name}</option>)}
          </select>
          {errors.taskId && <span className="field-error">{errors.taskId}</span>}
        </label>
      </fieldset>

      <fieldset>
        <legend>Agent &amp; model</legend>
        <div className="field-grid">
          <label>Agent
            <select value={draft.agent} onChange={(event) => changeAgent(event.target.value)}>
              {Object.entries(agents).map(([id, value]) => <option key={id} value={id}>{value.label}</option>)}
            </select>
          </label>
          <label>Requested model<input value={draft.model} readOnly /></label>
        </div>
        <label>API connection
          <select value={draft.connection} onChange={(event) => updateDraft('connection', event.target.value)}><option>{agents[draft.agent].connection}</option></select>
          <small>Saved connection label only; no API key is shown or stored by this prototype.</small>
        </label>
      </fieldset>

      <fieldset>
        <legend>Skill conditions</legend>
        <div className="condition-list">
          <label className="check-row"><input type="checkbox" checked={draft.noSkill} onChange={(event) => updateDraft('noSkill', event.target.checked)} /><span><strong>No external skill</strong><small>Baseline condition without a provisioned external skill.</small></span></label>
          <label className="check-row"><input type="checkbox" checked={draft.fixedSkill} onChange={(event) => updateDraft('fixedSkill', event.target.checked)} /><span><strong>Fixed skill</strong><small>Use one pinned skill/version for this condition.</small></span></label>
        </div>
        {errors.conditions && <span className="field-error">{errors.conditions}</span>}
        {draft.fixedSkill && <div className="skill-row">
          <label>Skill <span aria-hidden="true">*</span>
            <select value={draft.skill} onChange={(event) => updateDraft('skill', event.target.value)} aria-invalid={Boolean(errors.skill)}>
              <option value="">Select a fixed skill</option><option value="systematic-verification@1.0.0">systematic-verification@1.0.0</option><option value="debug-python-error@mock-rev">debug-python-error@mock-rev</option>
            </select>
            {errors.skill && <span className="field-error">{errors.skill}</span>}
          </label>
          <button className="secondary compact" type="button" onClick={() => fileInput.current?.click()}>Upload skill</button>
          <input ref={fileInput} className="visually-hidden" type="file" accept=".md,text/markdown" onChange={(event) => { const file = event.target.files?.[0]; if (file) updateDraft('skill', `${file.name}@mock-upload`) }} />
        </div>}
      </fieldset>

      <fieldset>
        <legend>Run limits</legend>
        <div className="limits-grid">
          <label>Time limit per run<div className="input-unit"><input type="number" min="1" value={draft.timeLimit} onChange={(event) => updateDraft('timeLimit', Number(event.target.value))} /><span>seconds</span></div>{errors.timeLimit && <span className="field-error">{errors.timeLimit}</span>}</label>
          <label>API cost limit per run<div className="input-unit"><span>$</span><input type="number" min="0.01" step="0.01" value={draft.costLimit} onChange={(event) => updateDraft('costLimit', Number(event.target.value))} /></div><small>Configured API budget, not an invoice estimate.</small>{errors.costLimit && <span className="field-error">{errors.costLimit}</span>}</label>
          <label>Repetitions per condition<input type="number" min="1" step="1" value={draft.repetitions} onChange={(event) => updateDraft('repetitions', Number(event.target.value))} />{errors.repetitions && <span className="field-error">{errors.repetitions}</span>}</label>
        </div>
      </fieldset>

      <div className="form-footer">
        <div><strong>Will create {totalRuns} {totalRuns === 1 ? 'run' : 'runs'}</strong><span>Total configured limits: ${totalCost.toFixed(2)} API · {totalTime.toLocaleString()} seconds</span></div>
        <div className="actions"><button className="secondary" type="button" onClick={saveMock}>Save draft</button><button className="primary" type="button" onClick={review}>Review configuration</button></div>
      </div>
    </form>
  )
}
