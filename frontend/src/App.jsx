import { useCallback, useEffect, useMemo, useState } from 'react'
import './App.css'
import './styles/polish.css'
import './styles/app-journey.css'
import EditorialLandingPage from './components/landing/EditorialLandingPage'
import { AppShell as AuthenticatedAppShell } from './components/AppShell'
import JourneyPath, { NextStepCard } from './components/JourneyPath'
import { Banner, CustomCursor, GiftBox, Modal, PageTransition, Snow, TiltCard, Toast } from './components/ui'
import {
  beginPasswordReset,
  completePasswordReset,
  friendlyAuthError,
  getAuthenticatedUser,
  isUnconfirmedUserError,
  loginWithEmail,
  logoutUser,
  registerUser,
  resendSignUpEmailCode,
  verifySignUpEmail,
} from './services/auth'
import {
  createEvent,
  createWishlist,
  deleteWishlist,
  drawNames,
  getAssignment,
  getDashboard,
  getEvent,
  getMatchedWishlist,
  getMe,
  getNotifications,
  getSecretSanta,
  getSettings,
  getUnreadCount,
  joinEvent,
  listEvents,
  listParticipants,
  listWishlist,
  markAllNotificationsRead,
  markNotificationRead,
  revealAssignment,
  removeParticipant,
  updateMe,
  updateSettings,
  updateWishlist,
} from './services/api'

function useHashRoute() {
  const getRoute = () => window.location.hash.slice(1) || '/'
  const [route, setRoute] = useState(getRoute)
  useEffect(() => {
    const handle = () => setRoute(getRoute())
    window.addEventListener('hashchange', handle)
    return () => window.removeEventListener('hashchange', handle)
  }, [])
  return route
}

function go(path) {
  window.location.hash = path
}

