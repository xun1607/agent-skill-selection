import { useConsole } from '../../state/ConsoleContext'

export function PageHeader() {
  const { screen, configurationStep, selectedRun } = useConsole()
  const eyebrow = screen === 'configure' ? '' : screen === 'review' ? 'S02 · Experiment' : screen === 'history' ? 'Pilot research' : screen === 'experiment' ? 'Pilot research · paired run' : screen === 'compare' ? 'S06 · Compare' : 'S03/S04 · Run detail'
  const runTitle = `${selectedRun?.model ?? '—'} · ${selectedRun?.condition ?? '—'}`
  const title = screen === 'configure' ? 'Experiment mới' : screen === 'review' ? 'Review experiment' : screen === 'history' ? 'Experiment History' : screen === 'experiment' ? 'Experiment Detail' : screen === 'compare' ? 'Compare runs' : runTitle
  const runSubtitle = `${selectedRun?.agent ?? '—'} · ${selectedRun?.instanceId ?? selectedRun?.taskId ?? '—'}`
  const description = screen === 'configure' ? `Thiết lập cấu hình từng bước · ${configurationStep}/3` : screen === 'review' ? 'Confirm the run plan before starting.' : screen === 'history' ? 'Pilot pair và các run cục bộ, đọc từ artifacts.' : screen === 'experiment' ? 'So sánh hai trajectory và bằng chứng từ evaluator độc lập.' : screen === 'compare' ? 'Compare is not connected to real artifacts yet.' : runSubtitle
  return <header className={`page-header ${screen === 'configure' ? 'compact-header' : ''}`}><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1><p>{description}</p></div></header>
}
