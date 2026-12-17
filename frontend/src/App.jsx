import { useCallback, useEffect, useMemo, useState } from 'react'
import './App.css'
import './styles/polish.css'
import EditorialLandingPage from './components/landing/EditorialLandingPage'
import { beginPasswordReset, completePasswordReset, friendlyAuthError, getAuthenticatedUser, isUnconfirmedUserError, loginWithEmail, logoutUser, registerUser, resendSignUpEmailCode, verifySignUpEmail } from './services/auth'

const events = [
  { id: 'cabin', name: 'Christmas at the Cabin', description: 'Our annual cozy cabin exchange. Bring a wrapped gift and your favorite holiday treat!', date: 'Jan 10, 2027', budget: '$35', participants: 5, status: 'Names drawn', role: 'Hosting', code: 'CABIN25', drawn: true },
  { id: 'studio', name: 'The Studio Gift Swap', description: 'A little festive fun with the whole studio. Thoughtful, handmade, or delightfully silly gifts welcome.', date: 'Jan 1, 2027', budget: '$25', participants: 4, status: 'Waiting for draw', role: 'Attending', code: 'STUDIO25', drawn: false },
]
const participants = ['Alex Noel', 'Jamie Parker', 'Taylor Blake', 'Riley Chen', 'Morgan Reed']
const wishlistSeed = [
  { id: 1, title: 'Cabin Knit Socks', price: '$18', note: 'A little extra warmth for slow winter mornings.', tag: 'Most wanted', image: '🧦' },
  { id: 2, title: 'Winter Glow Candle', price: '$26', note: 'Soft candlelight with notes of cedar and vanilla.', tag: 'Nice to have', image: '🕯️' },
]

function useHashRoute() {
  const getRoute = () => window.location.hash.slice(1) || '/'
  const [route, setRoute] = useState(getRoute)
  useEffect(() => { const handle = () => setRoute(getRoute()); window.addEventListener('hashchange', handle); return () => window.removeEventListener('hashchange', handle) }, [])
  return route
}
function go(path) { window.location.hash = path }

function Icon({ name, size = 20 }) {
  const paths = {
    arrow: <><path d="M4 12h15" /><path d="m13 6 6 6-6 6" /></>, back: <><path d="M19 12H5" /><path d="m12 19-7-7 7-7" /></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>, calendar: <><rect x="3" y="4" width="18" height="17" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" /></>,
    check: <path d="m5 12 4 4L19 6" />, chevron: <path d="m9 18 6-6-6-6" />, gift: <><rect x="3" y="8" width="18" height="13" rx="2" /><path d="M12 8v13M2 12h20M12 8H7.5A2.5 2.5 0 1 1 10 5.5V8M12 8h4.5A2.5 2.5 0 1 0 14 5.5V8" /></>,
    heart: <path d="M20.8 8.8c0 5.5-8.8 10.7-8.8 10.7S3.2 14.3 3.2 8.8A4.7 4.7 0 0 1 12 6.1a4.7 4.7 0 0 1 8.8 2.7Z" />, home: <><path d="m3 10 9-7 9 7" /><path d="M5 9v11h14V9M9 20v-6h6v6" /></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></>, menu: <><path d="M4 7h16M4 12h16M4 17h16" /></>, plus: <><path d="M12 5v14M5 12h14" /></>,
    settings: <><path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z" /><path d="m19.4 15 .1.1a2 2 0 0 1-2.8 2.8l-.1-.1a2 2 0 0 0-3.4 1.4v.2a2 2 0 0 1-4 0v-.2a2 2 0 0 0-3.4-1.4l-.1.1A2 2 0 1 1 3 15l.1-.1A2 2 0 0 0 1.7 11.5h-.2a2 2 0 0 1 0-4h.2A2 2 0 0 0 3 4.1L3 4A2 2 0 1 1 5.8 1.2l.1.1a2 2 0 0 0 3.4-1.4v-.2a2 2 0 0 1 4 0v.2a2 2 0 0 0 3.4 1.4l.1-.1A2 2 0 1 1 19.6 4l-.1.1a2 2 0 0 0 1.4 3.4h.2a2 2 0 0 1 0 4h-.2a2 2 0 0 0-1.5 3.5Z" /></>,
    sparkle: <><path d="m12 3-1.5 5.5L5 10l5.5 1.5L12 17l1.5-5.5L19 10l-5.5-1.5L12 3Z" /><path d="m19 17-.6 2.4L16 20l2.4.6L19 23l.6-2.4L22 20l-2.4-.6L19 17Z" /></>,
    user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>, users: <><circle cx="9" cy="8" r="4" /><path d="M2 21a7 7 0 0 1 14 0M17 4a4 4 0 0 1 0 8M18 14a6 6 0 0 1 4 6" /></>, x: <><path d="m5 5 14 14M19 5 5 19" /></>,
  }
  return <svg aria-hidden="true" className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}
