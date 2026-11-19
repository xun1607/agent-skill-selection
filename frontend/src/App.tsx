import './App.css'
import { DemoControls } from './components/layout/DemoControls'
import { PageHeader } from './components/layout/PageHeader'
import { Sidebar } from './components/layout/Sidebar'
import { TaskPanel } from './components/layout/TaskPanel'
import { CompareScreen } from './screens/CompareScreen'
import { HistoryScreen } from './screens/HistoryScreen'
import { NewExperimentScreen } from './screens/NewExperimentScreen'
import { ReviewExperimentScreen } from './screens/ReviewExperimentScreen'
import { RunDetailScreen } from './screens/RunDetailScreen'
import { ConsoleProvider, useConsole } from './state/ConsoleContext'

function ConsoleApp() {
  const { screen, notice } = useConsole()
  const wideScreen = screen === 'history' || screen === 'compare'

  return <div className="app-shell">
    <Sidebar />
    <main className="main-content">
      <PageHeader />
      {notice && <div className={screen === 'run' ? 'notice success' : 'notice'}>{notice}</div>}
      <div className={wideScreen ? 'workspace history-workspace' : 'workspace'}>
        <section className="primary-panel">
          {screen === 'configure' && <NewExperimentScreen />}
          {screen === 'review' && <ReviewExperimentScreen />}
          {screen === 'run' && <RunDetailScreen />}
          {screen === 'history' && <HistoryScreen />}
          {screen === 'compare' && <CompareScreen />}
        </section>
        {!wideScreen && <TaskPanel />}
      </div>
    </main>
    {!wideScreen && <DemoControls />}
  </div>
}

export default function App() {
  return <ConsoleProvider><ConsoleApp /></ConsoleProvider>
}
