import { useEffect, useRef } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { Bot, House, ScanLine, UserRound, X, type LucideIcon } from 'lucide-react'

type Tool = { to: string; label: string; icon: LucideIcon }

export default function MobileNav({ tools }: { tools: readonly Tool[] }) {
  const sheet = useRef<HTMLDialogElement>(null)
  const { pathname } = useLocation()
  useEffect(() => {
    sheet.current?.close()
    const desktop = matchMedia('(min-width: 841px)')
    const close = () => sheet.current?.close()
    desktop.addEventListener('change', close)
    return () => desktop.removeEventListener('change', close)
  }, [pathname])

  return <>
    <nav className="mobile-tabs" aria-label="Mobile navigation">
      <NavLink to="/" end><House />Home</NavLink>
      <button type="button" className={tools.some(t => t.to === pathname) ? 'active' : ''}
        aria-haspopup="dialog" onClick={() => sheet.current?.showModal()}><ScanLine />Scan</button>
      <NavLink to="/assistant"><Bot />Assistant</NavLink>
      <NavLink to="/account"><UserRound />Account</NavLink>
    </nav>
    <dialog ref={sheet} className="scan-sheet" aria-labelledby="scan-title"
      onClick={event => { if (event.target === event.currentTarget) sheet.current?.close() }}>
      <div>
        <header><h2 id="scan-title">What do you want to scan?</h2>
          <button type="button" aria-label="Close scanners" className="icon-button" onClick={() => sheet.current?.close()}><X /></button>
        </header>
        <div className="scan-options">{tools.map(({ to, icon: Icon, label }) =>
          <Link key={to} to={to} onClick={() => sheet.current?.close()}><Icon />{label}</Link>)}</div>
      </div>
    </dialog>
  </>
}
