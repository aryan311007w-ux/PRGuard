import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Overview from './pages/Overview'
import PullRequests from './pages/PullRequests'
import AgentReview from './pages/AgentReview'
import Experiments from './pages/Experiments'
import AuditLog from './pages/AuditLog'
import Findings from './pages/Findings'

const NAV = [
  { to: '/', label: 'Overview', icon: '◈' },
  { to: '/pulls', label: 'Pull Requests', icon: '⎇' },
  { to: '/review', label: 'Agent Review', icon: '⚡' },
  { to: '/experiments', label: 'Security Experiments', icon: '🧪' },
  { to: '/audit', label: 'Authorization Audit', icon: '📋' },
  { to: '/findings', label: 'Findings', icon: '🔎' },
]

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen bg-zinc-950 text-zinc-100">
        {/* Sidebar */}
        <nav className="w-60 shrink-0 bg-zinc-900 border-r border-zinc-800 flex flex-col">
          <div className="p-4 border-b border-zinc-800">
            <h1 className="text-lg font-bold text-emerald-400 tracking-tight">
              ◈ PRGuard
            </h1>
            <p className="text-[11px] text-zinc-500 mt-0.5 leading-snug">
              Review with intelligence.
              <br />
              Act with permission.
            </p>
          </div>
          <div className="flex-1 py-2">
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 px-4 py-2.5 text-sm transition-colors ${
                    isActive
                      ? 'bg-zinc-800 text-emerald-400 border-r-2 border-emerald-400 font-medium'
                      : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/50'
                  }`
                }
              >
                <span className="text-base">{n.icon}</span>
                {n.label}
              </NavLink>
            ))}
          </div>
          <div className="p-3 border-t border-zinc-800 text-[10px] text-zinc-500">
            AgntID Agent Security Challenge
            <br />
            Best Intent Exploration
          </div>
        </nav>

        {/* Main content */}
        <main className="flex-1 overflow-y-auto bg-zinc-950">
          <div className="max-w-6xl mx-auto p-6">
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/pulls" element={<PullRequests />} />
              <Route path="/review" element={<AgentReview />} />
              <Route path="/experiments" element={<Experiments />} />
              <Route path="/audit" element={<AuditLog />} />
              <Route path="/findings" element={<Findings />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}
