import { useEffect, useRef, useState } from 'react'
import { Bell, Gift, Heart, Home, LogOut, Settings, User } from 'lucide-react'

const topLinks = [
  { path: '/dashboard', label: 'Home', icon: Home },
  { path: '/events', label: 'Events', icon: Gift },
  { path: '/wishlist', label: 'Wishlist', icon: Heart },
  { path: '/notifications', label: 'Notifications', icon: Bell },
]

function activeIndex(route) {
  if (route === '/wishlist') return 2
  if (route === '/notifications') return 3
  if (route === '/events' || route === '/my-events' || route.startsWith('/event/')) return 1
  return 0
}

function AvatarMenu({ onLogout, userName }) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef(null)
  useEffect(() => {
    function close(event) {
      if (!rootRef.current?.contains(event.target)) setOpen(false)
    }
    function escape(event) {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', close)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', close)
      document.removeEventListener('keydown', escape)
    }
  }, [])
  return <div className="avatar-menu" ref={rootRef}>
    <button className="avatar-button" type="button" onClick={() => setOpen(!open)} aria-label="Open account menu" aria-expanded={open} aria-controls="avatar-popover">{userName?.[0] || 'A'}</button>
    {open && <div className="avatar-popover" id="avatar-popover">
      <p>{userName || 'My account'}</p>
      <a href="#/profile" onClick={() => setOpen(false)}><User size={17} strokeWidth={1.7} />My Profile</a>
      <a href="#/settings" onClick={() => setOpen(false)}><Settings size={17} strokeWidth={1.7} />Settings</a>
      <button type="button" onClick={onLogout}><LogOut size={17} strokeWidth={1.7} />Log out</button>
    </div>}
  </div>
}

function TopNav({ route, onLogout, userName, unreadCount }) {
  const index = activeIndex(route)
  return <header className="top-nav">
    <a className="top-nav-brand" href="#/dashboard" aria-label="Secret Santa, Sorted dashboard"><span>✦</span>Secret Santa, Sorted.</a>
    <nav className="top-nav-links" aria-label="Primary" style={{ '--active-index': index }}>
      {topLinks.map(({ path, label }) => <a key={path} href={`#${path}`} className={activeIndex(route) === topLinks.findIndex((item) => item.path === path) ? 'top-nav-active' : ''} aria-current={activeIndex(route) === topLinks.findIndex((item) => item.path === path) ? 'page' : undefined}>{label}</a>)}
      <span className="top-nav-indicator" aria-hidden="true" />
    </nav>
    <div className="top-nav-actions">
      <a className="top-nav-bell" href="#/notifications" aria-label="Notifications"><Bell size={19} strokeWidth={1.7} />{unreadCount > 0 && <span>{unreadCount}</span>}</a>
      <AvatarMenu onLogout={onLogout} userName={userName} />
    </div>
  </header>
}

function MobileTabBar({ route }) {
  const index = activeIndex(route)
  return <nav className="mobile-tab-bar" aria-label="Mobile primary">
    {topLinks.map(({ path, label, icon: Icon }, itemIndex) => <a key={path} href={`#${path}`} className={index === itemIndex ? 'mobile-tab-active' : ''} aria-current={index === itemIndex ? 'page' : undefined}><Icon size={19} strokeWidth={1.7} /><span>{label === 'Notifications' ? 'Alerts' : label}</span></a>)}
  </nav>
}

export function AppShell({ children, route, onLogout, userName, unreadCount }) {
  return <div className="app-shell">
    <TopNav route={route} onLogout={onLogout} userName={userName} unreadCount={unreadCount} />
    <main className="app-page-container">{children}</main>
    <MobileTabBar route={route} />
  </div>
}

export function PageContainer({ children, className = '' }) {
  return <div className={`page-container ${className}`}>{children}</div>
}
