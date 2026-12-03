import { useEffect, useState } from 'react'
import { fetchTransferDetail, fetchTransferIndex, type CanonicalEvent, type TransferDetail, type TransferIndex } from '../api/trajectoryTransfer'

type ReviewTab = 'overview' | 'steps' | 'phase' | 'data'

const actionNames: Record<string, string> = {
  EXPLORE_REPOSITORY: 'Khám phá repository',
  SEARCH_REPOSITORY: 'Tìm mã liên quan',
  READ_FILE: 'Đọc nội dung',
  MUTATE_FILE: 'Chỉnh sửa file',
  RUN_FORMAL_TEST: 'Chạy test',
  INSPECT_WORKSPACE_CHANGES: 'Xem thay đổi',
  PACKAGE_OR_BUILD: 'Đóng gói hoặc build',
  OTHER_OPERATION: 'Lệnh khác',
  UNKNOWN: 'Chưa nhận diện',
  SUBMISSION: 'Nộp kết quả',
  NO_REPOSITORY_OPERATION: 'Thao tác phụ',
}

const inventoryNames: Record<string, string> = {
  parsed: 'Đã parse v0.1',
  pilot_baseline: 'Pilot gốc',
  held_out: 'Giữ lại để đánh giá sau',
  incomplete: 'Chưa đủ dữ liệu',
}

function operationName(operation: string | undefined) {
  return actionNames[operation ?? 'SUBMISSION'] ?? operation ?? 'Chưa rõ'
}

function operationTone(operation: string | undefined) {
  if (operation === 'MUTATE_FILE') return 'change'
  if (operation === 'RUN_FORMAL_TEST') return 'test'
  if (operation === 'OTHER_OPERATION' || operation === 'UNKNOWN') return 'unclear'
  if (operation === 'SUBMISSION') return 'submit'
  return 'inspect'
}

function isNotExecuted(event: CanonicalEvent) {
  return event.event_kind === 'tool_call' && (event.evidence.returncode === -1 || event.observation.includes('action was not executed'))
}

function EventButton({ event, number, selected, onClick }: { event: CanonicalEvent; number: number; selected?: boolean; onClick: () => void }) {
  return <button type="button" className={`transfer-step transfer-step-${operationTone(event.primary_operation)}${selected ? ' selected' : ''}`} onClick={onClick}>
    <span className="transfer-step-number">{number}</span>
    <span className="transfer-step-main"><strong>{operationName(event.primary_operation)}</strong><small>{event.primary_operation ?? 'SUBMISSION'}{event.phaseTrial ? ` · phase thử: ${event.phaseTrial.phase_sequence.join(' → ')}` : ''}</small></span>
    {isNotExecuted(event) && <span className="transfer-step-flag">Không chạy</span>}
    <span className="transfer-step-index">m[{event.assistant_message_index ?? event.result_message_index}]</span>
  </button>
}

