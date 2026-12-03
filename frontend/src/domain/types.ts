export type Screen = 'configure' | 'review' | 'run' | 'history' | 'compare' | 'experiment'
export type Scenario = 'T01' | 'T02' | 'T03'
export type RunScenario = 'configured' | 'running' | 'grading' | 'resolved' | 'unresolved' | 'grader-error' | 'launch-error' | 'infra-error' | 'unknown'
export type RunTab = 'activity' | 'changes' | 'evaluation' | 'config'

export type Task = {
  id: string
  name: string
  description: string
  grading: string
}

export type Benchmark = {
  id: string
  name: string
  split: string
  revision: string
  tasks: Task[]
}

export type Draft = {
  name: string
  objective: string
  benchmarkId: string
  taskId: string
  agent: string
  model: string
  connection: string
  noSkill: boolean
  fixedSkill: boolean
  skill: string
  timeLimit: number
  costLimit: number
  stepLimit: number
  repetitions: number
}

export type MockRun = {
  id: string
  experimentId: string
  createdAt: string
  condition: string
  repetition: number
  scenario: RunScenario
  config: Draft
}

export type SavedDraft = {
  id: string
  savedAt: string
  config: Draft
}

export type HistoryFilters = {
  query: string
  model: string
  agent: string
  condition: string
  task: string
}

export type ActivityEvent = {
  time: string
  kind: string
  title: string
  detail: string
  output?: string
  diff?: string
}

export type AgentDefinition = {
  label: string
  model: string
  connection: string
}

export type ArtifactRunSummary = {
  id: string
  createdAt: string | null
  updatedAt: string | null
  state: string | null
  outcome: 'resolved' | 'unresolved' | null
  taskId: string | null
  instanceId: string | null
  taskDescription: string | null
  benchmark: string | null
  benchmarkVariant: string | null
  split: string | null
  revision: string | null
  agent: string | null
  model: string | null
  condition: string | null
  costLimit: number | null
  requestedTimeLimitSeconds: number | null
  timeLimitEnforced: boolean
  cost: number | null
  modelRequests: number | null
  inputTokens: number | null
  outputTokens: number | null
  totalTokens: number | null
  elapsedSeconds: number | null
  hasTrajectory: boolean
  hasPatch: boolean
  hasGraderReport: boolean
}

export type ArtifactActivity = {
  step: number | null
  role: string | null
  commands: string[]
  returncode: number | null
  content: string
}

export type ArtifactRunDetail = ArtifactRunSummary & {
  activity: ArtifactActivity[]
  patch: string | null
  trajectorySummary: Record<string, string | number | null>
  graderReport: Record<string, unknown> | null
  error: string | null
}
