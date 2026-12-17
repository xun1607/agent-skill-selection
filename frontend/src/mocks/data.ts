import type { AgentDefinition, Benchmark, Draft, MockRun, SavedDraft, Scenario } from '../domain/types'

export const benchmarks: Benchmark[] = [
  {
    id: 'swebench-verified',
    name: 'SWE-bench Verified',
    split: 'test',
    revision: '78f471bf655a3137b2e8a75af1501690ec009ec3',
    tasks: [
      {
        id: 'pytest-dev__pytest-7236',
        name: 'Pilot: skipped unittest tearDown under --pdb',
        description: 'Kiểm tra lỗi unittest.TestCase.tearDown được gọi trên test bị skip khi dùng --pdb.',
        grading: 'Pilot đã được chấm bằng SWE-bench evaluator 5.0.2; mở Experiment History để xem kết quả thật.',
      },
      {
        id: 'django__django-13212',
        name: 'Validator error parameters',
        description: 'Sửa cách truyền tham số lỗi qua nhiều implementation và nhánh xử lý của Django validator.',
        grading: 'SWE-bench evaluator chạy test chính thức trên patch đã đóng băng và kết luận resolved hoặc unresolved.',
      },
      {
        id: 'matplotlib__matplotlib-25960',
        name: 'Subfigure spacing',
        description: 'Tái hiện và sửa lỗi khoảng cách subfigure, đồng thời kiểm tra hành vi layout liên quan.',
        grading: 'SWE-bench evaluator chạy bộ test của instance và lưu báo cáo grading độc lập với test do agent tự chạy.',
      },
    ],
  },
  {
    id: 'swebench-lite',
    name: 'SWE-bench Lite',
    split: 'dev',
    revision: 'Not loaded in this UI',
    tasks: [
      {
        id: 'marshmallow-code__marshmallow-1343',
        name: 'Localized schema bug',
        description: 'Sửa lỗi schema cục bộ dùng làm trường hợp tham chiếu đã giải được trong prototype.',
        grading: 'SWE-bench evaluator chấm patch bằng test của instance và trả kết luận benchmark.',
      },
    ],
  },
]

export const agents: Record<string, AgentDefinition> = {
  codex_cli: {
    label: 'Codex CLI',
    model: 'gpt-6-luna',
    connection: 'ChatGPT connection ·••• 4821',
  },
  mini_swe_agent: {
    label: 'mini-SWE-agent',
    model: 'openai/gpt-5.4-mini',
    connection: 'Provider API ·••• 9134',
  },
}

export const initialDraft: Draft = {
  name: 'Pilot pair 001 · Systematic Debugging',
  objective: 'Quan sát skill thay đổi quy trình debugging của coding agent như thế nào.',
  benchmarkId: 'swebench-verified',
  taskId: 'pytest-dev__pytest-7236',
  agent: 'mini_swe_agent',
  model: 'openai/gpt-5.4-mini',
  connection: 'Provider API (configured outside this UI)',
  noSkill: true,
  fixedSkill: true,
  skill: 'systematic-debugging',
  timeLimit: 0,
  costLimit: 3,
  stepLimit: 250,
  repetitions: 1,
}

export function scenarioDraft(scenario: Scenario): Draft {
  if (scenario === 'T02') {
    return { ...initialDraft, name: 'Fixed skill validation check', noSkill: false, fixedSkill: true, skill: '' }
  }
  if (scenario === 'T03') {
    return { ...initialDraft, name: 'Benchmark change check', benchmarkId: 'swebench-lite', taskId: '' }
  }
  return { ...initialDraft }
}

export const seededRuns: MockRun[] = [
  {
    id: 'mock-run-history-01', experimentId: 'mock-exp-verified-01', createdAt: '2026-11-19T10:29:47+07:00',
    condition: 'No external skill', repetition: 1, scenario: 'resolved', config: { ...initialDraft },
  },
  {
    id: 'mock-run-history-02', experimentId: 'mock-exp-verified-01', createdAt: '2026-11-19T10:29:34+07:00',
    condition: 'Fixed skill · systematic-verification@1.0.0', repetition: 1, scenario: 'unresolved', config: { ...initialDraft },
  },
  {
    id: 'mock-run-history-03', experimentId: 'mock-exp-mini-01', createdAt: '2026-11-18T16:42:08+07:00',
    condition: 'No external skill', repetition: 1, scenario: 'grader-error',
    config: {
      ...initialDraft,
      name: 'Mini agent grading smoke',
      taskId: 'matplotlib__matplotlib-25960',
      agent: 'mini_swe_agent',
      model: 'openai/gpt-5.4-mini',
      connection: 'Provider API ·••• 9134',
      fixedSkill: false,
      skill: '',
    },
  },
]

export const seededDrafts: SavedDraft[] = [
  {
    id: 'mock-draft-01', savedAt: '2026-11-19T09:15:00+07:00',
    config: { ...initialDraft, name: 'Verified comparison draft', repetitions: 2 },
  },
]