function Brand({ dark = false }) { return <a className={`brand ${dark ? 'brand-dark' : ''}`} href="#/" aria-label="Secret Santa, Sorted home"><span className="brand-mark">✦</span><span>Secret Santa, Sorted.</span></a> }
function Button({ children, variant = 'primary', icon, type = 'button', onClick, className = '', disabled = false }) { return <button type={type} className={`button button-${variant} ${className}`} onClick={onClick} disabled={disabled}>{children}{icon && <Icon name={icon} size={18} />}</button> }

function NotFoundPage() { return <div className="not-found-page"><Brand /><main><span className="not-found-code">404</span><p className="eyebrow">This page wandered off</p><h1>Nothing here, yet.</h1><p>The page you’re looking for may have moved, or the link may be out of date.</p><div className="not-found-actions"><a className="button button-primary" href="#/">Back to home</a><a className="button button-outline" href="#/dashboard">Open dashboard</a></div></main></div> }

const AUTH_EMAIL_KEY = 'secret-santa-pending-verification-email'
const RESET_EMAIL_KEY = 'secret-santa-password-reset-email'
const AUTH_NOTICE_KEY = 'secret-santa-auth-notice'

function takeAuthNotice() {
  const notice = sessionStorage.getItem(AUTH_NOTICE_KEY)
  sessionStorage.removeItem(AUTH_NOTICE_KEY)
  return notice
}

