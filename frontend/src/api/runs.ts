import type { ArtifactRunDetail, ArtifactRunSummary, Draft } from '../domain/types'

async function readJson<T>(response: Response): Promise<T> {
  if (response.status === 502) throw new Error('HTTP 502: Vite không kết nối được Console API ở 127.0.0.1:8765. Chạy scripts/start_console_ui.ps1 và dùng đúng URL Vite hiển thị.')
  const body = await response.json().catch(() => ({})) as { error?: string }
  if (!response.ok) throw new Error(body.error || `HTTP ${response.status}`)
  return body as T
}

export async function fetchRuns(signal?: AbortSignal): Promise<ArtifactRunSummary[]> {
  const response = await fetch('/api/runs', { signal })
  const body = await readJson<{ runs: ArtifactRunSummary[] }>(response)
  return body.runs
}

export async function fetchRun(runId: string, signal?: AbortSignal): Promise<ArtifactRunDetail> {
  const response = await fetch(`/api/runs/${encodeURIComponent(runId)}`, { signal })
  return readJson<ArtifactRunDetail>(response)
}

export type PreparedRun = { runId: string; manifest: string; warnings: string[] }

export async function prepareRunConfig(draft: Draft): Promise<PreparedRun> {
  const response = await fetch('/api/run-configs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(draft),
  })
  return readJson<PreparedRun>(response)
}

export async function launchRun(runId: string, confirmedCostLimit: number) {
  const response = await fetch(`/api/runs/${encodeURIComponent(runId)}/launch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmedCostLimit }),
  })
  return readJson<{ runId: string; state: string }>(response)
}

export async function evaluateRun(runId: string) {
  const response = await fetch(`/api/runs/${encodeURIComponent(runId)}/evaluate`, { method: 'POST' })
  return readJson<{ runId: string; state: string }>(response)
}
