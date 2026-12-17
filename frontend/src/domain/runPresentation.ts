import { benchmarks } from '../mocks/data'
import type { ActivityEvent, MockRun, RunScenario } from './types'

export const runScenarioLabels: Record<RunScenario, string> = {
  configured: 'Configured',
  running: 'Agent running',
  grading: 'Official grading',
  resolved: 'Resolved',
  unresolved: 'Unresolved',
  'grader-error': 'Grader error',
  'launch-error': 'Launch error',
  'infra-error': 'Infrastructure error',
  unknown: 'Outcome unknown',
}

export const runScenarioDetails: Record<RunScenario, { elapsed: number; cost: number | null; updated: string }> = {
  configured: { elapsed: 0, cost: null, updated: '—' },
  running: { elapsed: 184, cost: 0.18, updated: '10:24:18' },
  grading: { elapsed: 425, cost: 0.43, updated: '10:28:21' },
  resolved: { elapsed: 511, cost: 0.46, updated: '10:29:47' },
  unresolved: { elapsed: 498, cost: 0.41, updated: '10:29:34' },
  'grader-error': { elapsed: 472, cost: 0.39, updated: '10:29:08' },
  'launch-error': { elapsed: 0, cost: null, updated: '—' },
  'infra-error': { elapsed: 12, cost: null, updated: '10:21:12' },
  unknown: { elapsed: 0, cost: null, updated: '—' },
}

export function formatCost(value: number | null) {
  return value === null ? 'Not available' : `$${value.toFixed(2)}`
}

export function isFinished(scenario: RunScenario) {
  return ['resolved', 'unresolved', 'grader-error', 'infra-error'].includes(scenario)
}

export function historyStage(scenario: RunScenario) {
  if (scenario === 'running') return 'Agent running'
  if (scenario === 'grading') return 'Grading'
  if (scenario === 'infra-error') return 'Infrastructure error'
  return 'Finished'
}

export function historyResult(scenario: RunScenario) {
  if (scenario === 'resolved') return 'Resolved'
  if (scenario === 'unresolved') return 'Unresolved'
  if (scenario === 'grader-error' || scenario === 'infra-error') return 'Unknown'
  return 'Not available'
}

export function conditionKind(condition: string) {
  return condition.startsWith('Fixed skill') ? 'Fixed skill' : 'No external skill'
}

export function formatMockDate(value: string) {
  return new Intl.DateTimeFormat('en-GB', {
    day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false,
  }).format(new Date(value))
}

export function benchmarkFor(run: MockRun) {
  return benchmarks.find((item) => item.id === run.config.benchmarkId) ?? benchmarks[0]
}

export function statusAxes(scenario: RunScenario) {
  if (scenario === 'resolved') return { execution: 'VALID', termination: 'COMPLETED', grader: 'COMPLETED', outcome: 'SUCCESS' }
  if (scenario === 'unresolved') return { execution: 'VALID', termination: 'COMPLETED', grader: 'COMPLETED', outcome: 'FAILURE' }
  if (scenario === 'grader-error') return { execution: 'VALID', termination: 'COMPLETED', grader: 'ERROR', outcome: 'UNKNOWN' }
  if (scenario === 'infra-error') return { execution: 'INVALID_INFRA', termination: 'TOOL_EXEC_ERROR', grader: 'NOT_RUN', outcome: 'UNKNOWN' }
  if (scenario === 'grading') return { execution: 'VALID', termination: 'COMPLETED', grader: 'RUNNING', outcome: 'UNKNOWN' }
  return { execution: 'UNKNOWN', termination: 'UNKNOWN', grader: 'NOT_RUN', outcome: 'UNKNOWN' }
}

export function skillVersion(run: MockRun) {
  return run.condition.startsWith('Fixed skill · ')
    ? run.condition.replace('Fixed skill · ', '')
    : 'Not applicable'
}

export function activityFor(run: MockRun): ActivityEvent[] {
  if (run.scenario === 'infra-error') {
    return [
      { time: '10:21:00', kind: 'Environment', title: 'Preparing isolated workspace', detail: 'The harness started environment preparation for this run.' },
      {
        time: '10:21:12', kind: 'Infrastructure error', title: 'Workspace image could not be started',
        detail: 'Agent execution did not begin. This run cannot be used to judge agent capability.',
        output: 'mock runtime error: container image unavailable\nexit_code: 125',
      },
    ]
  }

  const events: ActivityEvent[] = [
    { time: '10:21:00', kind: 'Environment', title: 'Workspace ready', detail: 'Fresh task workspace prepared from the pinned mock revision.' },
  ]
  if (run.condition.startsWith('Fixed skill')) {
    events.push({
      time: '10:21:04', kind: 'Skill', title: 'Fixed skill loaded', detail: run.condition.replace('Fixed skill · ', ''),
      output: 'Mock evidence: pinned skill content attached to the agent input.',
    })
  }
  events.push(
    { time: '10:21:08', kind: 'Agent message', title: 'Agent started task investigation', detail: 'Public agent message captured by the mock runtime.' },
    {
      time: '10:21:18', kind: 'Tool call', title: 'Read validator implementation',
      detail: 'Opened django/core/validators.py and related tests.',
      output: 'mock tool output\nFound ValidationError construction in two validator branches.',
    },
    {
      time: '10:22:06', kind: 'Change', title: 'Updated validator error parameters',
      detail: 'One tracked file changed from the base snapshot.',
      diff: '- raise ValidationError(message)\n+ raise ValidationError(message, params={"value": value})',
    },
    {
      time: '10:23:10', kind: 'Agent test', title: 'Agent ran targeted tests',
      detail: 'Workspace test activity; this is not official benchmark grading.',
      output: 'pytest tests/validators/test_email.py -q\n8 passed in 2.14s',
    },
  )

  if (run.scenario === 'running') {
    events.push({ time: '10:24:18', kind: 'Tool call', title: 'Running broader regression tests…', detail: 'Command is still active in this mock scenario.' })
    return events
  }
  events.push(
    { time: '10:26:42', kind: 'Agent', title: 'Patch submitted', detail: 'Agent activity ended and the workspace snapshot was frozen.' },
    { time: '10:27:01', kind: 'Official grading', title: 'Benchmark evaluator started', detail: 'Independent grading is separate from tests run by the agent.' },
  )
  if (run.scenario === 'grading') return events
  if (run.scenario === 'grader-error') {
    events.push({
      time: '10:29:08', kind: 'Grader error', title: 'Evaluator report was not created',
      detail: 'Task outcome remains unknown because official grading did not complete.',
      output: 'mock grader log\nReport file missing after evaluator exit_code=2',
    })
    return events
  }
  events.push({
    time: run.scenario === 'resolved' ? '10:29:47' : '10:29:34', kind: 'Official grading',
    title: run.scenario === 'resolved' ? 'Evaluator concluded: resolved' : 'Evaluator concluded: unresolved',
    detail: run.scenario === 'resolved' ? 'All required benchmark checks passed.' : 'At least one required benchmark check failed.',
    output: run.scenario === 'resolved' ? 'mock evaluator report\nresolved: true\nrequired checks: 12 passed' : 'mock evaluator report\nresolved: false\n11 passed, 1 failed',
  })
  return events
}