function AuthPage({ kind, onAuthenticated }) {
  const verifyMode = kind === 'verify'
  const config = {
    signup: { title: 'Make it merry', copy: 'Create your account and start your first exchange.', button: 'Create account' },
    login: { title: 'Welcome back', copy: 'A little more Christmas magic awaits.', button: 'Log in' },
    verify: { title: 'Check your inbox', copy: 'Enter the verification code we sent to your email.', button: 'Verify email' },
    forgot: { title: 'Forgot your password?', copy: 'Enter your email and we’ll send you a reset code.', button: 'Send reset code' },
    reset: { title: 'A fresh start', copy: 'Enter your code and choose a new password.', button: 'Reset password' },
  }[kind]
  const initialEmail = kind === 'verify'
    ? sessionStorage.getItem(AUTH_EMAIL_KEY) || ''
    : kind === 'reset' ? sessionStorage.getItem(RESET_EMAIL_KEY) || '' : ''
  const [form, setForm] = useState({ name: '', email: initialEmail, password: '', confirmPassword: '', code: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(() => takeAuthNotice())
  const setField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }))

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (kind === 'reset' && form.password !== form.confirmPassword) {
      setError('The passwords don’t match. Please check and try again.')
      return
    }
    setBusy(true)
    try {
      if (kind === 'signup') {
        const result = await registerUser(form)
        if (result.nextStep?.signUpStep === 'CONFIRM_SIGN_UP') {
          sessionStorage.setItem(AUTH_EMAIL_KEY, form.email.trim().toLowerCase())
          go('/verify-email')
        } else {
          sessionStorage.setItem(AUTH_NOTICE_KEY, 'Your account is ready. Please log in.')
          go('/login')
        }
      } else if (kind === 'verify') {
        const result = await verifySignUpEmail(form)
        sessionStorage.removeItem(AUTH_EMAIL_KEY)
        sessionStorage.setItem(AUTH_NOTICE_KEY, result.isSignUpComplete ? 'Your email is verified. You can now log in.' : 'Your verification was received. Please log in.')
        go('/login')
      } else if (kind === 'login') {
        const result = await loginWithEmail(form.email, form.password)
        if (result.nextStep?.signInStep === 'CONFIRM_SIGN_UP') {
          sessionStorage.setItem(AUTH_EMAIL_KEY, form.email.trim().toLowerCase())
          go('/verify-email')
        } else if (result.isSignedIn) {
          const user = await getAuthenticatedUser()
          if (user) onAuthenticated(user)
          else setError('We couldn’t confirm your session. Please try logging in again.')
        } else {
          setError('Additional verification is required to finish signing in. Please try again or contact your administrator.')
        }
      } else if (kind === 'forgot') {
        const result = await beginPasswordReset(form.email)
        sessionStorage.setItem(RESET_EMAIL_KEY, form.email.trim().toLowerCase())
        if (result.nextStep?.resetPasswordStep === 'CONFIRM_RESET_PASSWORD_WITH_CODE') {
          sessionStorage.setItem(AUTH_NOTICE_KEY, 'A password reset code has been sent to your email.')
          go('/reset-password')
        } else if (result.nextStep?.resetPasswordStep === 'DONE') {
          sessionStorage.setItem(AUTH_NOTICE_KEY, 'Your password reset is complete. Please log in.')
          go('/login')
        } else {
          setError('The password reset flow returned an unsupported next step. Please try again.')
        }
      } else if (kind === 'reset') {
        await completePasswordReset({ email: form.email, code: form.code, password: form.password })
        sessionStorage.removeItem(RESET_EMAIL_KEY)
        sessionStorage.setItem(AUTH_NOTICE_KEY, 'Your password has been reset. Please log in with your new password.')
        go('/login')
      }
    } catch (authError) {
      if (kind === 'login' && isUnconfirmedUserError(authError)) {
        sessionStorage.setItem(AUTH_EMAIL_KEY, form.email.trim().toLowerCase())
        go('/verify-email')
      } else {
        setError(friendlyAuthError(authError))
      }
    } finally {
      setBusy(false)
    }
  }

  async function resendCode() {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      await resendSignUpEmailCode(form.email)
      setNotice('A new verification code has been sent.')
    } catch (authError) {
      setError(friendlyAuthError(authError))
    } finally {
      setBusy(false)
    }
  }

  const fields = kind === 'signup'
    ? [['name', 'Full name', 'text', 'Your name'], ['email', 'Email address', 'email', 'you@example.com'], ['password', 'Password', 'password', 'Choose a password']]
    : kind === 'login'
      ? [['email', 'Email address', 'email', 'you@example.com'], ['password', 'Password', 'password', 'Your password']]
      : kind === 'verify'
        ? [['email', 'Email address', 'email', 'you@example.com'], ['code', 'Verification code', 'text', 'Enter the code from your email']]
        : kind === 'forgot'
          ? [['email', 'Email address', 'email', 'you@example.com']]
          : [['email', 'Email address', 'email', 'you@example.com'], ['code', 'Reset code', 'text', 'Enter the code from your email'], ['password', 'New password', 'password', 'Choose a new password'], ['confirmPassword', 'Confirm password', 'password', 'Enter your new password again']]

  const footer = kind === 'signup'
    ? <a href="#/login">Already have an account? Log in</a>
    : kind === 'login' ? <a href="#/signup">Create an account</a>
      : <a href="#/login">Back to log in</a>

  return <div className="auth-page"><Brand /><main className="auth-card">
    <div className="auth-sparkle">✦</div><h1>{config.title}</h1><p>{config.copy}</p>
    {notice && <div className="auth-message auth-notice" role="status">{notice}</div>}
    {error && <div className="auth-message auth-error" role="alert">{error}</div>}
    <form onSubmit={handleSubmit}>
      <div className="form-fields">{fields.map(([name, label, type, placeholder]) => <label key={name}>{label}<input name={name} required type={type} placeholder={placeholder} value={form[name]} onChange={setField} autoComplete={name === 'password' ? (kind === 'login' ? 'current-password' : 'new-password') : name === 'email' ? 'email' : 'off'} disabled={busy} /></label>)}</div>
      {kind === 'login' && <a className="form-link forgot-link" href="#/forgot-password">Forgot password?</a>}
      <Button type="submit" icon="arrow" disabled={busy}>{busy ? 'Please wait…' : config.button}</Button>
    </form>
    {verifyMode && <button className="auth-resend" type="button" onClick={resendCode} disabled={busy}>Resend verification code</button>}
    <div className="auth-links">{footer}</div><small>Secure sign-in powered by Amazon Cognito.</small>
  </main></div>
}

