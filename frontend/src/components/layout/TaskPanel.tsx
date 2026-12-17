import { useConsole } from '../../state/ConsoleContext'

function variant(value: string | null) {
  return value ? `SWE-bench ${value[0].toUpperCase()}${value.slice(1)}` : '—'
}

export function TaskPanel() {
  const { screen, selectedRun, selectedRunDetail, benchmark, task } = useConsole()

  if (screen === 'run') return <aside className="task-panel" aria-live="polite">
    <p className="eyebrow">Task description</p>
    {selectedRun ? <><h2>{selectedRun.taskId ?? 'Chưa có dữ liệu'}</h2><code>{selectedRun.instanceId ?? '—'}</code><dl className="task-meta"><div><dt>Benchmark</dt><dd>{selectedRun.benchmark ?? '—'}</dd></div><div><dt>Variant</dt><dd>{variant(selectedRun.benchmarkVariant)}</dd></div><div><dt>Split</dt><dd>{selectedRun.split ?? '—'}</dd></div><div><dt>Revision</dt><dd>{selectedRun.revision ?? '—'}</dd></div></dl><h3>Mô tả</h3><p>{selectedRun.taskDescription ?? 'Chưa có dữ liệu'}</p><h3>Cách đánh giá</h3><p>{selectedRunDetail?.hasGraderReport ? 'Grader report có trong tab Evaluation.' : 'Chưa có grader report.'}</p><div className="run-context"><strong>Cấu hình đã chọn</strong><span>{selectedRun.model ?? '—'}</span><span>{selectedRun.condition ?? '—'}</span></div><div className="task-note">Artifact chỉ đọc. Hidden grader data và reference answers không được hiển thị.</div></> : <div className="empty-task"><h2>Chưa có dữ liệu</h2><p>Chọn một run trong History.</p></div>}
  </aside>

  return <aside className="task-panel compact-task-panel" aria-live="polite">
    <p className="eyebrow">Mô tả task</p>
    {task ? <><h2>{task.name}</h2><code>{task.id}</code><h3>Mô tả</h3><p>{task.description}</p><details className="task-full-details"><summary>Xem đầy đủ</summary><dl className="task-meta"><div><dt>Benchmark</dt><dd>{benchmark.name}</dd></div><div><dt>Split</dt><dd>{benchmark.split}</dd></div><div><dt>Revision</dt><dd>{benchmark.revision}</dd></div></dl><h3>Trạng thái đánh giá</h3><p>{task.grading}</p></details></> : <div className="empty-task"><p>Chọn task để xem mô tả.</p></div>}
  </aside>
}
