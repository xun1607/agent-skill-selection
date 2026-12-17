import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { fetchRun, fetchRuns, prepareRunConfig } from '../api/runs'
import type { ArtifactRunDetail, ArtifactRunSummary, Draft, HistoryFilters, MockRun, RunTab, SavedDraft, Scenario, Screen } from '../domain/types'
import { agents, benchmarks, initialDraft, scenarioDraft } from '../mocks/data'

function useConsoleState() {
  const directPilot = window.location.hash === '#experiment/pair_001_retry1'
  const [screen, setScreen] = useState<Screen>(directPilot ? 'experiment' : 'configure')
  const [selectedExperimentId, setSelectedExperimentId] = useState(directPilot ? 'pair_001_retry1' : '')
  const [configurationStep, setConfigurationStep] = useState<1 | 2 | 3>(1)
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
  const [preparingRun, setPreparingRun] = useState(false)
  const [activeTab, setActiveTab] = useState<RunTab>('activity')
  const [historyFilters, setHistoryFilters] = useState<HistoryFilters>({ query: '', model: '', agent: '', condition: '', task: '' })
  const sequence = useRef(1)

  useEffect(() => {
    const controller = new AbortController()
    fetchRuns(controller.signal)
      .then(setRuns)
      .catch((error: Error) => { if (error.name !== 'AbortError') setRunsError(error.message) })
      .finally(() => setRunsLoading(false))
    return () => controller.abort()
  }, [])

  const refreshSelectedRun = useCallback(async (runId = selectedRunId, signal?: AbortSignal) => {
    if (!runId) return null
    const detail = await fetchRun(runId, signal)
    setSelectedRunDetail(detail)
    setRuns((current) => current.map((run) => run.id === detail.id ? detail : run))
    return detail
  }, [selectedRunId])

  useEffect(() => {
    if (!selectedRunId) return
    const controller = new AbortController()
    fetchRun(selectedRunId, controller.signal)
      .then((detail) => { setSelectedRunDetail(detail); setRuns((current) => current.map((run) => run.id === detail.id ? detail : run)) })
      .catch((error: Error) => { if (error.name !== 'AbortError') setRunError(error.message) })
      .finally(() => setRunLoading(false))
    return () => controller.abort()
  }, [selectedRunId])

  useEffect(() => {
    const state = selectedRunDetail?.state
    const live = ['AGENT_QUEUED', 'AGENT_RUNNING', 'EVALUATOR_QUEUED', 'EVALUATOR_RUNNING'].includes(state ?? '')
    if (screen !== 'run' || !selectedRunId || !live) return
    const timer = window.setInterval(() => {
      refreshSelectedRun(selectedRunId).catch((error: Error) => setRunError(error.message))
    }, 2000)
    return () => window.clearInterval(timer)
  }, [screen, selectedRunId, selectedRunDetail?.state, refreshSelectedRun])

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
  const loadScenario = (next: Scenario) => { setScenario(next); setDraft(scenarioDraft(next)); setConfigurationStep(1); setScreen('configure'); setErrors(next === 'T02' ? { skill: 'Chọn một fixed skill trước khi xác nhận.' } : {}) }
  const changeBenchmark = (benchmarkId: string) => { setDraft((current) => ({ ...current, benchmarkId, taskId: '', name: current.taskId === 'pytest-dev__pytest-7236' ? 'New local no-skill run' : current.name, objective: current.taskId === 'pytest-dev__pytest-7236' ? '' : current.objective, noSkill: true, fixedSkill: false, skill: '' })); setNotice('') }
  const selectTask = (taskId: string) => {
    if (taskId === 'pytest-dev__pytest-7236') setDraft({ ...initialDraft })
    else setDraft((current) => ({ ...current, taskId, name: current.taskId === 'pytest-dev__pytest-7236' ? 'New local no-skill run' : current.name, objective: current.taskId === 'pytest-dev__pytest-7236' ? '' : current.objective, noSkill: true, fixedSkill: false, skill: '', timeLimit: 0 }))
    setErrors((current) => ({ ...current, taskId: '' }))
  }
  const changeAgent = (agentId: keyof typeof agents) => { const next = agents[agentId]; setDraft((current) => ({ ...current, agent: agentId, model: next.model, connection: next.connection })) }
  const goToConfigurationStep = (next: 1 | 2 | 3) => {
    if (next > 1) {
      const stepErrors: Record<string, string> = {}
      if (!draft.name.trim()) stepErrors.name = 'Nhập tên experiment.'
      if (!draft.taskId) stepErrors.taskId = 'Chọn một task.'
      if (Object.keys(stepErrors).length) { setErrors((current) => ({ ...current, ...stepErrors })); setConfigurationStep(1); return }
    }
    setConfigurationStep(next)
  }
  const validate = () => {
    const next: Record<string, string> = {}
    if (!draft.name.trim()) next.name = 'Nhập tên experiment.'
    if (!draft.taskId) next.taskId = 'Chọn một task.'
    if (!draft.noSkill && !draft.fixedSkill) next.conditions = 'Chọn ít nhất một skill condition.'
    if (draft.fixedSkill && !draft.skill) next.skill = 'Chọn một fixed skill trước khi xác nhận.'
    if (draft.timeLimit < 0) next.timeLimit = 'Giới hạn thời gian không thể âm.'
    if (draft.costLimit <= 0) next.costLimit = 'Giới hạn API cost phải lớn hơn 0.'
    if (!Number.isInteger(draft.stepLimit) || draft.stepLimit <= 0) next.stepLimit = 'Step limit phải là số nguyên dương.'
    if (!Number.isInteger(draft.repetitions) || draft.repetitions <= 0) next.repetitions = 'Repetitions phải là số nguyên dương.'
    setErrors(next); return Object.keys(next).length === 0
  }
  const review = () => { if (validate()) { setScreen('review'); setNotice('') } else if (!draft.name.trim() || !draft.taskId) setConfigurationStep(1); else setConfigurationStep(3) }
  const saveMock = () => { const id = sequence.current++; setSavedDrafts((current) => [{ id: `local-draft-${id}`, savedAt: new Date().toISOString(), config: { ...draft } }, ...current]); setNotice('Đã lưu cấu hình trong phiên trình duyệt hiện tại.') }
  const runMock = () => setNotice('Launch agent chưa được nối trong bản này. Hãy dùng runner hiện có để tạo artifact.')
  const createRunConfiguration = async () => {
    if (draft.taskId === 'pytest-dev__pytest-7236') {
      setSelectedExperimentId('pair_001_retry1')
      setScreen('experiment')
      return
    }
    setPreparingRun(true)
    setNotice('')
    try {
      const prepared = await prepareRunConfig(draft)
      setRuns(await fetchRuns())
      setNotice(`Đã tạo cấu hình ${prepared.runId}; chưa launch agent.`)
      setScreen('history')
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Không tạo được cấu hình chạy.')
    } finally {
      setPreparingRun(false)
    }
  }
  const openHistoryRun = (run: ArtifactRunSummary) => { setRunLoading(true); setRunError(''); setSelectedRunDetail(null); setSelectedRunId(run.id); setActiveTab(run.hasGraderReport ? 'evaluation' : 'config'); setNotice(''); setScreen('run') }
  const openSavedDraft = (saved: SavedDraft) => { setDraft({ ...saved.config }); setConfigurationStep(1); setErrors({}); setScreen('configure') }

  return {
    screen, setScreen, selectedExperimentId, setSelectedExperimentId, configurationStep, goToConfigurationStep, scenario, draft, errors, notice, setNotice, runs, runsLoading, runsError,
    savedDrafts, selectedRun, selectedRunId, setSelectedRunId, selectedRunDetail, runLoading, runError, refreshSelectedRun,
    benchmark, task, totalRuns, totalCost, totalTime, plannedRuns, activeTab, setActiveTab,
    historyFilters, setHistoryFilters, updateDraft, loadScenario, changeBenchmark, selectTask, changeAgent,
    review, saveMock, runMock, createRunConfiguration, preparingRun, openHistoryRun, openSavedDraft,
    experimentRuns: [] as ArtifactRunSummary[], selectedRunEvents: [], followingLatest: false,
    setFollowingLatest: () => {}, newEventCount: 0, setNewEventCount: () => {},
    reuseConfiguration: () => {}, openComparePicker: () => {}, comparePickerOpen: false,
    setComparePickerOpen: () => {}, comparisonCandidateId: '', setComparisonCandidateId: () => {},
    confirmRunComparison: () => {}, setSelectedRunScenario: () => {}, compareIds: [] as string[],
    setCompareIds: () => {}, compareSelected: () => {}, comparisonRuns: [] as MockRun[],
    openComparisonEvidence: (...args: unknown[]) => { void args },
  }
}

export type ConsoleStore = ReturnType<typeof useConsoleState>
const ConsoleContext = createContext<ConsoleStore | null>(null)
export function ConsoleProvider({ children }: { children: ReactNode }) { return <ConsoleContext.Provider value={useConsoleState()}>{children}</ConsoleContext.Provider> }
// The hook must use the provider's private context.
// eslint-disable-next-line react-refresh/only-export-components
export function useConsole() { const value = useContext(ConsoleContext); if (!value) throw new Error('useConsole must be used inside ConsoleProvider'); return value }
