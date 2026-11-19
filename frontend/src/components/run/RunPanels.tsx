import type { ArtifactRunDetail, RunScenario } from '../../domain/types'

export function RunStatusBanner({ scenario }: { scenario: RunScenario }) {
  const content: Record<RunScenario, { title: string; detail: string; tone: string }> = {
    running: { title: 'Agent is running', detail: 'Trajectory chưa hoàn tất; tải lại trang để đọc artifact mới nhất.', tone: 'info' },
    grading: { title: 'Official grading in progress', detail: 'Kết quả vẫn chưa xác định cho tới khi có grader report.', tone: 'info' },
    resolved: { title: 'Resolved', detail: 'Grader report chính thức ghi nhận task resolved.', tone: 'success' },
    unresolved: { title: 'Unresolved', detail: 'Grader report chính thức ghi nhận task unresolved.', tone: 'danger' },
    'grader-error': { title: 'Outcome unknown · grader error', detail: 'Không có kết luận task thành công hay thất bại.', tone: 'warning' },
    'infra-error': { title: 'Infrastructure error', detail: 'Không thể kết luận năng lực agent từ run này.', tone: 'warning' },
    unknown: { title: 'Outcome chưa xác định', detail: 'Chưa có grader report hợp lệ cho run này.', tone: 'warning' },
  }
  const value = content[scenario]
  return <div className={`status-banner ${value.tone}`}><strong>{value.title}</strong><span>{value.detail}</span></div>
}

export function RunProgress({ scenario }: { scenario: RunScenario }) {
  const steps = ['Prepare', 'Agent running', 'Official grading', 'Save result']
  const active = scenario === 'running' ? 1 : scenario === 'grading' ? 2 : 3
  return <ol className="run-progress" aria-label="Run progress">{steps.map((step, index) => {
    let state = index < active ? 'done' : index === active ? 'active' : 'pending'
    if (['resolved', 'unresolved'].includes(scenario)) state = 'done'
    if (scenario === 'infra-error' && index === 1) state = 'error'
    if (scenario === 'grader-error' && index === 2) state = 'error'
    if (scenario === 'unknown' && index === 2) state = 'pending'
    return <li className={state} key={step}><span>{index + 1}</span><strong>{step}</strong></li>
  })}</ol>
}

export function ChangesPanel({ detail }: { detail: ArtifactRunDetail }) {
  if (!detail.patch) return <section className="empty-panel"><h3>Chưa có dữ liệu</h3><p>Artifact không chứa submitted patch.</p></section>
  return <section><div className="tab-heading"><div><h3>Workspace changes</h3><p>Submitted patch đọc trực tiếp từ trajectory.</p></div></div><div className="changed-file"><div><strong>Submitted patch</strong><span>Artifact chỉ đọc</span></div><details open><summary>Open diff</summary><pre className="diff">{detail.patch}</pre></details></div></section>
}

export function EvaluationPanel({ detail }: { detail: ArtifactRunDetail }) {
  if (!detail.graderReport) return <section className="empty-panel warning"><h3>Outcome chưa xác định</h3><p>Chưa có grader report. Kết quả từ lời agent hoặc test do agent chạy không được dùng để suy ra outcome.</p>{detail.error && <pre>{detail.error}</pre>}</section>
  return <section className="evaluation-report"><h3>{detail.outcome === 'resolved' ? 'Resolved by official evaluator' : detail.outcome === 'unresolved' ? 'Unresolved by official evaluator' : 'Outcome chưa xác định'}</h3><p>Report được đọc từ artifact của evaluator.</p><dl><div><dt>Grader report</dt><dd>Available</dd></div><div><dt>Benchmark result</dt><dd>{detail.outcome?.toUpperCase() ?? 'UNKNOWN'}</dd></div></dl><details><summary>Open grading evidence</summary><pre>{JSON.stringify(detail.graderReport, null, 2)}</pre></details></section>
}
