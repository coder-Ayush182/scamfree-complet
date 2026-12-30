import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useLocation, useOutlet } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { ArrowUpRight, Bot, ChevronDown, ChevronLeft, CreditCard, Fingerprint, Image, LayoutDashboard, Link2, LogOut, Mail, Menu, MessageSquare, Phone, QrCode, ShieldCheck, X } from 'lucide-react'
import MobileNav from './MobileNav'
import { logout } from '@/utils/api'
import toast from 'react-hot-toast'
import { useAuthStore } from '@/store/useStore'
import { spring } from '@/components/ui/motion'

export const scanners = [
  { to: '/message', label: 'Message Scan', short: 'Message', icon: MessageSquare, desc: 'SMS and chat messages' },
  { to: '/url', label: 'URL Scanner', short: 'URL', icon: Link2, desc: 'Links and websites' },
  { to: '/email', label: 'Email Analyzer', short: 'Email', icon: Mail, desc: 'Senders and email content' },
  { to: '/screenshot', label: 'Screenshot OCR', short: 'Screenshot', icon: Image, desc: 'Text inside images' },
  { to: '/qr', label: 'QR Code Scan', short: 'QR Code', icon: QrCode, desc: 'QR links and payment codes' },
  { to: '/upi', label: 'UPI Fraud Check', short: 'UPI', icon: CreditCard, desc: 'Payment and collect requests' },
] as const

export function Brand() {
  return <Link to="/" className="brand" aria-label="FraDec dashboard"><span className="brand-icon"><ShieldCheck size={22} /></span><strong>Fra<span>Dec</span></strong></Link>
}

export function Helpline() {
  return <div className="helpline"><span><Phone size={14} /> NATIONAL CYBERCRIME HELPLINE</span><a href="tel:1930">1930</a><a href="https://cybercrime.gov.in" target="_blank" rel="noreferrer">cybercrime.gov.in <ArrowUpRight size={12} /></a></div>
}

