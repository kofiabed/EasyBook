import { useContext } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { CalendarDays, LayoutDashboard, LogOut, ShieldCheck, Settings, ChartNoAxesColumn } from 'lucide-react'
import Brand from '../components/Brand.jsx'
import { DataContext } from '../services/AppContext.js'

export default function AdminLayout({ children }) {
  const { user, signOut } = useContext(DataContext)
  const loc = useLocation()
  const links = [['/admin', 'Overview', LayoutDashboard], ['/admin/appointments', 'Appointments', CalendarDays], ['/admin/customers', 'Customers', ShieldCheck], ['/admin/reports', 'Reports', ChartNoAxesColumn], ['/admin/settings', 'Settings', Settings]]
  return <div className="app-shell admin-shell"><aside className="side-nav"><Brand /><div className="side-label">ADMINISTRATION</div>{links.map(([to, text, Icon]) => <Link className={`side-link ${loc.pathname === to ? 'active' : ''}`} to={to} key={to}><Icon size={17} />{text}</Link>)}<div className="side-spacer" /><div className="admin-note"><ShieldCheck size={16} /><span><b>Admin access</b><small>Authenticated role</small></span></div><button className="side-account" onClick={signOut}><span className="user-avatar admin-avatar">A</span><span><b>{user.name}</b><small>Administrator</small></span><LogOut size={16} /></button></aside><main className="workspace"><header className="workspace-top"><span>BeamTech admin <span className="crumb">/</span> <b>{links.find((l) => l[0] === loc.pathname)?.[1]}</b></span><span className="admin-badge">ADMIN</span></header><div className="workspace-content">{children}</div></main></div>
}