function AuthChecking() { return <div className="auth-page"><main className="auth-card auth-session-check" role="status">Checking your session…</main></div> }

function AppHeader() { return <header className="app-header"><Brand /><div className="header-actions"><a className="notification-link" href="#/notifications" aria-label="Notifications"><Icon name="bell" size={20} /><span>2</span></a><a className="avatar" href="#/profile" aria-label="My profile">A</a></div></header> }
function Sidebar({ open, onClose }) { const items = [['dashboard','Dashboard','home'],['events','Secret Santa Events','gift'],['my-events','My Events','calendar'],['wishlist','My Wishlist','heart'],['notifications','Notifications','bell'],['profile','My Profile','user'],['settings','Settings','settings']]; const activeItem = window.location.hash.slice(2).split('/')[0] || 'dashboard'; return <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}><div className="sidebar-top"><Brand /><button className="sidebar-close" onClick={onClose} aria-label="Close menu"><Icon name="x" /></button></div><nav>{items.map(([path,label,icon]) => <a key={path} href={`#/${path}`} className={activeItem === path || (path === 'events' && activeItem === 'event') ? 'sidebar-link-active' : ''} aria-current={activeItem === path || (path === 'events' && activeItem === 'event') ? 'page' : undefined} onClick={onClose}><Icon name={icon} size={18} /><span>{label}</span>{path === 'notifications' && <b>2</b>}</a>)}</nav><div className="sidebar-note"><Icon name="sparkle" size={20} /><p>Make it merry,<br /><strong>one gift at a time.</strong></p></div></aside> }
function AppShell({ children }) { const [menuOpen, setMenuOpen] = useState(false); return <div className="app-shell"><Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} /><div className="app-main"><AppHeader /><button className="mobile-menu-trigger" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Icon name="menu" /></button><main className="workspace">{children}</main></div>{menuOpen && <button className="sidebar-scrim" aria-label="Close menu" onClick={() => setMenuOpen(false)} />}</div> }
function PageIntro({ eyebrow, title, copy, action }) { return <div className="page-intro"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p>{copy}</p></div>{action}</div> }
function DashboardPage() { return <><section className="welcome-banner"><div><p className="eyebrow">Your holiday headquarters</p><h1>Hello, Alex!</h1><p>A little Christmas magic starts here.</p></div><div className="welcome-art">✦</div><div className="welcome-actions"><a className="button button-primary" href="#/create-event"><Icon name="plus" size={18} />Create event</a><a className="button button-outline" href="#/join-event">Join event</a></div></section><div className="stat-grid">{[['2','Your exchanges','gift'],['1','Draws complete','sparkle'],['2','Wishlist gifts','heart']].map(([num,label,icon]) => <article className="stat-card" key={label}><Icon name={icon} size={24} /><strong>{num}</strong><span>{label}</span></article>)}</div><section className="content-section"><div className="section-row"><h2>Your exchanges</h2><a className="text-link" href="#/my-events">View all <Icon name="arrow" size={16} /></a></div><EventGrid compact /></section><section className="content-section reminders"><div className="section-row"><h2>Reminders</h2></div><a className="reminder" href="#/event/cabin/reveal"><span className="reminder-icon"><Icon name="gift" /></span><span><strong>Your match is ready!</strong><small>Christmas at the Cabin</small></span><Icon name="chevron" size={18} /></a><a className="reminder" href="#/event/studio"><span className="reminder-icon"><Icon name="calendar" /></span><span><strong>The Studio Gift Swap is coming up</strong><small>Update your wishlist</small></span><Icon name="chevron" size={18} /></a></section></> }
function EventCard({ event }) { return <article className="event-card"><div className="event-art">{event.id === 'cabin' ? '🏡' : '🎄'}</div><div className="event-card-body"><div className="event-tags"><span className={event.drawn ? 'tag-green' : 'tag-berry'}>{event.status}</span><span>{event.role}</span></div><h3>{event.name}</h3><div className="event-meta"><span><Icon name="calendar" size={15} />{event.date}</span><span><Icon name="gift" size={15} />{event.budget} budget</span></div><a className="text-link" href={`#/event/${event.id}`}>View event <Icon name="arrow" size={16} /></a></div></article> }
function EventGrid({ compact = false, filter = 'all' }) { const visible = filter === 'hosting' ? events.filter(e => e.role === 'Hosting') : filter === 'attending' ? events.filter(e => e.role === 'Attending') : events; return <div className={`event-grid ${compact ? 'event-grid-compact' : ''}`}>{visible.map(event => <EventCard event={event} key={event.id} />)}</div> }
function EventsPage({ mine = false }) { const [filter, setFilter] = useState('all'); return <><PageIntro eyebrow="The gift exchange" title={mine ? 'My Events' : 'Secret Santa Events'} copy={mine ? 'Keep track of exchanges you host and attend.' : 'Create an exchange or join one with an invitation code.'} action={<div className="intro-actions"><a className="button button-outline" href="#/join-event">Join event</a><a className="button button-primary" href="#/create-event"><Icon name="plus" size={18} />Create event</a></div>} /><div className="filter-tabs">{[['all','All events · 2'],['hosting','Hosting · 1'],['attending','Attending · 1']].map(([key,label]) => <button className={filter === key ? 'active' : ''} key={key} onClick={() => setFilter(key)}>{label}</button>)}</div><EventGrid filter={filter} /></> }
function FormPage({ type }) { const isCreate = type === 'create'; const [done, setDone] = useState(false); return <><a className="back-link" href="#/events"><Icon name="back" size={17} />All events</a><div className="form-page-head"><p className="eyebrow">{isCreate ? 'Host an exchange' : 'You’re invited'}</p><h1>{isCreate ? 'Create Event' : 'Join Event'}</h1><p>{isCreate ? 'Give your exchange a name, set a budget, and make it yours.' : 'Enter the invitation code shared by your host.'}</p></div>{done ? <div className="success-card"><div className="success-icon"><Icon name="check" /></div><h2>{isCreate ? 'Exchange created!' : 'You’re on the list!'}</h2><p>{isCreate ? 'Your friends can now join your merry little exchange.' : 'Your host will let you know when names are drawn.'}</p><a className="button button-primary" href="#/my-events">View my events <Icon name="arrow" size={18} /></a></div> : <form className="wide-form" onSubmit={(e) => { e.preventDefault(); setDone(true) }}>{isCreate ? <><label>Event name<input required placeholder="Christmas at the Cabin" /></label><label>Details for guests<textarea placeholder="What should guests know?" /></label><div className="form-columns"><label>Exchange date<input required type="date" defaultValue="2026-12-31" /></label><label>Gift budget ($)<input required type="number" defaultValue="35" min="1" /></label></div><Button type="submit" icon="arrow">Create exchange</Button></> : <><label>Invitation code<input required placeholder="e.g. MERRY26" /></label><p className="helper-text">Try <strong>MERRY26</strong> to join a sample exchange.</p><Button type="submit" icon="arrow">Join exchange</Button></>}</form>}</> }
function EventPage({ id }) { const event = events.find(item => item.id === id) || events[0]; return <><a className="back-link" href="#/my-events"><Icon name="back" size={17} />My events</a><div className="event-detail-head"><div><p className="eyebrow">You’re {event.role.toLowerCase()}</p><h1>{event.name}</h1><p>{event.description}</p></div><span className={event.drawn ? 'status-pill status-green' : 'status-pill status-berry'}>{event.status}</span></div><div className="event-facts"><div><Icon name="calendar" /><span>Gift exchange<strong>{event.date}</strong></span></div><div><Icon name="gift" /><span>Gift budget<strong>{event.budget}</strong></span></div><div><Icon name="users" /><span>Participants<strong>{event.participants}</strong></span></div></div><section className="workshop"><h2>Exchange workshop</h2><p>Find your match, see gift ideas, or check who’s taking part.</p><div className="workshop-grid"><a href={`#/event/${id}/participants`}><Icon name="users" /><strong>{event.role === 'Hosting' ? 'Manage participants' : 'View participants'}</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/reveal`}><Icon name="sparkle" /><strong>Reveal assignment</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/santa`}><Icon name="heart" /><strong>My Secret Santa</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/wishlist`}><Icon name="gift" /><strong>Friend’s wishlist</strong><Icon name="arrow" size={17} /></a></div></section></> }
function ParticipantsPage({ id }) { const event = events.find(item => item.id === id) || events[0]; const list = id === 'studio' ? participants.slice(0, 4) : participants; return <><a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a><div className="form-page-head"><p className="eyebrow">{event.name}</p><h1>{id === 'cabin' ? 'Manage Participants' : 'Participants'}</h1><p>{list.length} taking part in this exchange.</p></div><section className="guest-card"><div className="guest-card-head"><h2>Guest list</h2><span>Code: {event.code}</span></div>{list.map((name, index) => <div className="guest-row" key={name}><div className="guest-avatar">{name[0]}</div><div><strong>{name}{index === 0 && ' (you)'}</strong><small>{name === 'Alex Noel' ? 'alex@example.com' : `${name.toLowerCase().replace(' ', '.')}@example.com`}</small></div></div>)}</section></> }
function RevealPage({ id, santa = false }) { const event = events.find(item => item.id === id) || events[0]; const [revealed, setRevealed] = useState(false); const waiting = !event.drawn && !santa; return <div className="reveal-page"><a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a><div className="reveal-card"><p className="eyebrow">{event.name}</p><div className="reveal-art">{revealed ? '🎁' : '✦'}</div>{waiting ? <><h1>Your Assignment</h1><p>The names haven’t been drawn yet. Check back after the host runs the draw.</p></> : revealed ? <><h1>{santa ? 'Taylor Blake' : 'Jamie Parker'}</h1><p>You’re their Secret Santa! Your gift budget is {event.budget}.</p><a className="button button-primary" href={`#/event/${id}/wishlist`}>See their wishlist <Icon name="arrow" size={18} /></a></> : <><h1>{santa ? 'My Secret Santa' : 'Your Assignment'}</h1><p>{santa ? 'Curious who picked your name? Unwrap your spoiler when you’re ready.' : 'A very special name is tucked inside. Ready to unwrap your match?'}</p><Button onClick={() => setRevealed(true)} icon="gift">Unwrap my {santa ? 'Santa' : 'match'}</Button></>}</div></div> }
function FriendWishlist({ id }) { return <><a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a><div className="form-page-head"><p className="eyebrow">Thoughtful gifting</p><h1>Friend’s Wishlist</h1><p>Reveal your assignment to see your match’s gift ideas.</p></div><div className="empty-card"><div className="empty-icon"><Icon name="lock" /></div><h2>Not revealed yet</h2><p>Your match’s wishlist will appear here after you unwrap your assignment.</p><a className="button button-outline" href={`#/event/${id}/reveal`}>Go to assignment <Icon name="arrow" size={18} /></a></div></> }
function WishlistPage() { const [items, setItems] = useState(wishlistSeed); const [modal, setModal] = useState(false); const [newTitle, setNewTitle] = useState(''); return <><PageIntro eyebrow="Thoughtful gifting" title="My Wishlist" copy="Give your Secret Santa a few ideas they can actually use." action={<Button onClick={() => setModal(true)} icon="plus">Add gift</Button>} /><div className="wishlist-grid">{items.map(item => <article className="wishlist-card" key={item.id}><div className="wishlist-image">{item.image}</div><div className="wishlist-body"><span className="wishlist-tag">{item.tag}</span><div className="wishlist-title"><h3>{item.title}</h3><strong>{item.price}</strong></div><p>{item.note}</p><div className="card-actions"><button onClick={() => setModal(true)}>Edit</button><button onClick={() => setItems(items.filter(gift => gift.id !== item.id))}>Remove</button></div></div></article>)}</div>{modal && <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && setModal(false)}><form className="modal" onSubmit={(e) => { e.preventDefault(); if (newTitle.trim()) setItems([...items, { id: Date.now(), title: newTitle, price: '$20', note: 'A thoughtful gift idea for the holidays.', tag: 'Nice to have', image: '🎁' }]); setNewTitle(''); setModal(false) }}><button className="modal-close" type="button" onClick={() => setModal(false)} aria-label="Close"><Icon name="x" size={18} /></button><p className="eyebrow">A little something</p><h2>Add a gift idea</h2><label>Gift name<input autoFocus required value={newTitle} onChange={(e) => setNewTitle(e.target.value)} placeholder="A cozy holiday gift" /></label><label>Why you’d love it<textarea placeholder="Tell your Secret Santa a little more..." /></label><Button type="submit" icon="check">Save gift</Button></form></div>}</> }
function NotificationsPage() { const [read, setRead] = useState(false); return <><PageIntro eyebrow="Updates from the workshop" title="Notifications" copy={read ? 'You’re all caught up.' : '2 unread updates.'} action={<Button variant="outline" onClick={() => setRead(true)}>Mark all as read</Button>} /><div className="notification-list"><a className={`notification-card ${read ? 'is-read' : ''}`} href="#/event/cabin/reveal"><span className="notification-icon"><Icon name="gift" /></span><span><strong>Your match is ready!</strong><small>The names have been drawn for Christmas at the Cabin.</small></span>{!read && <b>New</b>}</a><a className={`notification-card ${read ? 'is-read' : ''}`} href="#/event/studio"><span className="notification-icon"><Icon name="calendar" /></span><span><strong>The Studio Gift Swap is coming up</strong><small>Take a moment to update your wishlist.</small></span>{!read && <b>New</b>}</a></div></> }
function ProfilePage() { return <><PageIntro eyebrow="Your account" title="My Profile" copy="A little about the person behind the presents." action={<a className="button button-outline" href="#/edit-profile">Edit profile</a>} /><section className="profile-card"><div className="profile-avatar">A</div><h2>Alex Noel</h2><p>alex@example.com</p><p>Big fan of thoughtful gifts, hot cocoa, and a good holiday playlist.</p></section></> }
function EditProfilePage() { const [saved, setSaved] = useState(false); return <><a className="back-link" href="#/profile"><Icon name="back" size={17} />My profile</a><div className="form-page-head"><h1>Edit Profile</h1><p>Update the details shown in your workshop.</p></div>{saved && <div className="inline-success"><Icon name="check" size={17} />Profile saved</div>}<form className="wide-form" onSubmit={(e) => { e.preventDefault(); setSaved(true) }}><label>Full name<input defaultValue="Alex Noel" required /></label><label>Email address<input defaultValue="alex@example.com" type="email" required /></label><label>About you<textarea defaultValue="Big fan of thoughtful gifts, hot cocoa, and a good holiday playlist." /></label><Button type="submit" icon="check">Save changes</Button></form></> }
function SettingsPage({ onLogout }) { const [prefs, setPrefs] = useState({ reminders: true, invitations: true, wishlist: false }); const [logoutBusy, setLogoutBusy] = useState(false); const [logoutError, setLogoutError] = useState(''); async function handleLogout() { setLogoutBusy(true); setLogoutError(''); try { await onLogout() } catch (error) { setLogoutError(friendlyAuthError(error)) } finally { setLogoutBusy(false) } } return <><PageIntro eyebrow="Your account" title="Settings" copy="Make the workshop work for you. These demo preferences last until you refresh." /><section className="settings-card"><h2>Notification preferences</h2>{[['reminders','Exchange reminders','Get a nudge before it’s time to exchange gifts.'],['invitations','Invitation updates','Hear when there’s news about an invitation.'],['wishlist','Wishlist updates','Hear when your Secret Santa match updates their list.']].map(([key,title,copy]) => <label className="toggle-row" key={key}><span><strong>{title}</strong><small>{copy}</small></span><input type="checkbox" checked={prefs[key]} onChange={() => setPrefs({ ...prefs, [key]: !prefs[key] })} /><i /></label>)}{logoutError && <div className="auth-message auth-error" role="alert">{logoutError}</div>}<div className="settings-actions"><a href="#/reset-password">Reset password</a><button onClick={handleLogout} disabled={logoutBusy}>{logoutBusy ? 'Logging out…' : 'Log out'}</button></div></section></> }

