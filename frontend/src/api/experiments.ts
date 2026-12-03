export type PilotMessage = {
  index: number; role: string; content: string; commands: string[]
  returncode: number | null; timestamp: string | null
}
export type PilotMetrics = {
  resolved: boolean; f2p_pass: number; f2p_fail: number; p2p_pass: number; p2p_fail: number
  input_tokens: number; cached_input_tokens: number; output_tokens: number
  model_cost_usd: number; model_steps: number; tool_actions: number; agent_wall_seconds: number
  agent_test_invocations: number; exit_status: string
}
export type PilotRun = {
  id: 'control' | 'treatment'; label: string; metrics: PilotMetrics
  evaluator: Record<string, unknown> | null
  skillEvidence: { provided: boolean; exposed_in_initial_system_message: boolean; accessed: boolean; behavior_status: string }
  config: Record<string, unknown>; messageCount: number; messages: PilotMessage[]; startedAt: string; patch: string
}
export type PilotExperimentSummary = {
  id: string; name: string; objective: string; benchmark: string; instanceId: string
  metadataSource: string
  datasetRevision: string | null
  agent: string; model: string; skill: string; startedAt: string; cost: number
  runs: Array<{ id: string; resolved: boolean; cost: number }>; source: string
}
export type Phase = { phase: string; messageIndices: number[]; note: string }
export type Assessment = { id: string; status: string; applicability: string; dependency?: string; evidence: number[]; reason: string }
export type PilotExperiment = Omit<PilotExperimentSummary, 'runs'> & {
  runs: { control: PilotRun; treatment: PilotRun }
  nonSkillConfigEqual: boolean; evaluatorVersion: unknown
  annotations: {
    method: string; source: string; phases: { control: Phase[]; treatment: Phase[] }
    firstSourceEdit: { control: number; treatment: number }
    sourceEditMessages: { control: number[]; treatment: number[] }
    instructionAssessments: Assessment[]; controlInstructionAssessments: null
    automatedBehaviorChecks: string
  }
  instructionCatalog: Array<{ id: string; instruction: string; location: string; applicability: string }>
  skillText: string; packageFiles: string[]; artifacts: Array<{ key: string; path: string; available: boolean }>; report: string
}

async function get<T>(url: string): Promise<T> {
  let response: Response
  try { response = await fetch(url) } catch { throw new Error('Không kết nối được Console API. Hãy chạy scripts/start_console_ui.ps1 rồi tải lại trang.') }
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { error?: string }
    if (response.status === 502) throw new Error('HTTP 502: Vite không kết nối được Console API ở 127.0.0.1:8765. Kiểm tra API đang chạy và cổng proxy.')
    throw new Error(body.error || `HTTP ${response.status}`)
  }
  return response.json() as Promise<T>
}

export async function fetchExperiments() {
  const value = await get<{ experiments: PilotExperimentSummary[] }>('/api/experiments')
  return value.experiments
}
export function fetchExperiment(id: string) {
  return get<PilotExperiment>(`/api/experiments/${encodeURIComponent(id)}`)
}
export function artifactUrl(id: string, key: string) {
  return `/api/experiments/${encodeURIComponent(id)}/artifacts/${encodeURIComponent(key)}`
}
