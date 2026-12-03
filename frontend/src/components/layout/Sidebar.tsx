import { useConsole } from '../../state/ConsoleContext'

export function Sidebar() {
  const { screen, setScreen, setNotice } = useConsole()
  return (
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">B</span><span>Benchmark Console</span></div>
      <nav aria-label="Main navigation">
        <button
          className={screen === 'configure' || screen === 'review' ? 'nav-item active' : 'nav-item'}
          type="button"
          onClick={() => { setScreen('configure'); setNotice('') }}
        >New experiment</button>
        <button
          className={screen === 'history' || screen === 'run' || screen === 'compare' ? 'nav-item active' : 'nav-item'}
          type="button"
          onClick={() => { setScreen('history'); setNotice('') }}
        >Experiment History</button>
      </nav>
      <p className="mock-label">Pilot analysis · artifact data</p>
    </aside>
  )
}
