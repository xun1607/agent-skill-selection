import { useEffect, useMemo, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { artifactUrl, fetchExperiment, type PilotExperiment, type PilotMessage } from '../api/experiments'
import { useConsole } from '../state/ConsoleContext'

type Tab = 'overview' | 'phases' | 'adherence' | 'trajectory' | 'artifacts'
type Arm = 'control' | 'treatment'
const tabs: Array<[Tab, string]> = [['overview', 'Overview'], ['phases', 'Phase Analysis'], ['adherence', 'Skill Adherence'], ['trajectory', 'Trajectory Viewer'], ['artifacts', 'Artifacts']]
const phases = ['Investigation', 'Root cause analysis', 'Reproduction', 'Implementation', 'Verification', 'Submission']
const statusNames: Record<string, string> = {
  observed: 'Observed', partially_observed: 'Partially observed', not_observed: 'Not observed',
  not_applicable: 'Not applicable', unresolved_dependency: 'Dependency unavailable', unclear: 'Unclear',
}
function number(value: number | undefined | null) { return value == null ? '—' : value.toLocaleString() }
function money(value: number | undefined | null) { return value == null ? '—' : `$${value.toFixed(5)}` }
function outcome(value: boolean) { return value ? 'Resolved' : 'Unresolved' }

function MessageCard({ message, highlighted }: { message: PilotMessage; highlighted?: boolean }) {
  return <details id={`message-${message.index}`} className={`trajectory-message ${highlighted ? 'highlighted' : ''}`} open={highlighted}>
    <summary><span className={`role-pill role-${message.role}`}>{message.role}</span><strong>message[{message.index}]</strong>{message.commands.length > 0 && <span>{message.commands.length} command(s)</span>}{message.returncode !== null && <span>exit {message.returncode}</span>}</summary>
    {message.commands.map((command, index) => <pre className="message-command" key={index}>{command}</pre>)}
    {message.content && <pre className="message-content">{message.content}</pre>}
  </details>
}

export function ExperimentDetailScreen() {
  const { selectedExperimentId, setScreen } = useConsole()
  const [experiment, setExperiment] = useState<PilotExperiment | null>(null)
  const [error, setError] = useState('')
  const [tab, setTab] = useState<Tab>('overview')
  const [arm, setArm] = useState<Arm>('treatment')
  const [target, setTarget] = useState<number | null>(null)
  const [selectedPhase, setSelectedPhase] = useState<{ arm: Arm; index: number } | null>(null)
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [instructionSearch, setInstructionSearch] = useState('')
  const [artifactText, setArtifactText] = useState('')
  const [artifactName, setArtifactName] = useState('')
  const messageArea = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!selectedExperimentId) return
    void fetchExperiment(selectedExperimentId).then(setExperiment).catch((reason: Error) => setError(reason.message))
  }, [selectedExperimentId])

  const jump = (selectedArm: Arm, index: number) => {
    setArm(selectedArm); setTarget(index); setRole('all'); setSearch(''); setTab('trajectory')
    window.setTimeout(() => messageArea.current?.querySelector(`#message-${index}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 100)
  }

  const messages = useMemo(() => {
    const rows = experiment?.runs[arm].messages ?? []
    return rows.filter((message) => (role === 'all' || message.role === role)
      && (!search || [message.content, ...message.commands, String(message.index)].join(' ').toLowerCase().includes(search.toLowerCase())))
  }, [experiment, arm, role, search])

  if (!selectedExperimentId) return <div className="empty-panel">Chọn một experiment trong History.</div>
  if (error) return <div className="empty-panel warning"><h2>Không đọc được pilot</h2><p>{error}</p><button className="secondary" onClick={() => setScreen('history')}>Về History</button></div>
  if (!experiment) return <div className="empty-panel">Đang đọc trajectory và evaluator artifacts…</div>
  const control = experiment.runs.control
  const treatment = experiment.runs.treatment
  const agentConfig = control.config.agent as { step_limit?: number; cost_limit?: number } | undefined
  const selectedSegment = selectedPhase ? experiment.annotations.phases[selectedPhase.arm][selectedPhase.index] : null

  return <div className="experiment-detail">
    <div className="experiment-detail-head"><button className="back-link" onClick={() => setScreen('history')}>← Experiment History</button><div><h2>{experiment.name}</h2><p>{experiment.objective}</p><small>{experiment.id} · {experiment.instanceId} · {experiment.startedAt}</small></div></div>
    <nav className="experiment-tabs" aria-label="Experiment detail tabs">{tabs.map(([key, title]) => <button key={key} type="button" className={tab === key ? 'active' : ''} onClick={() => setTab(key)}>{title}</button>)}</nav>

    {tab === 'overview' && <div className="experiment-tab-content">
      <section className="research-card"><h3>Experimental design</h3><div className="design-grid"><div><span>Fixed variables</span><strong>{experiment.benchmark} · {experiment.instanceId}</strong><p>{experiment.agent} · {experiment.model} · max {number(agentConfig?.step_limit)} steps · {money(agentConfig?.cost_limit)}/run nominal cost limit.</p><p>Dataset snapshot: <code>{experiment.datasetRevision ?? 'unknown'}</code></p></div><div><span>Intended difference</span><strong>Fixed skill package</strong><p>Control: no external skill. Treatment: entire SKILL.md appended to initial system message; package resources placed in container.</p></div></div><p>Non-skill serialized configuration equal: <strong>{experiment.nonSkillConfigEqual ? 'Yes' : 'No / unknown'}</strong>. This single pair does not establish a causal effect of the skill.</p><p className="source-note">{experiment.metadataSource}</p></section>
      <section><h3>Agent execution and independent evaluator</h3><div className="metric-table-wrap"><table className="metric-table"><thead><tr><th>Measure</th><th>Control</th><th>Treatment</th></tr></thead><tbody>
        {([
          ['Independent evaluator', outcome(control.metrics.resolved), outcome(treatment.metrics.resolved)],
          ['FAIL_TO_PASS', `${control.metrics.f2p_pass} pass · ${control.metrics.f2p_fail} fail`, `${treatment.metrics.f2p_pass} pass · ${treatment.metrics.f2p_fail} fail`],
          ['PASS_TO_PASS', `${control.metrics.p2p_pass} pass · ${control.metrics.p2p_fail} fail`, `${treatment.metrics.p2p_pass} pass · ${treatment.metrics.p2p_fail} fail`],
          ['Input tokens (incl. cached)', number(control.metrics.input_tokens), number(treatment.metrics.input_tokens)],
          ['Cached input tokens', number(control.metrics.cached_input_tokens), number(treatment.metrics.cached_input_tokens)],
          ['Output tokens', number(control.metrics.output_tokens), number(treatment.metrics.output_tokens)],
          ['API calls', number(control.metrics.model_steps), number(treatment.metrics.model_steps)],
          ['Agent wall time', `${control.metrics.agent_wall_seconds.toFixed(2)}s`, `${treatment.metrics.agent_wall_seconds.toFixed(2)}s`],
          ['Agent test invocations', number(control.metrics.agent_test_invocations), number(treatment.metrics.agent_test_invocations)],
          ['Source edit messages (manual annotation)', number(experiment.annotations.sourceEditMessages.control.length), number(experiment.annotations.sourceEditMessages.treatment.length)],
          ['Shell actions', number(control.metrics.tool_actions), number(treatment.metrics.tool_actions)],
          ['Recorded model cost', money(control.metrics.model_cost_usd), money(treatment.metrics.model_cost_usd)],
          ['Agent exit reason', control.metrics.exit_status, treatment.metrics.exit_status],
        ] as Array<[string, string, string]>).map(([label, c, t]) => <tr key={label}><th>{label}</th><td>{c}</td><td>{t}</td></tr>)}
      </tbody></table></div><p className="source-note">Metrics: analysis_summary.json derived from raw trajectories; F2P/P2P and verdict: independent SWE-bench evaluator. Agent local tests are separate. Control's run-level “ambiguous failure” classifier was a false positive; its evaluator parsed all 52 target outcomes.</p></section>
      <section><h3>Skill exposure evidence</h3><div className="exposure-grid">{([control, treatment] as const).map((run) => <div className="research-card" key={run.id}><strong>{run.label}</strong><dl><dt>Provided</dt><dd>{String(run.skillEvidence.provided)}</dd><dt>Initial system message</dt><dd>{String(run.skillEvidence.exposed_in_initial_system_message)}</dd><dt>Explicit package file access</dt><dd>{String(run.skillEvidence.accessed)}</dd><dt>Automated behavior status</dt><dd>{run.skillEvidence.behavior_status}</dd></dl></div>)}</div><p className="source-note">Treatment không mở riêng SKILL.md vẫn đã được cung cấp toàn bộ nội dung trong system message. “Provided” không chứng minh agent làm theo instruction.</p></section>
    </div>}

    {tab === 'phases' && <div className="experiment-tab-content"><div className="analysis-disclaimer">Preliminary manual phase annotation từ trajectory; chưa phải latent phase modeling. Các phase có thể lặp lại và không có duration chính xác.</div>
      <div className="phase-columns">{(['control', 'treatment'] as const).map((selectedArm) => <section key={selectedArm}><h3>{experiment.runs[selectedArm].label}</h3><div className="phase-sequence">{experiment.annotations.phases[selectedArm].map((segment, index) => <button key={index} className={`phase-chip phase-${phases.indexOf(segment.phase)} ${selectedPhase?.arm === selectedArm && selectedPhase.index === index ? 'selected' : ''}`} onClick={() => setSelectedPhase({ arm: selectedArm, index })}><span>{segment.phase}</span><small>{segment.messageIndices.map((n) => `[${n}]`).join(' ')}</small></button>)}</div><p className="source-note">First source edit: <button className="inline-link" onClick={() => jump(selectedArm, experiment.annotations.firstSourceEdit[selectedArm])}>message[{experiment.annotations.firstSourceEdit[selectedArm]}]</button></p></section>)}</div>
      {selectedPhase && selectedSegment && <section className="phase-evidence"><h3>{selectedPhase.arm} · {selectedSegment.phase}</h3><p>{selectedSegment.note}</p><div className="evidence-buttons">{selectedSegment.messageIndices.map((index) => <button className="secondary compact" key={index} onClick={() => jump(selectedPhase.arm, index)}>Open message[{index}]</button>)}</div></section>}
      <p className="source-note">Treatment pre-edit reproduction at [22–23] returned “1 skipped”; it did not establish a failing test.</p>
    </div>}

    {tab === 'adherence' && <div className="experiment-tab-content"><div className="analysis-disclaimer">Manual treatment audit from pair_001_report.md. Control: Not assessed. Automated behavior checks: {experiment.annotations.automatedBehaviorChecks}. No aggregate adherence score.</div>
      <div className="adherence-controls"><input aria-label="Search instruction" placeholder="Search ID or instruction" value={instructionSearch} onChange={(event) => setInstructionSearch(event.target.value)} /><select aria-label="Assessment status" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="all">All statuses</option>{Object.entries(statusNames).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></div>
      <div className="instruction-list">{experiment.annotations.instructionAssessments.filter((row) => (statusFilter === 'all' || row.status === statusFilter) && (!instructionSearch || `${row.id} ${experiment.instructionCatalog.find((item) => item.id === row.id)?.instruction ?? ''}`.toLowerCase().includes(instructionSearch.toLowerCase()))).map((row) => { const instruction = experiment.instructionCatalog.find((item) => item.id === row.id); return <details className="instruction-row" key={row.id}><summary><strong>{row.id}</strong><span>{instruction?.instruction ?? 'Instruction unavailable'}</span><b className={`status-${row.status}`}>{statusNames[row.status] ?? row.status}</b></summary><div><p><strong>Why:</strong> {row.reason}</p><p><strong>Applicability:</strong> {row.applicability} · <strong>Catalog location:</strong> {instruction?.location ?? '—'}</p>{row.dependency && <p><strong>Dependency:</strong> {row.dependency}</p>}<p><strong>Method:</strong> manual audit · <strong>Control:</strong> Not assessed</p><div className="evidence-buttons">{row.evidence.map((index) => <button className="secondary compact" key={index} onClick={() => jump('treatment', index)}>Treatment message[{index}]</button>)}</div></div></details> })}</div>
      <details className="skill-original"><summary>View original SKILL.md</summary><pre>{experiment.skillText}</pre></details>
    </div>}

    {tab === 'trajectory' && <div className="experiment-tab-content" ref={messageArea}><div className="analysis-disclaimer">Full message sequence from retained trajectory, with sensitive strings redacted by the API. System message is available at message[0].</div><div className="trajectory-controls"><div className="condition-switch"><button className={arm === 'control' ? 'active' : ''} onClick={() => { setArm('control'); setTarget(null) }}>Control</button><button className={arm === 'treatment' ? 'active' : ''} onClick={() => { setArm('treatment'); setTarget(null) }}>Treatment</button></div><select aria-label="Filter by role" value={role} onChange={(event) => setRole(event.target.value)}><option value="all">All roles</option>{['system', 'user', 'assistant', 'tool', 'exit'].map((item) => <option key={item}>{item}</option>)}</select><input aria-label="Search trajectory" placeholder="Search message or command" value={search} onChange={(event) => setSearch(event.target.value)} /></div><p className="source-note">{messages.length} / {experiment.runs[arm].messageCount} messages · First source edit: message[{experiment.annotations.firstSourceEdit[arm]}].</p>
      <div className="trajectory-list">{messages.map((message) => <MessageCard key={`${arm}-${message.index}`} message={message} highlighted={message.index === target} />)}</div>
      <a className="secondary artifact-link" href={artifactUrl(experiment.id, `${arm}-trajectory`)}>Download redacted trajectory JSON</a>
    </div>}

    {tab === 'artifacts' && <div className="experiment-tab-content"><p className="source-note">Raw pilot files remain unchanged. JSON/text downloads are redacted by the API; ZIP is the retained skill package.</p><div className="artifact-list">{experiment.artifacts.map((item) => <div className="artifact-row" key={item.key}><span><strong>{item.key}</strong><small>{item.path}</small></span><div>{item.available && item.key !== 'skill-package' && <button className="secondary compact" onClick={() => { void fetch(artifactUrl(experiment.id, item.key)).then((response) => response.text()).then((text) => { setArtifactName(item.key); setArtifactText(text) }).catch(() => { setArtifactName(item.key); setArtifactText('Không đọc được artifact.') }) }}>View</button>}{item.available && <a className="secondary compact artifact-link" href={artifactUrl(experiment.id, item.key)}>Download</a>}{!item.available && <span>Unavailable</span>}</div></div>)}</div>
      {artifactName && <section className="artifact-preview"><h3>{artifactName}</h3><pre>{artifactText}</pre></section>}
      <details className="skill-original"><summary>Pilot report (reference document)</summary><div className="markdown-report"><ReactMarkdown remarkPlugins={[remarkGfm]}>{experiment.report}</ReactMarkdown></div></details>
    </div>}
  </div>
}
