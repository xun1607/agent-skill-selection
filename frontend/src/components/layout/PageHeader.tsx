import { useConsole } from '../../state/ConsoleContext'

export function PageHeader() {
  const { screen, selectedRun } = useConsole()
  const eyebrow = screen === 'configure' ? 'S01 · Experiment' : screen === 'review' ? 'S02 · Experiment' : screen === 'history' ? 'S05 · History' : screen === 'compare' ? 'S06 · Compare' : 'S03/S04 · Run detail'
  const title = screen === 'configure' ? 'New experiment' : screen === 'review' ? 'Review experiment' : screen === 'history' ? 'History' : screen === 'compare' ? 'Compare runs' : selectedRun?.id ?? 'Run detail'
  const description = screen === 'configure' ? 'Configure one task, one agent/model, skill conditions and run limits.' : screen === 'review' ? 'Confirm the run plan before starting.' : screen === 'history' ? 'Runs read from trajectory and evaluator artifacts.' : screen === 'compare' ? 'Compare is not connected to real artifacts yet.' : 'Inspect trajectory, submitted patch, configuration and official grader evidence.'
  return <header className="page-header"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p>{description}</p></div></header>
}
