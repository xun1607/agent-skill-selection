import { benchmarkFor, conditionKind, formatCost, runScenarioDetails, skillVersion, statusAxes } from '../domain/runPresentation'
import { agents } from '../mocks/data'
import { useConsole } from '../state/ConsoleContext'

export function CompareScreen() {
  const { comparisonRuns, openComparisonEvidence, setScreen, setNotice } = useConsole()
  if (comparisonRuns.length !== 2) return <div className="empty-panel"><h3>Select exactly two runs</h3><p>Return to History to choose the comparison pair.</p></div>
  const [left, right] = comparisonRuns
  const leftBenchmark = benchmarkFor(left), rightBenchmark = benchmarkFor(right)
  const leftStatus = statusAxes(left.scenario), rightStatus = statusAxes(right.scenario)
  const leftUsage = runScenarioDetails[left.scenario], rightUsage = runScenarioDetails[right.scenario]
  const rows = [
    { group: 'Benchmark identity', label: 'Benchmark / split', left: `${leftBenchmark.name} · ${leftBenchmark.split}`, right: `${rightBenchmark.name} · ${rightBenchmark.split}`, key: 'benchmark' },
    { label: 'Task', left: left.config.taskId, right: right.config.taskId, key: 'task' }, { label: 'Revision', left: leftBenchmark.revision, right: rightBenchmark.revision, key: 'revision' },
    { group: 'Configuration', label: 'Agent', left: agents[left.config.agent].label, right: agents[right.config.agent].label, key: 'agent' }, { label: 'Requested model', left: left.config.model, right: right.config.model, key: 'model' },
    { label: 'Skill condition', left: conditionKind(left.condition), right: conditionKind(right.condition), key: 'condition' }, { label: 'Skill / version', left: skillVersion(left), right: skillVersion(right), key: 'skill' },
    { label: 'Repetition', left: String(left.repetition), right: String(right.repetition), key: 'repetition' }, { label: 'Time budget', left: `${left.config.timeLimit}s`, right: `${right.config.timeLimit}s`, key: 'time-budget' },
    { label: 'API cost budget', left: `$${left.config.costLimit.toFixed(2)}`, right: `$${right.config.costLimit.toFixed(2)}`, key: 'cost-budget' },
    { group: 'Status axes', label: 'Execution', left: leftStatus.execution, right: rightStatus.execution, key: 'execution' }, { label: 'Termination', left: leftStatus.termination, right: rightStatus.termination, key: 'termination' },
    { label: 'Grader', left: leftStatus.grader, right: rightStatus.grader, key: 'grader' }, { label: 'Outcome', left: leftStatus.outcome, right: rightStatus.outcome, key: 'outcome' },
    { group: 'Resources', label: 'API cost', left: formatCost(leftUsage.cost), right: formatCost(rightUsage.cost), key: 'cost' }, { label: 'Elapsed time', left: `${leftUsage.elapsed}s`, right: `${rightUsage.elapsed}s`, key: 'time' },
  ]
  const confounders = [left.config.taskId !== right.config.taskId ? 'task' : '', left.config.benchmarkId !== right.config.benchmarkId || leftBenchmark.revision !== rightBenchmark.revision ? 'benchmark/revision' : '', left.config.agent !== right.config.agent ? 'agent' : '', left.config.model !== right.config.model ? 'model' : '', left.repetition !== right.repetition ? 'repetition' : '', left.config.timeLimit !== right.config.timeLimit ? 'time budget' : '', left.config.costLimit !== right.config.costLimit ? 'API cost budget' : ''].filter(Boolean)

  return <div className="compare-panel"><div className="compare-heading"><button className="back-link" type="button" onClick={() => { setScreen('history'); setNotice('') }}>← Back to History</button><span>Descriptive comparison · exactly two mock runs</span></div>
    {confounders.length > 0 ? <div className="comparison-warning"><strong>Configurations also differ in: {confounders.join(', ')}.</strong><span>Observed result differences cannot be attributed only to the skill condition.</span></div> : <div className="comparison-note">No listed confounder outside the skill condition was found. A single run pair still does not establish a causal skill effect.</div>}
    <div className="compare-table-wrap"><table className="compare-table"><thead><tr><th>Field</th><th><span>Run A</span><strong>{left.config.name}</strong><small>{left.id}</small></th><th><span>Run B</span><strong>{right.config.name}</strong><small>{right.id}</small></th></tr></thead><tbody>{rows.map((row) => { const different = row.left !== row.right; return <tr key={row.key} className={row.group ? 'group-start' : ''}><th>{row.group && <span>{row.group}</span>}{row.label}</th><td className={different ? 'different' : ''}>{row.left}</td><td className={different ? 'different' : ''}>{row.right}</td></tr> })}<tr className="group-start evidence-row"><th><span>Evidence</span>Open run evidence</th><td><button type="button" onClick={() => openComparisonEvidence(left, 'evaluation')}>Evaluation</button><button type="button" onClick={() => openComparisonEvidence(left, 'changes')}>Patch</button><button type="button" onClick={() => openComparisonEvidence(left, 'activity')}>Activity</button></td><td><button type="button" onClick={() => openComparisonEvidence(right, 'evaluation')}>Evaluation</button><button type="button" onClick={() => openComparisonEvidence(right, 'changes')}>Patch</button><button type="button" onClick={() => openComparisonEvidence(right, 'activity')}>Activity</button></td></tr></tbody></table></div>
  </div>
}
