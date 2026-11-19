import type { Scenario } from '../../domain/types'
import { useConsole } from '../../state/ConsoleContext'

export function DemoControls() {
  const { screen, scenario, loadScenario } = useConsole()
  if (screen === 'history' || screen === 'compare' || screen === 'run') return null
  return <aside className="demo-controls" aria-label="Mock demo controls"><strong>Demo controls · mock only</strong><select value={scenario} onChange={(event) => loadScenario(event.target.value as Scenario)}><option value="T01">T01 · two conditions</option><option value="T02">T02 · missing fixed skill</option><option value="T03">T03 · benchmark changed</option></select></aside>
}