function ProfileMenu() {
  const user = useAuthStore(state => state.user)
  const [failedPhoto, setFailedPhoto] = useState<string>()
  const control = useRef<HTMLDivElement>(null)
  const [open, setOpen] = useState(false)
  const location = useLocation()
  useEffect(() => { setOpen(false) }, [location.key])
  useEffect(() => {
    if (!open) return
    function outside(event: Event) {
      if (!control.current?.contains(event.target as Node)) setOpen(false)
    }
    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false)
        control.current?.querySelector('button')?.focus()
      }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('focusin', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])
  if (!user) return null
  const name = user.full_name?.trim() || user.email.split('@')[0]
  const initials = name.split(/\s+/).slice(0, 2).map(word => Array.from(word)[0]).join('').toUpperCase()
  const picture = user.picture
  const avatar = picture && failedPhoto !== picture
    ? <img className="profile-initials object-cover" alt="" src={picture} referrerPolicy="no-referrer"
        onError={() => setFailedPhoto(picture)} />
    : <span className="profile-initials">{initials}</span>
  return <div ref={control} className="profile-control">
    <button type="button" className="profile-trigger" aria-label={'Profile for ' + name}
      aria-controls="profile-panel" aria-expanded={open} onClick={() => setOpen(!open)}>
      {avatar}
      <strong>{name}</strong><ChevronDown size={15} />
    </button>
    <div id="profile-panel" hidden={!open} className="profile-panel">
      <div className="profile-summary">{avatar}
        <div><strong>{name}</strong><p>{user.email}</p></div>
      </div>
      <Link to="/account" onClick={() => setOpen(false)}><Fingerprint size={18}/>Manage account</Link>
      <button type="button" onClick={() => void logout().catch(() => toast.error('Sign out failed. Please retry.'))}><LogOut size={17}/>Sign out</button>
    </div>
  </div>
}

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false)
  const [menu, setMenu] = useState(false)
  const [health, setHealth] = useState<'checking' | 'online' | 'offline'>('checking')
  const { user } = useAuthStore()
  const location = useLocation()
  const outlet = useOutlet()
  const mobileButton = useRef<HTMLButtonElement>(null)
  const closeButton = useRef<HTMLButtonElement>(null)
  const scroll = useRef<HTMLElement>(null)
  const current = [...scanners, { to: '/account', label: 'Account' }, { to: '/assistant', label: 'AI Assistant' }].find(item => item.to === location.pathname)
  const status = { checking: 'Connecting', online: 'FraDec API Online', offline: 'API Unavailable' }[health]

  useEffect(() => {
    const abort = new AbortController()
    async function refresh() {
      try {
        const response = await fetch('/health', { signal: abort.signal, cache: 'no-store' })
        const data: unknown = response.ok ? await response.json() : null
        if (!abort.signal.aborted) setHealth(data && typeof data === 'object' && 'status' in data && data.status === 'healthy' ? 'online' : 'offline')
      } catch {
        if (!abort.signal.aborted) setHealth('offline')
      }
    }
    void refresh()
    const timer = window.setInterval(refresh, 60000)
    return () => { abort.abort(); window.clearInterval(timer) }
  }, [])

  useEffect(() => {
    if (!menu) return
    closeButton.current?.focus()
    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') { setMenu(false); mobileButton.current?.focus() }
    }
    window.addEventListener('keydown', escape)
    return () => window.removeEventListener('keydown', escape)
  }, [menu])

  useEffect(() => { setMenu(false) }, [location.pathname])

  function navItem(to: string, label: string, Icon: typeof ShieldCheck) {
    return <NavLink key={to} to={to} end={to === '/'} aria-label={label} title={collapsed ? label : undefined} className="side-link" onClick={() => setMenu(false)}>
      {({ isActive }) => <>{isActive && <motion.span layoutId="activeNav" className="active-nav" transition={spring} />}<Icon size={18} /><span>{label}</span></>}
    </NavLink>
  }

  return <div className={'app-shell' + (collapsed ? ' shell-collapsed' : '') + (menu ? ' menu-open' : '')}>
    <a className="skip-link" href="#main-content">Skip to content</a>
    {menu && <button className="side-backdrop" onClick={() => setMenu(false)} aria-label="Close navigation" />}
    <aside className="sidebar" id="app-navigation">
      <div className="side-brand"><Brand /><button className="icon-button collapse-button" type="button" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}><ChevronLeft size={16} /></button>
        <button ref={closeButton} className="icon-button mobile-close" aria-label="Close navigation" onClick={() => { setMenu(false); mobileButton.current?.focus() }}><X size={20} /></button></div>
      <nav aria-label="Main navigation" className="side-nav">
        <span className="nav-group mono">WORKSPACE</span>
        {navItem('/', 'Dashboard', LayoutDashboard)}
        <span className="nav-group mono">DETECTION TOOLS</span>
        {scanners.map(item => navItem(item.to, item.label, item.icon))}
        <span className="nav-group mono">SUPPORT</span>
        {navItem('/assistant', 'AI Assistant', Bot)}
      </nav>
      <div className="side-footer"><Helpline />
        <div className="side-user">
          <span className="avatar"><Fingerprint size={19} /></span>
          <div><strong>{user?.full_name || user?.email || 'Guest session'}</strong><small>{user ? <Link to="/account">Manage account</Link> : 'Sign in to save activity'}</small></div>
          {user ? <button className="icon-button" aria-label="Sign out" title="Sign out" onClick={() => { void logout().catch(() => toast.error('Sign out failed. Please retry.')) }}><LogOut size={16} /></button>
            : <Link to="/login" className="icon-button" aria-label="Sign in" title="Sign in"><ArrowUpRight size={17} /></Link>}
        </div>
      </div>
    </aside>
    <div className="workspace">
      <header className="topbar">
        <button ref={mobileButton} className="icon-button mobile-menu" type="button" aria-controls="app-navigation" aria-expanded={menu} aria-label="Open navigation" onClick={() => setMenu(!menu)}><Menu size={21} /></button>
        <div className="breadcrumb"><span>Workspace</span><span>/</span><strong>{current?.label ?? 'Dashboard'}</strong></div>
        <div className={'engine-status ' + health} title="Status from the FraDec API health endpoint" role="status"><i />{status}</div>
        <ProfileMenu />
      </header>
      <main ref={scroll} id="main-content" tabIndex={-1} className="workspace-scroll">
        <div className="cyber-grid" aria-hidden="true" />
        <AnimatePresence mode="wait" initial={false} onExitComplete={() => scroll.current?.scrollTo(0, 0)}>
          <motion.div className="page-wrap" data-route={location.pathname} key={location.pathname} initial={{ opacity: 0, y: 9 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -5, pointerEvents: 'none' }} transition={spring}>{outlet}</motion.div>
        </AnimatePresence>
      </main>
      <MobileNav tools={scanners} />
    </div>
  </div>
}