function Icon({ name, size = 20 }) {
  const paths = {
    arrow: <><path d="M4 12h15" /><path d="m13 6 6 6-6 6" /></>,
    back: <><path d="M19 12H5" /><path d="m12 19-7-7 7-7" /></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>,
    calendar: <><rect x="3" y="4" width="18" height="17" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    gift: <><rect x="3" y="8" width="18" height="13" rx="2" /><path d="M12 8v13M2 12h20M12 8H7.5A2.5 2.5 0 1 1 10 5.5V8M12 8h4.5A2.5 2.5 0 1 0 14 5.5V8" /></>,
    heart: <path d="M20.8 8.8c0 5.5-8.8 10.7-8.8 10.7S3.2 14.3 3.2 8.8A4.7 4.7 0 0 1 12 6.1a4.7 4.7 0 0 1 8.8 2.7Z" />,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></>,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    sparkle: <><path d="m12 3-1.5 5.5L5 10l5.5 1.5L12 17l1.5-5.5L19 10l-5.5-1.5L12 3Z" /><path d="m19 17-.6 2.4L16 20l2.4.6L19 23l.6-2.4L22 20l-2.4-.6L19 17Z" /></>,
    user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
    users: <><circle cx="9" cy="8" r="4" /><path d="M2 21a7 7 0 0 1 14 0M17 4a4 4 0 0 1 0 8M18 14a6 6 0 0 1 4 6" /></>,
  }
  return <svg aria-hidden="true" className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function Brand({ dark = false }) {
  return <a className={`brand ${dark ? 'brand-dark' : ''}`} href="#/" aria-label="Secret Santa, Sorted home"><span className="brand-mark">✦</span><span>Secret Santa, Sorted.</span></a>
}

function Button({ children, variant = 'primary', icon, type = 'button', onClick, className = '', disabled = false }) {
  return <button type={type} className={`button button-${variant} ${className}`} onClick={onClick} disabled={disabled}>{children}{icon && <Icon name={icon} size={18} />}</button>
}

function NotFoundPage() {
  return <div className="not-found-page"><Brand /><main><span className="not-found-code">404</span><p className="eyebrow">This page wandered off</p><h1>Nothing here, yet.</h1><p>The page you’re looking for may have moved, or the link may be out of date.</p><div className="not-found-actions"><a className="button button-primary" href="#/">Back to home</a><a className="button button-outline" href="#/dashboard">Open dashboard</a></div></main></div>
}

function PageLoading() {
  return <div className="empty-card" role="status"><p>Loading…</p></div>
}

function PageError({ error }) {
  return <div className="auth-message auth-error" role="alert">{error}</div>
}

function errorMessage(error, fallback = 'We couldn’t complete that request. Please try again.') {
  if (error?.status === 401) return 'Your session has expired. Please log in again.'
  if (error?.status === 403) return 'You do not have permission to perform this action.'
  if (error?.status === 404) return 'That item could not be found.'
  if (error?.status === 422) return 'Please check the information you entered.'
  if (error?.status >= 500) return 'The server encountered an error. Please try again.'
  return error?.message || fallback
}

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

  async function resendResetCode() {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      await beginPasswordReset(form.email)
      setNotice('A new password reset code has been sent.')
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

  return <div className="auth-page"><Snow /><Brand /><main className="auth-card">
    <div className="auth-sparkle">✦</div><h1>{config.title}</h1><p>{config.copy}</p>
    {notice && <div className="auth-message auth-notice" role="status">{notice}</div>}
    {error && <div className="auth-message auth-error" role="alert">{error}</div>}
    <form onSubmit={handleSubmit}>
      <div className="form-fields">{fields.map(([name, label, type, placeholder]) => <label key={name}>{label}<input name={name} required type={type} placeholder={placeholder} value={form[name]} onChange={setField} autoComplete={name === 'password' ? (kind === 'login' ? 'current-password' : 'new-password') : name === 'email' ? 'email' : 'off'} minLength={name === 'password' && kind !== 'login' ? 8 : undefined} disabled={busy} /></label>)}</div>
      {kind === 'login' && <a className="form-link forgot-link" href="#/forgot-password">Forgot password?</a>}
      <Button type="submit" icon="arrow" disabled={busy}>{busy ? 'Please wait…' : config.button}</Button>
    </form>
    {verifyMode && <button className="auth-resend" type="button" onClick={resendCode} disabled={busy}>Resend verification code</button>}
    {kind === 'reset' && <button className="auth-resend" type="button" onClick={resendResetCode} disabled={busy}>Send a new reset code</button>}
    <div className="auth-links">{footer}</div><small>Secure sign-in powered by Amazon Cognito.</small>
  </main></div>
}

function AuthChecking() {
  return <div className="auth-page"><main className="auth-card auth-session-check" role="status">Checking your session…</main></div>
}

function AppShell({ children, route, onLogout, userName, unreadCount }) {
  return <AuthenticatedAppShell route={route} onLogout={onLogout} userName={userName} unreadCount={unreadCount}>{children}</AuthenticatedAppShell>
}

function AccentTitle({ children }) {
  const words = children.split(' ')
  const accent = words.pop()
  return <>{words.join(' ')} <span className="script-accent">{accent}</span></>
}

function PageIntro({ eyebrow, title, copy, action }) {
  return <div className="page-intro"><div><p className="eyebrow">{eyebrow}</p><h1><AccentTitle>{title}</AccentTitle></h1><p>{copy}</p></div>{action}</div>
}

function DashboardPage() {
  const [dashboard, setDashboard] = useState(null)
  const [selectedEventId, setSelectedEventId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getDashboard()
      .then((data) => {
        if (!active) return
        setDashboard(data)
        setSelectedEventId(data.currentEventId || data.exchanges[0]?.id || '')
      })
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />
  if (!dashboard) return <PageError error="Dashboard data is unavailable." />

  const selectedEvent = dashboard.exchanges.find((event) => event.id === selectedEventId) || dashboard.exchanges[0]
  const journeyIndex = { join: 0, wishlist: 1, draw: 2, reveal: 3, gift: 4 }[dashboard.journeyStep] ?? 0
  const latest = dashboard.latestNotification
  const latestRoute = latest?.eventId
    ? latest.type === 'assignment_ready' ? `#/event/${latest.eventId}/reveal` : `#/event/${latest.eventId}`
    : '#/notifications'

  return <>
    <section className="journey-greeting">
      <div><p className="eyebrow">Your holiday headquarters</p><h1>Hello, <span>{dashboard.userName}.</span></h1><p>A little Christmas magic, one thoughtful step at a time.</p></div>
      <span className="countdown-chip">{dashboard.daysUntilNextExchange} days to the next exchange</span>
    </section>
    <div className="journey-summary"><span>{dashboard.exchangeCount} exchanges</span><i /><span>{dashboard.drawCompleteCount} draw complete</span><i /><span>{dashboard.wishlistCount} wishlist ideas</span></div>
    {dashboard.exchanges.length > 0 && <>
      <div className="event-switcher"><label htmlFor="journey-event">For</label><select id="journey-event" value={selectedEventId} onChange={(event) => setSelectedEventId(event.target.value)}>{dashboard.exchanges.map((event) => <option key={event.id} value={event.id}>{event.name}</option>)}</select></div>
      <JourneyPath currentStep={journeyIndex} eventId={selectedEvent.id} />
      <NextStepCard index={journeyIndex} event={selectedEvent} />
    </>}
    <section className="content-section exchange-section">
      <div className="section-row"><div><p className="eyebrow">Your exchanges</p><h2>A little calendar of merry.</h2></div><a className="text-link" href="#/events">View all <Icon name="arrow" size={16} /></a></div>
      <div className="exchange-strip">{dashboard.exchanges.map((event) => <EventCard event={event} key={event.id} />)}<a className="new-event-card" href="#/create-event"><Icon name="plus" /><strong>New event</strong><span>Start a fresh exchange</span></a></div>
    </section>
    <section className="content-section good-to-know">
      <div className="section-row"><div><p className="eyebrow">Good to know</p><h2>Two gentle reminders.</h2></div></div>
      <div className="good-to-know-grid">
        {latest && <a className="good-card" href={latestRoute}><span className="good-card-icon"><Icon name="gift" /></span><div><small>Latest notification</small><strong>{latest.title}</strong><p>{latest.message}</p></div><Icon name="arrow" /></a>}
        {dashboard.wishlistPeek[0] && <a className="good-card" href="#/wishlist"><span className="good-card-icon"><Icon name="heart" /></span><div><small>Wishlist peek</small><strong>{dashboard.wishlistPeek[0].title}</strong><p>{dashboard.wishlistPeek[1]?.title || dashboard.wishlistPeek[0].note}</p></div><Icon name="arrow" /></a>}
      </div>
    </section>
  </>
}

function EventCard({ event }) {
  return <TiltCard className="event-card" data-cursor="open"><div className="event-art">{event.drawn ? '🏡' : '🎄'}</div><div className="event-card-body"><div className="event-tags"><span className={event.drawn ? 'tag-green' : 'tag-berry'}>{event.status}</span><span>{event.role}</span></div><h3>{event.name}</h3><div className="event-meta"><span><Icon name="calendar" size={15} />{event.date}</span><span><Icon name="gift" size={15} />{event.budget} budget</span></div><a className="text-link" href={`#/event/${event.id}`}>View event <Icon name="arrow" size={16} /></a></div></TiltCard>
}

function EventGrid({ events }) {
  return <div className="event-grid">{events.map((event) => <EventCard event={event} key={event.id} />)}</div>
}

function EventsPage({ mine = false }) {
  const [tab, setTab] = useState(mine ? 'hosting' : 'discover')
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    listEvents({ scope: tab === 'hosting' ? 'hosting_attending' : 'discover', limit: 100 })
      .then((data) => active && setEvents(data.items))
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [tab])

  function changeTab(nextTab) {
    setLoading(true)
    setError('')
    setTab(nextTab)
  }

  return <>
    <PageIntro eyebrow="The gift exchange" title="Secret Santa Events" copy="Keep every invitation, wishlist and draw in one calm place." action={<div className="intro-actions"><a className="button button-outline" href="#/join-event">Join event</a><a className="button button-primary" href="#/create-event"><Icon name="plus" size={18} />Create event</a></div>} />
    <div className="event-tabs" role="tablist" aria-label="Event views">
      <button role="tab" aria-selected={tab === 'hosting'} className={tab === 'hosting' ? 'active' : ''} onClick={() => changeTab('hosting')}>Hosting & attending</button>
      <button role="tab" aria-selected={tab === 'discover'} className={tab === 'discover' ? 'active' : ''} onClick={() => changeTab('discover')}>Discover</button>
    </div>
    {loading ? <PageLoading /> : error ? <PageError error={error} /> : tab === 'hosting'
      ? <EventGrid events={events} />
      : <><div className="discover-note"><p>Explore the exchanges already in your circle.</p><span>{events.length} exchanges</span></div><EventGrid events={events} /></>}
  </>
}

function FormPage({ type }) {
  const isCreate = type === 'create'
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    const form = new FormData(event.currentTarget)
    try {
      if (isCreate) {
        const date = form.get('event_date')
        await createEvent({
          name: form.get('name'),
          description: form.get('description') || '',
          event_date: new Date(`${date}T00:00:00Z`).toISOString(),
          budget: Number(form.get('budget')),
        })
      } else {
        await joinEvent(String(form.get('invite_code')).trim())
      }
      setDone(true)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return <>
    <a className="back-link" href="#/events"><Icon name="back" size={17} />All events</a>
    <div className="form-page-head"><p className="eyebrow">{isCreate ? 'Host an exchange' : 'You’re invited'}</p><h1>{isCreate ? 'Create' : 'Join'} <span className="script-accent">Event</span></h1><p>{isCreate ? 'Give your exchange a name, set a budget, and make it yours.' : 'Enter the invitation code shared by your host.'}</p></div>
    <div className="form-progress" aria-label="Form progress"><span className="complete">1</span><i /><span className="complete">2</span><i /><span>3</span></div>
    {error && <PageError error={error} />}
    <form className="wide-form" onSubmit={submit}>{isCreate ? <>
      <label>Event name<input name="name" required placeholder="Christmas at the Cabin" /></label>
      <label>Details for guests<textarea name="description" placeholder="What should guests know?" /></label>
      <div className="form-columns"><label>Exchange date<input name="event_date" required type="date" defaultValue="2026-12-31" /></label><label>Gift budget ($)<input name="budget" required type="number" defaultValue="35" min="0" /></label></div>
      <Button type="submit" icon="arrow" disabled={busy}>{busy ? 'Creating…' : 'Create exchange'}</Button>
    </> : <>
      <label>Invitation code<input name="invite_code" required placeholder="e.g. MERRY26" /></label>
      <p className="helper-text">Enter the invitation code shared by your host.</p>
      <Button type="submit" icon="arrow" disabled={busy}>{busy ? 'Joining…' : 'Join exchange'}</Button>
    </>}</form>
    <Modal open={done} onClose={() => setDone(false)} title={isCreate ? 'Exchange created!' : 'You’re on the list!'}><div className="success-card"><div className="success-icon"><Icon name="check" /></div><p>{isCreate ? 'Your friends can now join your merry little exchange.' : 'Your host will let you know when names are drawn.'}</p><a className="button button-primary" href="#/events">View my events <Icon name="arrow" size={18} /></a></div></Modal>
  </>
}

function EventPage({ id }) {
  const [event, setEvent] = useState(null)
  const [participants, setParticipants] = useState([])
  const [wishlist, setWishlist] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [drawOpen, setDrawOpen] = useState(false)
  const [drawDone, setDrawDone] = useState(false)
  const [drawBusy, setDrawBusy] = useState(false)

  useEffect(() => {
    let active = true
    Promise.all([getEvent(id), listParticipants(id, { limit: 100 })])
      .then(([eventData, participantData]) => {
        if (!active) return
        setEvent(eventData)
        setParticipants(participantData.items)
        if (eventData.drawn) {
          getAssignment(id)
            .then(async (assignment) => {
              if (!active || !assignment.revealed) return
              const data = await getMatchedWishlist(id)
              if (active) setWishlist(data.items)
            })
            .catch(() => {})
        }
      })
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [id])

  async function handleDraw() {
    if (drawBusy) return
    setDrawBusy(true)
    try {
      await drawNames(id)
      setEvent((current) => current ? { ...current, drawn: true, status: 'Names drawn' } : current)
      setDrawOpen(false)
      setDrawDone(true)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setDrawBusy(false)
    }
  }

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />
  if (!event) return <PageError error="Event not found." />

  return <>
    <a className="back-link" href="#/events"><Icon name="back" size={17} />All events</a>
    <Banner className="event-detail-banner">
      <div className="event-detail-head"><div><p className="eyebrow">You’re {event.role.toLowerCase()}</p><h1><AccentTitle>{event.name}</AccentTitle></h1><p>{event.description}</p></div><span className={event.drawn ? 'status-pill status-green' : 'status-pill status-berry'}>{event.status}</span></div>
      <div className="event-facts"><div><Icon name="calendar" /><span>Gift exchange<strong>{event.date}</strong></span></div><div><Icon name="gift" /><span>Gift budget<strong>{event.budget}</strong></span></div><div><Icon name="users" /><span>Participants<strong>{event.participants}</strong></span></div></div>
    </Banner>
    <JourneyPath currentStep={event.drawn ? 3 : 2} eventId={id} compact />
    <section className="participant-strip"><div><p className="eyebrow">Taking part</p><h2>{participants.length} familiar faces.</h2></div><div>{participants.map((participant) => <span key={participant.participant_id} title={participant.name}>{participant.name.split(' ').map((part) => part[0]).join('')}</span>)}</div></section>
    <section className="workshop"><div className="section-row"><div><p className="eyebrow">Exchange workshop</p><h2>What happens next.</h2></div>{event.drawn ? <a className="button button-primary" href={`#/event/${id}/assignment`}>View assignment <Icon name="arrow" /></a> : event.role === 'Hosting' ? <button className="button button-primary" onClick={() => setDrawOpen(true)}><Icon name="sparkle" />Draw names</button> : <span />}</div><div className="workshop-grid"><a href={`#/event/${id}/participants`}><Icon name="users" /><strong>{event.role === 'Hosting' ? 'Manage participants' : 'View participants'}</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/assignment`}><Icon name="sparkle" /><strong>My assignment</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/santa`}><Icon name="heart" /><strong>My Secret Santa</strong><Icon name="arrow" size={17} /></a><a href={`#/event/${id}/wishlist`}><Icon name="gift" /><strong>Friend’s wishlist</strong><Icon name="arrow" size={17} /></a></div></section>
    <section className="event-wishlist-preview"><div className="section-row"><div><p className="eyebrow">Wishlist preview</p><h2>A few thoughtful ideas.</h2></div><a className="text-link" href={`#/event/${id}/wishlist`}>Open wishlist <Icon name="arrow" /></a></div><div className="event-wishlist-grid">{wishlist.map((item) => <article key={item.id}><span>{item.image}</span><div><strong>{item.title}</strong><small>{item.price}</small></div></article>)}</div></section>
    <Modal open={drawOpen} onClose={() => setDrawOpen(false)} title="Ready to draw names?"><p>Everyone’s names will be assigned in secret. You can’t undo this draw.</p><button className="button button-primary" onClick={handleDraw} disabled={drawBusy}><Icon name="sparkle" />{drawBusy ? 'Drawing…' : 'Draw names now'}</button></Modal>
    <Toast open={drawDone} message="Names drawn — the sparkle has begun!" />
  </>
}

function AssignmentPage({ id }) {
  const [event, setEvent] = useState(null)
  const [assignment, setAssignment] = useState(null)
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getEvent(id)
      .then(async (eventData) => {
        if (!active) return
        setEvent(eventData)
        if (!eventData.drawn) {
          setStatus('pending')
          return
        }
        try {
          const assignmentData = await getAssignment(id)
          if (!active) return
          setAssignment(assignmentData)
          setStatus(assignmentData.revealed ? 'completed' : 'ready')
        } catch (requestError) {
          if (!active) return
          if (requestError?.status === 400) setStatus('pending')
          else if (requestError?.status === 404) setStatus('empty')
          else throw requestError
        }
      })
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [id])

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />
  if (!event) return <PageError error="Event not found." />

  const statusCopy = {
    pending: ['Waiting for the draw', 'The host has not drawn names yet. Check back after the exchange is ready.'],
    ready: ['Your assignment is ready', 'Your assigned person is hidden until you reveal the assignment.'],
    completed: ['Assignment revealed', 'You have revealed your Secret Santa assignment.'],
    empty: ['Assignment unavailable', 'No assignment was found for this event.'],
  }[status] || ['Checking assignment', 'We are checking your assignment status.']

  return <>
    <a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a>
    <PageIntro eyebrow={event.name} title="My Assignment" copy="Your Secret Santa status, kept private until you are ready." />
    <section className="assignment-status-card">
      <span className={`status-pill ${status === 'completed' ? 'status-green' : 'status-berry'}`}>{status === 'completed' ? 'Revealed' : status === 'ready' ? 'Ready' : status === 'pending' ? 'Pending' : 'Unavailable'}</span>
      <h2>{statusCopy[0]}</h2>
      <p>{statusCopy[1]}</p>
      {status === 'completed' && <div className="assignment-name"><span>Your assigned person</span><strong>{assignment.matchedUserName}</strong><small>Gift budget: ${assignment.budget}</small></div>}
      {status === 'ready' && <a className="button button-primary" href={`#/event/${id}/reveal`}>Reveal assignment <Icon name="sparkle" /></a>}
      {status === 'completed' && <div className="assignment-actions"><a className="button button-outline" href={`#/event/${id}/reveal`}>View reveal</a><a className="button button-primary" href={`#/event/${id}/wishlist`}>View friend’s wishlist <Icon name="arrow" /></a></div>}
      {status === 'pending' && <a className="button button-outline" href={`#/event/${id}`}>Return to event</a>}
    </section>
    <section className="event-facts assignment-facts"><div><Icon name="calendar" /><span>Gift exchange<strong>{event.date}</strong></span></div><div><Icon name="gift" /><span>Gift budget<strong>{event.budget}</strong></span></div><div><Icon name="users" /><span>Participants<strong>{event.participants}</strong></span></div></section>
  </>
}

function ParticipantsPage({ id }) {
  const [event, setEvent] = useState(null)
  const [participants, setParticipants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copyStatus, setCopyStatus] = useState('')
  const [removeBusyId, setRemoveBusyId] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([getEvent(id), listParticipants(id, { limit: 100 })])
      .then(([eventData, participantData]) => {
        if (!active) return
        setEvent(eventData)
        setParticipants(participantData.items)
      })
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [id])

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(event.code)
      setCopyStatus('Invite code copied.')
    } catch {
      setCopyStatus('Unable to copy invite code.')
    }
    window.setTimeout(() => setCopyStatus(''), 2400)
  }

  async function remove(participantId) {
    setRemoveBusyId(participantId)
    setError('')
    try {
      await removeParticipant(id, participantId)
      setParticipants((current) => current.filter((participant) => participant.participant_id !== participantId))
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setRemoveBusyId('')
    }
  }

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />
  if (!event) return <PageError error="Event not found." />

  return <>
    <a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a>
    <div className="form-page-head"><p className="eyebrow">{event.name}</p><h1><AccentTitle>{event.role === 'Hosting' ? 'Manage Participants' : 'Participants'}</AccentTitle></h1><p>{participants.length} taking part in this exchange.</p></div>
    <section className="guest-card"><div className="guest-card-head"><h2>Guest list</h2>{event.code && <button className="copy-code" onClick={copyCode}>Code: {event.code}</button>}</div>
      {participants.map((participant) => <div className="guest-row" key={participant.participant_id}><div className="guest-avatar">{participant.name[0]}</div><div><strong>{participant.name}{participant.is_current_user && ' (you)'}</strong><small>{participant.email}</small></div>{event.role === 'Hosting' && !participant.is_current_user && <button className="copy-code" onClick={() => remove(participant.participant_id)} disabled={removeBusyId === participant.participant_id}>{removeBusyId === participant.participant_id ? 'Removing…' : 'Remove'}</button>}</div>)}
    </section>
    <Toast open={Boolean(copyStatus)} message={copyStatus} />
  </>
}