function EventEvidence({ event, rawAvailable }: { event: CanonicalEvent; rawAvailable: boolean }) {
  const terminal = event.event_kind !== 'tool_call'
  return <article className="transfer-evidence">
    <div className="transfer-evidence-head"><div><span className="transfer-eyebrow">{terminal ? 'Kết thúc trajectory' : 'Canonical action · parser v0.1'}</span><h4>{operationName(event.primary_operation)}</h4><p>{event.primary_operation ?? 'SUBMISSION'} · {event.event_id}</p></div>{isNotExecuted(event) && <span className="transfer-alert">Lệnh được khai báo nhưng không thực thi</span>}</div>
    <p className="transfer-explainer">{terminal ? 'Trajectory ghi nhận bước nộp. Điều này không nói task đã được giải.' : 'Đây là loại thao tác parser gán từ lệnh. Nó chưa phải mục đích debugging hay semantic phase.'}</p>
    {!terminal && <div className="transfer-linkage"><span>Assistant <strong>m[{event.assistant_message_index}]</strong></span><span>Call <strong>#{event.call_index}</strong></span><span>Observation <strong>m[{event.result_message_index}]</strong></span><span>Ghép ID <strong>{event.pairing_status ?? '—'}</strong></span></div>}
    {event.command && <section><h5>Agent đã yêu cầu chạy gì?</h5><pre>{event.command}</pre></section>}
    {rawAvailable && event.result_message_index !== undefined && !terminal && <section><h5>Máy trả về gì? <small>returncode {event.evidence.returncode ?? '—'}</small></h5><pre>{event.observation || '(không có output)'}</pre></section>}
    {!rawAvailable && !terminal && <p className="transfer-muted">Raw trajectory không khả dụng hoặc SHA-256 không khớp. Vẫn xem được lệnh và nhãn từ canonical export.</p>}
    {event.phaseTrial && <div className="transfer-trial-note"><strong>Phase thử nghiệm: {event.phaseTrial.phase_sequence.join(' → ')}</strong><p>{event.phaseTrial.evidence}</p><small>AI hỗ trợ, chưa phải ground truth · outcome: {event.phaseTrial.outcome} · kiểm tra giả thuyết: {event.phaseTrial.hypothesis_validation}</small>{event.phaseTrial.uncertainty && <p>Chưa chắc: {event.phaseTrial.uncertainty}</p>}</div>}
    <details className="transfer-technical"><summary>Vì sao parser gán nhãn này? Xem rule và dấu vết kỹ thuật</summary><div>
      <p><strong>Operation theo thứ tự:</strong> {event.contained_operations_ordered?.map(operationName).join(' → ') || operationName(event.primary_operation)}</p>
      <p><strong>Rule khớp:</strong> {event.matched_rule_ids?.join(', ') || 'Không có'}</p>
      {event.evidence.caveats?.length ? <p><strong>Lưu ý parser:</strong> {event.evidence.caveats.join('; ')}</p> : null}
      {event.command_parts && event.command_parts.length > 1 && <p><strong>Command parts:</strong> {event.command_parts.map((part, index) => <code key={index}>{index + 1}. {part} </code>)}</p>}
      {event.assistantText && <details><summary>Nội dung assistant m[{event.assistant_message_index}]</summary><pre>{event.assistantText}</pre></details>}
      <p><strong>Tool call ID:</strong> {event.tool_call_id ?? '—'} · <strong>Parser execution:</strong> {event.execution_status ?? '—'} · <strong>Test result:</strong> {event.evidence.test_result ?? '—'}</p>
      {event.evidence.output_sha256 && <p><strong>Output SHA-256:</strong> <code>{event.evidence.output_sha256}</code></p>}
    </div></details>
  </article>
}

export function TrajectoryTransferReview() {
  const [index, setIndex] = useState<TransferIndex | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [detail, setDetail] = useState<TransferDetail | null>(null)
  const [selectedEventId, setSelectedEventId] = useState('')
  const [tab, setTab] = useState<ReviewTab>('overview')
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [operation, setOperation] = useState('all')

  useEffect(() => {
    let current = true
    fetchTransferIndex().then((value) => { if (current) { setIndex(value); setSelectedId(value.runs[0]?.id ?? '') } }).catch((reason: Error) => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [])
  useEffect(() => {
    if (!selectedId) return
    let current = true
    fetchTransferDetail(selectedId).then((value) => { if (current) { setDetail(value); setSelectedEventId(value.events[0]?.event_id ?? '') } }).catch((reason: Error) => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [selectedId])

  const events = detail?.events ?? []
  const operations = [...new Set(events.map((event) => event.primary_operation ?? 'SUBMISSION'))]
  const otherCount = (detail?.diagnostics.operations as Record<string, number> | undefined)?.OTHER_OPERATION ?? 0
  const visible = events.filter((event) => {
    const text = `${event.event_id} ${event.command ?? ''} ${event.primary_operation ?? ''} ${event.matched_rule_ids?.join(' ') ?? ''}`.toLowerCase()
    return (operation === 'all' || (event.primary_operation ?? 'SUBMISSION') === operation) && text.includes(query.toLowerCase())
  })
  const selectedEvent = visible.find((event) => event.event_id === selectedEventId) ?? visible[0]

  function chooseRun(id: string) {
    if (id === selectedId) return
    setSelectedId(id)
    setDetail(null)
    setError('')
    setTab('overview')
    setQuery('')
    setOperation('all')
  }

  function openEvent(id: string) {
    setSelectedEventId(id)
    setTab('steps')
    setQuery('')
    setOperation('all')
  }

  return <section className="transfer-review" aria-label="Canonical action review">
    <header className="transfer-header"><span className="transfer-eyebrow">Phân tích trajectory cũ</span><h2>Agent đã làm những gì?</h2><p>Xem các thao tác mà Canonical Action Parser v0.1 nhận diện từ từng tool call. Chọn một bước để đọc lệnh và kết quả gốc.</p></header>
    {error && <div className="empty-panel warning"><h3>Không đọc được kết quả phân tích</h3><p>{error}</p></div>}
    {!index && !error && <p className="transfer-muted">Đang đọc dữ liệu…</p>}
    {index && <div className="transfer-run-picker" aria-label="Chọn trajectory">{index.runs.map((run) => <button type="button" key={run.id} className={run.id === selectedId ? 'active' : ''} onClick={() => chooseRun(run.id)}><span>{run.repo ?? 'Repo chưa rõ'}</span><strong>{run.instanceId ?? run.id}</strong><small>{run.toolCalls} tool call · {run.messages} message</small></button>)}</div>}
    {selectedId && !detail && !error && <p className="transfer-muted">Đang đọc các bước của run…</p>}
    {detail && <>
      <nav className="transfer-tabs" aria-label="Nội dung phân tích">
        <button type="button" className={tab === 'overview' ? 'active' : ''} onClick={() => setTab('overview')}>Tổng quan</button>
        <button type="button" className={tab === 'steps' ? 'active' : ''} onClick={() => setTab('steps')}>Từng bước</button>
        {detail.phaseTrialStatus && <button type="button" className={tab === 'phase' ? 'active' : ''} onClick={() => setTab('phase')}>Phase thử nghiệm</button>}
        <button type="button" className={tab === 'data' ? 'active' : ''} onClick={() => setTab('data')}>Dữ liệu & giới hạn</button>
      </nav>
      {tab === 'overview' && <div className="transfer-tab-body">
        <div className="transfer-intro">Mỗi bước tương ứng một tool call; bước cuối ghi nhận kết thúc trajectory. Tên bước là <strong>loại thao tác kỹ thuật do parser gán</strong>, chưa phải semantic phase hay đánh giá agent làm đúng.</div>
        <div className="transfer-summary">
          <div><strong>{detail.diagnostics.tool_call_count as number}</strong><span>Tool call</span></div>
          <div><strong>{detail.diagnostics.paired as number}</strong><span>Có observation</span></div>
          <div><strong>{detail.diagnostics.compound as number}</strong><span>Lệnh gộp</span></div>
          <div><strong>{otherCount}</strong><span>Lệnh khác</span></div>
          <div><strong>{detail.diagnostics.unknown_components as number}</strong><span>Thành phần chưa rõ</span></div>
        </div>
        <div className="transfer-flow-head"><div><h3>Dòng hành động</h3><p>Nhấn vào một bước để xem bằng chứng.</p></div><span>{events.length} event, gồm bước kết thúc</span></div>
        <div className="transfer-flow">{events.slice(0, 7).map((event, number) => <EventButton key={event.event_id} event={event} number={number + 1} onClick={() => openEvent(event.event_id)} />)}</div>
        {events.length > 7 && <button type="button" className="transfer-more" onClick={() => setTab('steps')}>Xem tất cả {events.length} event →</button>}
        {events.some(isNotExecuted) && <p className="transfer-caution">Có lệnh cuối báo “action was not executed”. Một observation được ghép đúng ID chưa chứng minh lệnh đã chạy.</p>}
      </div>}
      {tab === 'steps' && <div className="transfer-tab-body">
        <div className="transfer-flow-head"><div><h3>Xem từng bước</h3><p>Chọn hành động bên trái; lệnh và observation của bước đó hiện bên phải.</p></div></div>
        <div className="transfer-filters"><label>Tìm theo lệnh hoặc rule<input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Ví dụ: python, shell.read" /></label><label>Loại thao tác<select value={operation} onChange={(event) => setOperation(event.target.value)}><option value="all">Tất cả</option>{operations.map((value) => <option key={value} value={value}>{operationName(value)}</option>)}</select></label></div>
        <div className="transfer-step-layout"><div className="transfer-step-list">{visible.map((event) => <EventButton key={event.event_id} event={event} number={events.indexOf(event) + 1} selected={selectedEvent?.event_id === event.event_id} onClick={() => setSelectedEventId(event.event_id)} />)}{visible.length === 0 && <p className="transfer-muted">Không có bước phù hợp.</p>}</div>{selectedEvent && <EventEvidence event={selectedEvent} rawAvailable={detail.rawStatus === 'sha256_verified'} />}</div>
      </div>}
      {tab === 'phase' && <div className="transfer-tab-body"><div className="transfer-intro"><strong>Annotation này có AI hỗ trợ và chưa được người review.</strong> Nó không phải ground truth hoặc đầu ra của automatic classifier. Phase nói về mục đích hành động; canonical action nói về loại thao tác.</div><h3>Đề xuất trên run Flask</h3><div className="transfer-flow">{events.filter((event) => event.phaseTrial).map((event) => <button type="button" className="transfer-phase-row" key={event.event_id} onClick={() => openEvent(event.event_id)}><strong>{event.phaseTrial?.phase_sequence.join(' → ')}</strong><span>{operationName(event.primary_operation)}</span><small>m[{event.assistant_message_index ?? event.result_message_index}]</small></button>)}</div>{detail.phaseTrialReasoning.map((row) => <p className="transfer-reasoning" key={row.assistant_message_index}><strong>Giả thuyết tại m[{row.assistant_message_index}] · {row.phase}</strong><br />{row.evidence}<br /><small>Validation: {row.hypothesis_validation}</small></p>)}</div>}
      {tab === 'data' && <div className="transfer-tab-body"><div className="transfer-intro">Đã parse {index?.parsedCount} trong {index?.inventoryCount} trajectory. {index?.heldOutCompatibleCount} trajectory tương thích được giữ lại để đánh giá độc lập; chưa gán nhãn cho chúng.</div><h3>Nguồn của run đang xem</h3><dl className="transfer-source"><dt>Agent / model</dt><dd>{detail.agent} · {detail.model}</dd><dt>Raw trajectory</dt><dd><code>{detail.sourcePath}</code></dd><dt>SHA-256</dt><dd><code>{detail.sourceSha256}</code></dd><dt>Đối chiếu raw</dt><dd>{detail.rawStatus === 'sha256_verified' ? 'Khớp SHA-256' : detail.rawStatus === 'sha256_mismatch' ? 'Không khớp; không hiển thị raw' : 'Không có file raw trên máy này'}</dd></dl><p className="transfer-caution">Parser v0.1 chỉ nhận diện thao tác. Primary operation có thể bỏ sót phần khác trong lệnh gộp; `OTHER_OPERATION` và `UNKNOWN` cần đọc raw trước khi kết luận.</p><details className="transfer-inventory"><summary>Danh sách và trạng thái {index?.inventory.length} trajectory</summary><div className="transfer-inventory-table"><table><thead><tr><th>Task / đường dẫn</th><th>Repo / model</th><th>Messages / calls</th><th>Trạng thái</th></tr></thead><tbody>{index?.inventory.map((item) => <tr key={`${item.sourceGroup}:${item.path}`}><td><strong>{item.instanceId ?? 'Task chưa rõ'}</strong><small>{item.path}</small></td><td>{item.repo ?? '—'}<small>{item.model}</small></td><td>{item.messages} / {item.toolCalls}</td><td>{inventoryNames[item.status]}</td></tr>)}</tbody></table></div></details></div>}
    </>}
  </section>
}