const publicRoutes = new Set(['/', '/signup', '/login', '/verify-email', '/forgot-password', '/reset-password'])
const protectedRoutes = new Set(['/dashboard', '/events', '/my-events', '/create-event', '/join-event', '/wishlist', '/notifications', '/profile', '/edit-profile', '/settings'])
function isProtectedRoute(route) { return protectedRoutes.has(route) || /^\/event\/(cabin|studio)(?:\/(participants|reveal|santa|wishlist))?$/.test(route) }

function App() {
  const route = useHashRoute()
  const [authUser, setAuthUser] = useState(null)
  const [authChecked, setAuthChecked] = useState(false)
  useEffect(() => {
    let mounted = true
    getAuthenticatedUser().then((user) => { if (mounted) setAuthUser(user) }).catch(() => { if (mounted) setAuthUser(null) }).finally(() => { if (mounted) setAuthChecked(true) })
    return () => { mounted = false }
  }, [])

  useEffect(() => {
    if (!authChecked) return
    if (!authUser && isProtectedRoute(route)) go('/login')
    else if (authUser && publicRoutes.has(route)) go('/dashboard')
  }, [authChecked, authUser, route])

  const handleAuthenticated = useCallback((user) => {
    setAuthUser(user)
    go('/dashboard')
  }, [])
  const handleLogout = useCallback(async () => {
    await logoutUser()
    setAuthUser(null)
    go('/login')
  }, [])

  const content = useMemo(() => {
    if (isProtectedRoute(route) && (!authChecked || !authUser)) return <AuthChecking />
    if (route === '/') return <EditorialLandingPage />
    if (route === '/signup') return <AuthPage kind="signup" onAuthenticated={handleAuthenticated} />
    if (route === '/login') return <AuthPage kind="login" onAuthenticated={handleAuthenticated} />
    if (route === '/verify-email') return <AuthPage kind="verify" onAuthenticated={handleAuthenticated} />
    if (route === '/forgot-password') return <AuthPage kind="forgot" onAuthenticated={handleAuthenticated} />
    if (route === '/reset-password') return <AuthPage kind="reset" onAuthenticated={handleAuthenticated} />
    if (route === '/dashboard') return <AppShell><DashboardPage /></AppShell>
    if (route === '/events') return <AppShell><EventsPage /></AppShell>
    if (route === '/my-events') return <AppShell><EventsPage mine /></AppShell>
    if (route === '/create-event') return <AppShell><FormPage type="create" /></AppShell>
    if (route === '/join-event') return <AppShell><FormPage type="join" /></AppShell>
    if (route === '/wishlist') return <AppShell><WishlistPage /></AppShell>
    if (route === '/notifications') return <AppShell><NotificationsPage /></AppShell>
    if (route === '/profile') return <AppShell><ProfilePage /></AppShell>
    if (route === '/edit-profile') return <AppShell><EditProfilePage /></AppShell>
    if (route === '/settings') return <AppShell><SettingsPage onLogout={handleLogout} /></AppShell>
    const eventMatch = route.match(/^\/event\/(cabin|studio)(?:\/(participants|reveal|santa|wishlist))?$/)
    if (eventMatch) { const [, id, sub] = eventMatch; if (!sub) return <AppShell><EventPage id={id} /></AppShell>; if (sub === 'participants') return <AppShell><ParticipantsPage id={id} /></AppShell>; if (sub === 'reveal') return <AppShell><RevealPage id={id} /></AppShell>; if (sub === 'santa') return <AppShell><RevealPage id={id} santa /></AppShell>; return <AppShell><FriendWishlist id={id} /></AppShell> }
    return <NotFoundPage />
  }, [route, authChecked, authUser, handleAuthenticated, handleLogout])
  return content
}

export default App
