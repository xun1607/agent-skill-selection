import { useState } from 'react'
import { agents, benchmarks } from '../mocks/data'
import { useConsole } from '../state/ConsoleContext'

export function NewExperimentScreen() {
  const { draft, errors, benchmark, totalRuns, totalCost, configurationStep, goToConfigurationStep, updateDraft, changeBenchmark, selectTask, changeAgent, saveMock, review } = useConsole()
  const [taskResetNotice, setTaskResetNotice] = useState('')
  const conditionCount = Number(draft.noSkill) + Number(draft.fixedSkill)
  const retainedPilot = draft.taskId === 'pytest-dev__pytest-7236'

  const selectBenchmark = (benchmarkId: string) => {
    const hadTask = Boolean(draft.taskId)
    changeBenchmark(benchmarkId)
    setTaskResetNotice(hadTask ? 'Task đã được bỏ vì không thuộc benchmark vừa chọn.' : '')
  }

  const steps = ['Thiết lập bench', 'Agent & model', 'Điều kiện & giới hạn'] as const

  return <form className="new-experiment-form" onSubmit={(event) => event.preventDefault()} noValidate>
    <nav className="configuration-steps" aria-label="Các bước cấu hình">
      {steps.map((label, index) => {
        const step = (index + 1) as 1 | 2 | 3
        return <button key={label} type="button" className={configurationStep === step ? 'configuration-step active' : 'configuration-step'} aria-current={configurationStep === step ? 'step' : undefined} onClick={() => goToConfigurationStep(step)}><span className="step-number">{step}</span><span>{label}</span></button>
      })}
    </nav>
    <div className="configuration-heading"><span>Bước {configurationStep} / 3</span><h2>{steps[configurationStep - 1]}</h2><p>{configurationStep === 1 ? 'Đặt tên và chọn task cần đánh giá.' : configurationStep === 2 ? 'Chọn agent, model và kết nối API.' : 'Chọn điều kiện skill và ngân sách cho mỗi run.'}</p></div>
    {configurationStep === 1 && <>
      {/* <div className="experiment-name-row">
        <label>Tên experiment <span aria-hidden="true">*</span><input value={draft.name} readOnly={retainedPilot} onChange={(event) => updateDraft('name', event.target.value)} aria-invalid={Boolean(errors.name)} />{errors.name && <span className="field-error">{errors.name}</span>}</label>
        <label>Mục tiêu nghiên cứu<textarea value={draft.objective} readOnly={retainedPilot} onChange={(event) => updateDraft('objective', event.target.value)} rows={2} /></label>
      </div> */}

      <fieldset>
        <legend>Thiết lập benchmark</legend>
        <div className="benchmark-row">
          <label>Benchmark<select value={draft.benchmarkId} onChange={(event) => selectBenchmark(event.target.value)}>{benchmarks.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <div className="evaluation-meta" aria-label="Benchmark metadata"><span>Split <strong>{benchmark.split}</strong></span><span>Revision <strong>{benchmark.revision}</strong></span></div>
        </div>
        <label>Task <span aria-hidden="true">*</span><select value={draft.taskId} onChange={(event) => { selectTask(event.target.value); setTaskResetNotice('') }} aria-invalid={Boolean(errors.taskId)}><option value="">Chọn task</option>{benchmark.tasks.map((item) => <option key={item.id} value={item.id}>{item.id} · {item.name}</option>)}</select>{taskResetNotice && <span className="field-note">{taskResetNotice}</span>}{errors.taskId && <span className="field-error">{errors.taskId}</span>}</label>
        {benchmark.tasks.find((item) => item.id === draft.taskId) && <p className="group-hint">{benchmark.tasks.find((item) => item.id === draft.taskId)?.description}</p>}
        {draft.taskId === 'pytest-dev__pytest-7236' && <p className="group-hint">Pilot đã hoàn thành: cấu hình này dùng để xem lại thiết kế, không tạo run tính phí. Dataset snapshot cố định được ghi trong artifacts pilot.</p>}
      </fieldset>
    </>}

    {configurationStep === 2 && <>
      <fieldset>
        <legend>Agent và model</legend>
        <div className="field-grid compact-grid">
          <label>Agent<select value={draft.agent} disabled={retainedPilot} onChange={(event) => changeAgent(event.target.value)}><option value="mini_swe_agent">{agents.mini_swe_agent.label}</option></select></label>
          <label>Model yêu cầu<input value={draft.model} readOnly /></label>
        </div>
        <label>Kết nối API<input value="Provider API · configured outside this UI" readOnly /></label>
        <details className="technical-details"><summary>Reproducibility</summary><p>Pilot: mini-SWE-agent 2.4.6, SWE-bench evaluator 5.0.2, Docker image và runner config được lưu trong Artifacts của Experiment Detail. API key không được hiển thị.</p></details>
      </fieldset>
    </>}

    {configurationStep === 3 && <>
      <fieldset>
        <legend>Chọn chế độ</legend>
        <p className="group-hint">Chọn một hoặc cả hai để đối chiếu.</p>
        <div className="condition-list compact-conditions">
          <label className="check-row"><input type="checkbox" checked={draft.noSkill} disabled={retainedPilot} onChange={(event) => updateDraft('noSkill', event.target.checked)} /><span><strong>Không dùng skill ngoài</strong></span></label>
          <label className="check-row"><input type="checkbox" checked={draft.fixedSkill} disabled={retainedPilot} onChange={(event) => updateDraft('fixedSkill', event.target.checked)} /><span><strong>Skill cố định</strong></span></label>
        </div>
        {errors.conditions && <span className="field-error">{errors.conditions}</span>}
        {draft.fixedSkill && <div className="fixed-skill-panel"><div className="skill-row"><label>Skill package<input value="systematic-debugging · pinned pilot package" readOnly /></label><button className="secondary compact" type="button" disabled title="Upload chưa được backend hỗ trợ">Upload chưa hỗ trợ</button></div><p className="group-hint">Pilot đã inject toàn bộ SKILL.md vào system message từ đầu; các tài nguyên khác được đặt trong container. Fixed-skill launch mới chưa được kết nối vào console.</p></div>}

        <div className="limits-section">
          <span className="subsection-label">Giới hạn mỗi run</span>
          <div className="limits-grid compact-limits">
            <label>Step limit (runner config)<input type="number" value={draft.stepLimit} readOnly />{errors.stepLimit && <span className="field-error">{errors.stepLimit}</span>}</label>
            <label>Time limit (0 = không enforce)<div className="input-unit"><input type="number" min="0" value={draft.timeLimit} readOnly={retainedPilot} onChange={(event) => updateDraft('timeLimit', Number(event.target.value))} /><span>giây</span></div>{errors.timeLimit && <span className="field-error">{errors.timeLimit}</span>}</label>
            <label>Giới hạn chi phí API<div className="input-unit"><span>$</span><input type="number" min="0.01" step="0.01" value={draft.costLimit} readOnly={retainedPilot} onChange={(event) => updateDraft('costLimit', Number(event.target.value))} /></div>{errors.costLimit && <span className="field-error">{errors.costLimit}</span>}</label>
            <label>Số lần lặp (pilot: 1)<input type="number" value={draft.repetitions} readOnly />{errors.repetitions && <span className="field-error">{errors.repetitions}</span>}</label>
          </div>
          <details className="technical-details"><summary>Cách áp dụng giới hạn</summary><p>Pilot đã dùng 250 steps và $3/run. Time limit chưa được console runner enforce. API cost là giới hạn danh nghĩa; API call cuối có thể vượt ngưỡng.</p></details>
        </div>
      </fieldset>
    </>}

    <div className="form-footer">
      <div>{configurationStep === 3 ? <><strong>{totalRuns} run dự kiến</strong><span>{conditionCount} điều kiện × {draft.repetitions} lần lặp · Giới hạn API tối đa ${totalCost.toFixed(2)}</span></> : <span>Thông tin đã chọn được giữ lại khi chuyển bước.</span>}</div>
      <div className="actions">{configurationStep > 1 && <button className="secondary" type="button" onClick={() => goToConfigurationStep((configurationStep - 1) as 1 | 2)}>Quay lại</button>}<button className="secondary" type="button" onClick={saveMock}>Lưu nháp</button>{configurationStep < 3 ? <button className="primary" type="button" onClick={() => goToConfigurationStep((configurationStep + 1) as 2 | 3)}>Tiếp tục</button> : <button className="primary" type="button" onClick={review}>Xem lại cấu hình</button>}</div>
    </div>
  </form>
}