function RevealPage({ id, santa = false }) {
  const [event, setEvent] = useState(null)
  const [assignment, setAssignment] = useState(null)
  const [secretSanta, setSecretSanta] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getEvent(id)
      .then(async (eventData) => {
        if (!active) return
        setEvent(eventData)
        if (eventData.drawn) {
          const data = santa ? await getSecretSanta(id) : await getAssignment(id)
          if (!active) return
          if (santa) setSecretSanta(data)
          else setAssignment(data)
        }
      })
      .catch((requestError) => {
        if (!active) return
        if (santa && requestError?.status === 400) {
          setSecretSanta(null)
          return
        }
        setError(errorMessage(requestError))
      })
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [id, santa])

  async function reveal() {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      setAssignment(await revealAssignment(id))
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />
  if (!event) return <PageError error="Event not found." />

  const waiting = !event.drawn || (santa ? !secretSanta?.revealed : !assignment)
  const revealed = santa ? secretSanta?.revealed : assignment?.revealed
  const name = santa ? secretSanta?.secretSantaName : assignment?.matchedUserName

  return <div className="reveal-page"><a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a><div className="reveal-card"><Snow /><p className="eyebrow">{event.name}</p>
    {waiting ? <><h1><AccentTitle>{santa ? 'My Secret Santa' : 'Your Assignment'}</AccentTitle></h1><p>{santa ? 'Your Secret Santa has not been revealed yet.' : 'The names haven’t been drawn yet. Check back after the host runs the draw.'}</p></>
      : revealed ? <><p className="reveal-name">{name}</p><p>{santa ? 'This person selected you.' : 'You’re their Secret Santa!'} Your gift budget is ${assignment?.budget || event.budgetValue}.</p><a className="button button-primary" href={`#/event/${id}/wishlist`}>See their wishlist <Icon name="arrow" size={18} /></a></>
        : <><h1><AccentTitle>{santa ? 'My Secret Santa' : 'Your Assignment'}</AccentTitle></h1><p>{santa ? 'Curious who picked your name? Unwrap your spoiler when you’re ready.' : 'A very special name is tucked inside. Ready to unwrap your match?'}</p><GiftBox revealed={false} onReveal={reveal} />{busy && <p>Unwrapping…</p>}</>}
  </div></div>
}

