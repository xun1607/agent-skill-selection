export type TransferRun = {
  id: string; instanceId: string | null; repo: string | null; agent: string; model: string
  messages: number; toolCalls: number; paired: number; unknown: number; unknownComponents: number
  other: number; compound: number; notExecuted: number; hasPhaseTrial: boolean
}
export type TransferIndex = {
  inventoryCount: number; structurallyAuditableCount: number; parsedCount: number
  heldOutCompatibleCount: number; runs: TransferRun[]
  inventory: Array<{ path: string; sourceGroup: string; instanceId: string | null; repo: string | null; model: string; messages: number; toolCalls: number; status: 'parsed' | 'pilot_baseline' | 'held_out' | 'incomplete' }>
}
export type PhaseTrial = {
  phase_sequence: string[]; execution_status: string; outcome: string
  hypothesis_validation: string; evidence: string; uncertainty?: string
}
export type CanonicalEvent = {
  event_id: string; event_kind: string; assistant_message_index?: number; call_index?: number
  result_message_index?: number; tool_call_id?: string; pairing_status?: string; execution_status?: string
  command?: string; command_parts?: string[]; primary_operation?: string
  contained_operations_ordered?: string[]; matched_rule_ids?: string[]
  evidence: { returncode?: number; test_result?: string; caveats?: string[]; exit_status?: string; output_sha256?: string; observed_paths?: string[] }
  assistantText: string; observation: string; phaseTrial: PhaseTrial | null
}
export type TransferDetail = {
  id: string; instanceId: string | null; repo: string | null; agent: string; model: string
  sourcePath: string; sourceGroup: string; sourceSha256: string; rawStatus: string
  messageCount: number; diagnostics: Record<string, unknown>; events: CanonicalEvent[]
  phaseTrialStatus: string | null
  phaseTrialReasoning: Array<{ assistant_message_index: number; phase: string; evidence: string; hypothesis_validation: string }>
}

async function read<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { error?: string }
    if (response.status === 404) throw new Error('Console API đang chạy bản cũ, chưa có route trajectory-transfer. Đóng phiên UI/API cũ rồi chạy lại scripts/start_console_ui.ps1.')
    throw new Error(body.error || `HTTP ${response.status}`)
  }
  return response.json() as Promise<T>
}

export const fetchTransferIndex = () => read<TransferIndex>('/api/trajectory-transfer')
export const fetchTransferDetail = (id: string) => read<TransferDetail>(`/api/trajectory-transfer/${encodeURIComponent(id)}`)
