import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { fetchRun, fetchRuns } from '../api/runs'
import type { ArtifactRunDetail, ArtifactRunSummary, Draft, HistoryFilters, MockRun, RunTab, SavedDraft, Scenario, Screen } from '../domain/types'
import { agents, benchmarks, initialDraft, scenarioDraft } from '../mocks/data'

function useConsoleState() {
  const [screen, setScreen] = useState<Screen>('configure')
  const [scenario, setScenario] = useState<Scenario>('T01')
  const [draft, setDraft] = useState<Draft>(initialDraft)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [notice, setNotice] = useState('')
  const [runs, setRuns] = useState<ArtifactRunSummary[]>([])
  const [runsLoading, setRunsLoading] = useState(true)
  const [runsError, setRunsError] = useState('')
  const [savedDrafts, setSavedDrafts] = useState<SavedDraft[]>([])
  const [selectedRunId, setSelectedRunId] = useState('')
  const [selectedRunDetail, setSelectedRunDetail] = useState<ArtifactRunDetail | null>(null)
  const [runLoading, setRunLoading] = useState(false)
  const [runError, setRunError] = useState('')
  const [activeTab, setActiveTab] = useState<RunTab>('activity')
  const [historyFilters, setHistoryFilters] = useState<HistoryFilters>({ query: '', model: '', condition: '', stage: '', result: '' })
  const sequence = useRef(1)

  useEffect(() => {
    const controller = new AbortController()
    setRunsLoading(true)
    fetchRuns(controller.signal)
      .then(setRuns)
      .catch((error: Error) => { if (error.name !== 'AbortError') setRunsError(error.message) })
      .finally(() => setRunsLoading(false))
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!selectedRunId) { setSelectedRunDetail(null); return }
    const controller = new AbortController()
    setRunLoading(true)
    setRunError('')
    setSelectedRunDetail(null)
    fetchRun(selectedRunId, controller.signal)
      .then(setSelectedRunDetail)
      .catch((error: Error) => { if (error.name !== 'AbortError') setRunError(error.message) })
      .finally(() => setRunLoading(false))
    return () => controller.abort()
  }, [selectedRunId])

  const selectedRun = runs.find((run) => run.id === selectedRunId) ?? null
  const benchmark = benchmarks.find((item) => item.id === draft.benchmarkId) ?? benchmarks[0]
  const task = benchmark.tasks.find((item) => item.id === draft.taskId)
  const conditionCount = Number(draft.noSkill) + Number(draft.fixedSkill)
  const totalRuns = conditionCount * Math.max(0, draft.repetitions || 0)
  const totalCost = totalRuns * Math.max(0, draft.costLimit || 0)
  const totalTime = totalRuns * Math.max(0, draft.timeLimit || 0)
  const plannedRuns: Array<{ condition: string; repetition: number }> = []
  for (let repetition = 1; repetition <= draft.repetitions; repetition += 1) {
    if (draft.noSkill) plannedRuns.push({ condition: 'No external skill', repetition })
    if (draft.fixedSkill) plannedRuns.push({ condition: `Fixed skill · ${draft.skill}`, repetition })
  }

  const updateDraft = <K extends keyof Draft>(key: K, value: Draft[K]) => {
    setDraft((current) => ({ ...current, [key]: value }))
    setErrors((current) => ({ ...current, [key]: '' }))
    setNotice('')
  }
  const loadScenario = (next: Scenario) => { setScenario(next); setDraft(scenarioDraft(next)); setScreen('configure'); setErrors(next === 'T02' ? { skill: 'Chọn một fixed skill trước khi xác nhận.' } : {}) }
  const changeBenchmark = (benchmarkId: string) => { setDraft((current) => ({ ...current, benchmarkId, taskId: '' })); setNotice('Benchmark đã đổi; task cũ đã được bỏ.') }
  const changeAgent = (agentId: keyof typeof agents) => { const next = agents[agentId]; setDraft((current) => ({ ...current, agent: agentId, model: next.model, connection: next.connection })) }
  const validate = () => {
    const next: Record<string, string> = {}
    if (!draft.name.trim()) next.name = 'Nhập tên experiment.'
    if (!draft.taskId) next.taskId = 'Chọn một task.'
    if (!draft.noSkill && !draft.fixedSkill) next.conditions = 'Chọn ít nhất một skill condition.'
    if (draft.fixedSkill && !draft.skill) next.skill = 'Chọn một fixed skill trước khi xác nhận.'
    if (draft.timeLimit <= 0) next.timeLimit = 'Giới hạn thời gian phải lớn hơn 0.'
    if (draft.costLimit <= 0) next.costLimit = 'Giới hạn API cost phải lớn hơn 0.'
    if (!Number.isInteger(draft.repetitions) || draft.repetitions <= 0) next.repetitions = 'Repetitions phải là số nguyên dương.'
    setErrors(next); return Object.keys(next).length === 0
  }
  const review = () => { if (validate()) { setScreen('review'); setNotice('') } }
  const saveMock = () => { const id = sequence.current++; setSavedDrafts((current) => [{ id: `local-draft-${id}`, savedAt: new Date().toISOString(), config: { ...draft } }, ...current]); setNotice('Đã lưu cấu hình trong phiên trình duyệt hiện tại.') }
  const runMock = () => setNotice('Launch agent chưa được nối trong bản này. Hãy dùng runner hiện có để tạo artifact.')
  const openHistoryRun = (run: ArtifactRunSummary) => { setSelectedRunId(run.id); setActiveTab('activity'); setNotice(''); setScreen('run') }
  const openSavedDraft = (saved: SavedDraft) => { setDraft({ ...saved.config }); setScreen('configure') }

  return {
    screen, setScreen, scenario, draft, errors, notice, setNotice, runs, runsLoading, runsError,
    savedDrafts, selectedRun, selectedRunId, setSelectedRunId, selectedRunDetail, runLoading, runError,
    benchmark, task, totalRuns, totalCost, totalTime, plannedRuns, activeTab, setActiveTab,
    historyFilters, setHistoryFilters, updateDraft, loadScenario, changeBenchmark, changeAgent,
    review, saveMock, runMock, openHistoryRun, openSavedDraft,
    experimentRuns: [] as ArtifactRunSummary[], selectedRunEvents: [], followingLatest: false,
    setFollowingLatest: () => {}, newEventCount: 0, setNewEventCount: () => {},
    reuseConfiguration: () => {}, openComparePicker: () => {}, comparePickerOpen: false,
    setComparePickerOpen: () => {}, comparisonCandidateId: '', setComparisonCandidateId: () => {},
    confirmRunComparison: () => {}, setSelectedRunScenario: () => {}, compareIds: [] as string[],
    setCompareIds: () => {}, compareSelected: () => {}, comparisonRuns: [] as MockRun[],
    openComparisonEvidence: (..._args: unknown[]) => {},
  }
}

export type ConsoleStore = ReturnType<typeof useConsoleState>
const ConsoleContext = createContext<ConsoleStore | null>(null)
export function ConsoleProvider({ children }: { children: ReactNode }) { return <ConsoleContext.Provider value={useConsoleState()}>{children}</ConsoleContext.Provider> }
export function useConsole() { const value = useContext(ConsoleContext); if (!value) throw new Error('useConsole must be used inside ConsoleProvider'); return value }
