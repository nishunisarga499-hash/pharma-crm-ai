import InteractionForm from '../components/InteractionForm'
import ChatPanel from '../components/ChatPanel'

export default function Dashboard() {
  return (
    <div className="dashboard">
      <div className="panel">
        <div className="panel-header">
          <h2>Log Interaction</h2>
        </div>
        <div className="panel-body">
          <InteractionForm />
        </div>
      </div>

      <ChatPanel />
    </div>
  )
}