function FriendWishlist({ id }) {
  const [assignment, setAssignment] = useState(null)
  const [wishlist, setWishlist] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getAssignment(id)
      .then(async (data) => {
        if (!active) return
        setAssignment(data)
        if (data.revealed) {
          const matched = await getMatchedWishlist(id)
          if (active) setWishlist(matched)
        }
      })
      .catch((requestError) => {
        if (!active) return
        if (requestError?.status === 400) {
          setAssignment({ revealed: false })
          return
        }
        setError(errorMessage(requestError))
      })
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [id])

  if (loading) return <PageLoading />
  if (error) return <PageError error={error} />

  return <>
    <a className="back-link" href={`#/event/${id}`}><Icon name="back" size={17} />Back to event</a>
    <div className="form-page-head"><p className="eyebrow">Thoughtful gifting</p><h1><AccentTitle>Friend’s Wishlist</AccentTitle></h1><p>Reveal your assignment to see your match’s gift ideas.</p></div>
    {!assignment?.revealed ? <div className="empty-card"><div className="empty-icon"><Icon name="lock" /></div><h2>Not revealed yet</h2><p>Your match’s wishlist will appear here after you unwrap your assignment.</p><a className="button button-outline" href={`#/event/${id}/reveal`}>Go to assignment <Icon name="arrow" size={18} /></a></div>
      : wishlist?.items.length ? <><p className="eyebrow">{wishlist.matchedUserName}’s wishlist</p><div className="wishlist-grid">{wishlist.items.map((item) => <article className="wishlist-card" key={item.id}><div className="wishlist-front"><div className="wishlist-image">{item.image}</div><div className="wishlist-body"><span className="wishlist-tag">{item.tag}</span><div className="wishlist-title"><h3>{item.title}</h3><strong>{item.price}</strong></div><p>{item.note}</p></div></div></article>)}</div></>
        : <div className="empty-card"><div className="empty-icon"><Icon name="gift" /></div><h2>No gift ideas yet</h2><p>{wishlist?.matchedUserName || 'Your friend'} has not added any wishlist items.</p></div>}
  </>
}

function WishlistPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState({ title: '', description: '', price: '20', tag: 'nice_to_have', image: '🎁' })
  const [busy, setBusy] = useState(false)
  const [removeBusyId, setRemoveBusyId] = useState('')
  const [error, setError] = useState('')
  const [toast, setToast] = useState(false)
  const [toastMessage, setToastMessage] = useState('')

  useEffect(() => {
    let active = true
    listWishlist({ limit: 100 })
      .then((data) => active && setItems(data.items))
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  function openAdd() {
    setEditingId(null)
    setForm({ title: '', description: '', price: '20', tag: 'nice_to_have', image: '🎁' })
    setModal(true)
  }

  function openEdit(item) {
    setEditingId(item.id)
    setForm({ title: item.title, description: item.note, price: String(item.priceValue), tag: item.tagValue, image: item.image })
    setModal(true)
  }

  async function saveGift(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const payload = {
        title: form.title.trim(),
        description: form.description.trim(),
        price: Number(form.price),
        tag: form.tag,
        image: form.image,
      }
      const saved = editingId
        ? await updateWishlist(editingId, payload)
        : await createWishlist(payload)
      setItems((current) => editingId
        ? current.map((item) => item.id === editingId ? saved : item)
        : [...current, saved])
      setModal(false)
      setToastMessage(editingId ? 'Gift idea updated.' : 'Gift idea saved.')
      setToast(true)
      window.setTimeout(() => setToast(false), 2400)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  async function remove(itemId) {
    if (removeBusyId) return
    setRemoveBusyId(itemId)
    setError('')
    try {
      await deleteWishlist(itemId)
      setItems((current) => current.filter((item) => item.id !== itemId))
      setToastMessage('Gift idea removed.')
      setToast(true)
      window.setTimeout(() => setToast(false), 2400)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setRemoveBusyId('')
    }
  }

  if (loading) return <PageLoading />

  return <>
    <PageIntro eyebrow="Thoughtful gifting" title="My Wishlist" copy="Give your Secret Santa a few ideas they can actually use." action={<Button onClick={openAdd} icon="plus">Add gift</Button>} />
    {error && <PageError error={error} />}
    {items.length ? <div className="wishlist-grid">{items.map((item) => <article className="wishlist-item" key={item.id}>
      <div className="wishlist-card wishlist-flip">
        <div className="wishlist-front"><div className="wishlist-image">{item.image}</div><div className="wishlist-body"><span className="wishlist-tag">{item.tag}</span><div className="wishlist-title"><h3>{item.title}</h3><strong>{item.price}</strong></div><p>{item.note}</p></div></div>
        <div className="wishlist-back"><p className="eyebrow">Gift detail</p><h3>{item.title}</h3><p>{item.note}</p><strong>{item.price}</strong></div>
      </div>
      <div className="card-actions">
        <button type="button" onClick={() => openEdit(item)}>Edit</button>
        <button type="button" onClick={() => remove(item.id)} disabled={removeBusyId === item.id}>{removeBusyId === item.id ? 'Removing…' : 'Remove'}</button>
      </div>
    </article>)}</div>
      : <div className="empty-card"><div className="empty-icon"><Icon name="gift" /></div><h2>Your wishlist is a blank page.</h2><p>Add one thoughtful idea and give your Secret Santa a lovely place to begin.</p><Button onClick={openAdd} icon="plus">Add your first gift</Button></div>}
    <Modal open={modal} onClose={() => setModal(false)} title={editingId ? 'Edit gift idea' : 'Add a gift idea'}><form className="modal-form" onSubmit={saveGift}>
      <label>Gift name<input autoFocus required value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="A cozy holiday gift" /></label>
      <label>Why you’d love it<textarea value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Tell your Secret Santa a little more..." /></label>
      <label>Price<input required type="number" min="0" step="0.01" value={form.price} onChange={(event) => setForm({ ...form, price: event.target.value })} /></label>
      <label>Tag<select value={form.tag} onChange={(event) => setForm({ ...form, tag: event.target.value })}><option value="most_wanted">Most wanted</option><option value="nice_to_have">Nice to have</option></select></label>
      <label>Icon or image text<input value={form.image} onChange={(event) => setForm({ ...form, image: event.target.value })} /></label>
      <Button type="submit" icon="check" disabled={busy}>{busy ? 'Saving…' : 'Save gift'}</Button>
    </form></Modal>
    <Toast open={toast} message={toastMessage} />
  </>
}

function NotificationsPage() {
  const [notifications, setNotifications] = useState([])
  const [unread, setUnread] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([getNotifications({ limit: 100 }), getUnreadCount()])
      .then(([notificationData, unreadData]) => {
        if (!active) return
        setNotifications(notificationData.items)
        setUnread(unreadData)
      })
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  async function markAll() {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await markAllNotificationsRead()
      setNotifications((current) => current.map((item) => ({ ...item, read: true })))
      setUnread(0)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  async function markRead(notification) {
    if (notification.read) return
    try {
      await markNotificationRead(notification.id)
      setNotifications((current) => current.map((item) => item.id === notification.id ? { ...item, read: true } : item))
      setUnread((current) => Math.max(0, current - 1))
    } catch (requestError) {
      setError(errorMessage(requestError))
    }
  }

  if (loading) return <PageLoading />

  function notificationRoute(notification) {
    if (!notification.eventId) return '#/notifications'
    return notification.type === 'assignment_ready'
      ? `#/event/${notification.eventId}/reveal`
      : `#/event/${notification.eventId}`
  }

  return <>
    <PageIntro eyebrow="Updates from the workshop" title="Notifications" copy={unread ? `${unread} unread update${unread === 1 ? '' : 's'}.` : 'You’re all caught up.'} action={<Button variant="outline" onClick={markAll} disabled={busy}>{busy ? 'Updating…' : 'Mark all as read'}</Button>} />
    {error && <PageError error={error} />}
    <div className="notification-list">{notifications.map((notification) => <a className={`notification-card ${notification.read ? 'is-read' : ''}`} href={notificationRoute(notification)} key={notification.id} onClick={() => markRead(notification)}><span className="notification-icon"><Icon name={notification.type === 'assignment_ready' ? 'gift' : 'calendar'} /></span><span><strong>{notification.title}</strong><small>{notification.message}</small></span>{!notification.read && <b>New</b>}</a>)}</div>
  </>
}

function ProfilePage({ profile, error }) {
  if (error) return <PageError error={error} />
  if (!profile) return <PageLoading />
  return <><PageIntro eyebrow="Your account" title="My Profile" copy="A little about the person behind the presents." action={<a className="button button-outline" href="#/edit-profile">Edit profile</a>} /><section className="profile-card"><div className="profile-avatar">{profile.name[0]}</div><h2>{profile.name}</h2><p>{profile.email}</p><p>{profile.description}</p></section></>
}

function EditProfilePage({ profile, profileError, onProfileUpdated }) {
  const [form, setForm] = useState(() => ({
    name: profile?.name || '',
    email: profile?.email || '',
    description: profile?.description || '',
  }))
  const [saved, setSaved] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    setSaved(false)
    try {
      const updated = await updateMe({
        name: form.name.trim(),
        email: form.email.trim(),
        description: form.description.trim(),
      })
      onProfileUpdated(updated)
      setSaved(true)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  if (profileError) return <PageError error={profileError} />
  if (!profile) return <PageLoading />
  return <><a className="back-link" href="#/profile"><Icon name="back" size={17} />My profile</a><div className="form-page-head"><h1><AccentTitle>Edit Profile</AccentTitle></h1><p>Update the details shown in your workshop.</p></div>{saved && <div className="inline-success"><Icon name="check" size={17} />Profile saved</div>}{error && <PageError error={error} />}<form className="wide-form" onSubmit={submit}><label>Full name<input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required /></label><label>Email address<input value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} type="email" required /></label><label>About you<textarea value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></label><Button type="submit" icon="check" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</Button></form></>
}

function SettingsPage({ onLogout }) {
  const [prefs, setPrefs] = useState({ reminders: true, invitations: true, wishlist: true })
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [logoutBusy, setLogoutBusy] = useState(false)
  const [error, setError] = useState('')
  const [logoutError, setLogoutError] = useState('')

  useEffect(() => {
    let active = true
    getSettings()
      .then((data) => active && setPrefs(data))
      .catch((requestError) => active && setError(errorMessage(requestError)))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  async function toggle(key) {
    if (busy) return
    const previous = prefs
    const next = { ...prefs, [key]: !prefs[key] }
    setPrefs(next)
    setBusy(true)
    setError('')
    try {
      setPrefs(await updateSettings(next))
    } catch (requestError) {
      setPrefs(previous)
      setError(errorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  async function handleLogout() {
    setLogoutBusy(true)
    setLogoutError('')
    try {
      await onLogout()
    } catch (authError) {
      setLogoutError(friendlyAuthError(authError))
    } finally {
      setLogoutBusy(false)
    }
  }

  if (loading) return <PageLoading />
  return <><PageIntro eyebrow="Your account" title="Settings" copy="Make the workshop work for you." /><section className="settings-card"><h2>Notification preferences</h2>{[['reminders','Exchange reminders','Get a nudge before it’s time to exchange gifts.'],['invitations','Invitation updates','Hear when there’s news about an invitation.'],['wishlist','Wishlist updates','Hear when your Secret Santa match updates their list.']].map(([key,title,copy]) => <label className="toggle-row" key={key}><span><strong>{title}</strong><small>{copy}</small></span><input type="checkbox" checked={prefs[key]} onChange={() => toggle(key)} disabled={busy} /><i /></label>)}{error && <PageError error={error} />}{logoutError && <div className="auth-message auth-error" role="alert">{logoutError}</div>}<div className="settings-actions"><a href="#/forgot-password">Reset password</a><button onClick={handleLogout} disabled={logoutBusy}>{logoutBusy ? 'Logging out…' : 'Log out'}</button></div></section></>
}

const publicRoutes = new Set(['/', '/signup', '/login', '/verify-email'])
const protectedRoutes = new Set(['/dashboard', '/events', '/my-events', '/create-event', '/join-event', '/wishlist', '/notifications', '/profile', '/edit-profile', '/settings'])
function isProtectedRoute(route) {
  return protectedRoutes.has(route) || /^\/event\/[^/]+(?:\/(participants|assignment|reveal|santa|wishlist))?$/.test(route)
}

function App() {
  const route = useHashRoute()
  const [authUser, setAuthUser] = useState(null)
  const [authChecked, setAuthChecked] = useState(false)
  const [profile, setProfile] = useState(null)
  const [profileError, setProfileError] = useState('')
  const [unreadCount, setUnreadCount] = useState(0)

  useEffect(() => {
    let mounted = true
    getAuthenticatedUser()
      .then((user) => { if (mounted) setAuthUser(user) })
      .catch(() => { if (mounted) setAuthUser(null) })
      .finally(() => { if (mounted) setAuthChecked(true) })
    return () => { mounted = false }
  }, [])

  useEffect(() => {
    if (!authUser) {
      return
    }
    let active = true
    Promise.all([getMe(), getUnreadCount()])
      .then(([profileData, unreadData]) => {
        if (!active) return
        setProfile(profileData)
        setUnreadCount(unreadData)
      })
      .catch((requestError) => {
        if (active) setProfileError(errorMessage(requestError))
      })
    return () => { active = false }
  }, [authUser])

  useEffect(() => {
    const handleExpired = () => {
      logoutUser()
        .catch(() => {})
        .finally(() => {
          setAuthUser(null)
          setProfile(null)
          setUnreadCount(0)
          go('/login')
        })
    }
    window.addEventListener('auth-expired', handleExpired)
    return () => window.removeEventListener('auth-expired', handleExpired)
  }, [])

  useEffect(() => {
    if (!authChecked) return
    if (!authUser && isProtectedRoute(route)) go('/login')
    else if (authUser && publicRoutes.has(route)) go('/dashboard')
  }, [authChecked, authUser, route])

  const handleAuthenticated = useCallback((user) => {
    setAuthUser(user)
    setProfileError('')
    go('/dashboard')
  }, [])

  const handleLogout = useCallback(async () => {
    await logoutUser()
    setAuthUser(null)
    setProfile(null)
    setProfileError('')
    setUnreadCount(0)
    go('/login')
  }, [])

  const handleProfileUpdated = useCallback((updated) => {
    setProfile(updated)
    setProfileError('')
  }, [])

  const content = useMemo(() => {
    if (isProtectedRoute(route) && (!authChecked || !authUser)) return <AuthChecking />
    if (route === '/') return <EditorialLandingPage />
    if (route === '/signup') return <AuthPage kind="signup" onAuthenticated={handleAuthenticated} />
    if (route === '/login') return <AuthPage kind="login" onAuthenticated={handleAuthenticated} />
    if (route === '/verify-email') return <AuthPage kind="verify" onAuthenticated={handleAuthenticated} />
    if (route === '/forgot-password') return <AuthPage kind="forgot" onAuthenticated={handleAuthenticated} />
    if (route === '/reset-password') return <AuthPage kind="reset" onAuthenticated={handleAuthenticated} />
    const shell = (children) => <AppShell route={route} onLogout={handleLogout} userName={profile?.name || 'Friend'} unreadCount={unreadCount}>{children}</AppShell>
    if (route === '/dashboard') return shell(<DashboardPage />)
    if (route === '/events') return shell(<EventsPage />)
    if (route === '/my-events') return shell(<EventsPage mine />)
    if (route === '/create-event') return shell(<FormPage type="create" />)
    if (route === '/join-event') return shell(<FormPage type="join" />)
    if (route === '/wishlist') return shell(<WishlistPage />)
    if (route === '/notifications') return shell(<NotificationsPage />)
    if (route === '/profile') return shell(<ProfilePage profile={profile} error={profileError} />)
    if (route === '/edit-profile') return shell(<EditProfilePage key={profile?.id || 'profile-loading'} profile={profile} profileError={profileError} onProfileUpdated={handleProfileUpdated} />)
    if (route === '/settings') return shell(<SettingsPage onLogout={handleLogout} />)
    const eventMatch = route.match(/^\/event\/([^/]+)(?:\/(participants|assignment|reveal|santa|wishlist))?$/)
    if (eventMatch) {
      const [, id, sub] = eventMatch
      if (!sub) return shell(<EventPage id={id} />)
      if (sub === 'participants') return shell(<ParticipantsPage id={id} />)
      if (sub === 'assignment') return shell(<AssignmentPage id={id} />)
      if (sub === 'reveal') return shell(<RevealPage id={id} />)
      if (sub === 'santa') return shell(<RevealPage id={id} santa />)
      return shell(<FriendWishlist id={id} />)
    }
    return <NotFoundPage />
  }, [route, authChecked, authUser, handleAuthenticated, handleLogout, handleProfileUpdated, profile, profileError, unreadCount])

  return <><CustomCursor /><PageTransition route={route}>{content}</PageTransition></>
}

export default App
