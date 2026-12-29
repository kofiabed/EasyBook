import { useContext, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { CalendarDays, CircleHelp, LayoutDashboard, LogOut, Menu, Plus, ArrowRight, UserRound } from 'lucide-react'
import Brand from '../components/Brand.jsx'
import { DataContext } from '../services/AppContext.js'

export default function CustomerLayout({ children }) {
  const { user, signOut } = useContext(DataContext)
  const loc = useLocation()
  const [open, setOpen] = useState(false)
  const items = [{ to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard }, { to: '/book', label: 'Book appointment', icon: Plus }, { to: '/appointments', label: 'My appointments', icon: CalendarDays }, { to: '/profile', label: 'Profile', icon: UserRound }]
  return <div className="app-shell"><aside className={`side-nav ${open ? 'side-open' : ''}`}><Brand /><div className="side-label">MENU</div>{items.map(({ to, label, icon: Icon }) => <Link className={`side-link ${loc.pathname === to ? 'active' : ''}`} key={to} to={to} onClick={() => setOpen(false)}><Icon size={17} />{label}</Link>)}<div className="side-spacer" /><div className="help-card"><span><CircleHelp size={16} /></span><b>Need a hand?</b><small>Our team is happy to help.</small><a href="mailto:hello@beamtech.example">Get in touch <ArrowRight size={13} /></a></div><button className="side-account" onClick={() => { signOut(); setOpen(false) }}><span className="user-avatar">{user.name[0]}</span><span><b>{user.name}</b><small>Customer account</small></span><LogOut size={16} /></button></aside><main className="workspace"><header className="workspace-top"><button className="mobile-menu" onClick={() => setOpen(!open)}><Menu size={20} /></button><span>Customer portal <span className="crumb">/</span> <b>{items.find((i) => i.to === loc.pathname)?.label || 'Booking'}</b></span><span className="preview-pill"><i /> LIVE BOOKING</span></header><div className="workspace-content">{children}</div></main>{open && <button className="side-scrim" aria-label="Close menu" onClick={() => setOpen(false)} />}</div>
}
