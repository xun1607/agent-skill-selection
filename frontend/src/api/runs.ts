import type { ArtifactRunDetail, ArtifactRunSummary } from '../domain/types'

async function readJson<T>(response: Response): Promise<T> {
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
