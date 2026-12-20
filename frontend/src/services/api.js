import { getCognitoIdToken } from './auth'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
const LOCAL_DEV_USER_ID = import.meta.env.VITE_DEV_USER_ID

export class ApiError extends Error {
  constructor(status, detail, code) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

async function authenticatedHeaders(forceRefresh = false) {
  const headers = {}

  try {
    const token = await getCognitoIdToken({ forceRefresh })

    console.log('[Auth Debug]', {
      forceRefresh,
      tokenAvailable: Boolean(token),
      tokenLength: token?.length || 0,
    })

    if (token) headers.Authorization = `Bearer ${token}`
  } catch (error) {
    console.error('[Auth Debug] Token retrieval failed:', error)
  }

  if (import.meta.env.DEV && LOCAL_DEV_USER_ID) {
    headers['X-Dev-User-Id'] = LOCAL_DEV_USER_ID
  }

  console.log('[API Debug] Authorization header attached:', Boolean(headers.Authorization))

  return headers
}
export async function apiRequest(endpoint, options = {}, forceRefresh = false) {
  const headers = {
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(await authenticatedHeaders(forceRefresh)),
    ...options.headers,
  }
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
    body: options.body && typeof options.body !== 'string'
      ? JSON.stringify(options.body)
      : options.body,
  })

  const data = response.status === 204
    ? null
    : await response.json().catch(() => null)

  if (response.status === 401 && !forceRefresh) {
    return apiRequest(endpoint, options, true)
  }
  if (response.status === 401 && forceRefresh && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('auth-expired'))
  }
  if (!response.ok) {
    throw new ApiError(
      response.status,
      data?.detail || `API request failed (${response.status})`,
      data?.code,
    )
  }
  return data
}

function queryString(params) {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value))
  })
  const query = search.toString()
  return query ? `?${query}` : ''
}

function formatEventDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date)
}

function formatCurrency(value) {
  return `$${Number(value).toLocaleString('en-US', {
    maximumFractionDigits: 2,
  })}`
}

export function toFrontendEvent(event) {
  return {
    id: event.event_id,
    name: event.name,
    description: event.description,
    date: formatEventDate(event.event_date),
    dateTime: event.event_date,
    budget: formatCurrency(event.budget),
    budgetValue: Number(event.budget),
    participants: event.participant_count,
    status: event.status === 'names_drawn' ? 'Names drawn' : 'Waiting for draw',
    role: event.role === 'hosting' ? 'Hosting' : 'Attending',
    code: event.invite_code || '',
    drawn: event.drawn,
  }
}

export function toFrontendWishlist(item) {
  return {
    id: item.wishlist_item_id,
    title: item.title,
    price: formatCurrency(item.price),
    priceValue: Number(item.price),
    note: item.description,
    tag: item.tag === 'most_wanted' ? 'Most wanted' : 'Nice to have',
    tagValue: item.tag,
    image: item.image || '🎁',
    createdAt: item.created_at,
    updatedAt: item.updated_at,
  }
}

export function toFrontendProfile(profile) {
  return {
    id: profile.user_id,
    name: profile.name,
    email: profile.email,
    description: profile.description || '',
    createdAt: profile.created_at,
    updatedAt: profile.updated_at,
  }
}

export function toFrontendSettings(settings) {
  return {
    reminders: settings.exchange_reminders,
    invitations: settings.invitation_updates,
    wishlist: settings.wishlist_updates,
  }
}

export function toFrontendNotification(notification) {
  return {
    id: notification.notification_id,
    type: notification.type,
    title: notification.title,
    message: notification.message,
    eventId: notification.event_id,
    read: notification.read,
    createdAt: notification.created_at,
  }
}

export function toFrontendDashboard(dashboard) {
  return {
    userName: dashboard.user_name,
    daysUntilNextExchange: dashboard.days_until_next_exchange,
    journeyStep: dashboard.journey_step,
    currentEventId: dashboard.current_event_id,
    exchangeCount: dashboard.exchange_count,
    drawCompleteCount: dashboard.draw_complete_count,
    wishlistCount: dashboard.wishlist_count,
    exchanges: dashboard.exchanges.map(toFrontendEvent),
    latestNotification: dashboard.latest_notification
      ? toFrontendNotification(dashboard.latest_notification)
      : null,
    wishlistPeek: dashboard.wishlist_peek.map(toFrontendWishlist),
  }
}

export async function getDashboard() {
  return toFrontendDashboard(await apiRequest('/api/v1/dashboard'))
}

export async function listEvents({
  scope = 'hosting_attending',
  role,
  status,
  limit = 20,
  nextToken,
} = {}) {
  const data = await apiRequest(`/api/v1/events${queryString({
    scope,
    role,
    status,
    limit,
    next_token: nextToken,
  })}`)
  return {
    items: data.items.map(toFrontendEvent),
    nextToken: data.next_token,
  }
}

export function createEvent(payload) {
  return apiRequest('/api/v1/events', {
    method: 'POST',
    body: payload,
  }).then(toFrontendEvent)
}

export function joinEvent(inviteCode) {
  return apiRequest('/api/v1/events/join', {
    method: 'POST',
    body: { invite_code: inviteCode },
  }).then(toFrontendEvent)
}

export async function getEvent(eventId) {
  return toFrontendEvent(await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}`))
}

export async function updateEvent(eventId, payload) {
  return toFrontendEvent(await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}`, {
    method: 'PATCH',
    body: payload,
  }))
}

export function deleteEvent(eventId) {
  return apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}`, {
    method: 'DELETE',
  })
}

export function leaveEvent(eventId) {
  return apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/leave`, {
    method: 'POST',
  })
}

export async function listParticipants(eventId, { limit = 100, nextToken } = {}) {
  const data = await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/participants${queryString({
    limit,
    next_token: nextToken,
  })}`)
  return {
    items: data.items,
    nextToken: data.next_token,
  }
}

export function removeParticipant(eventId, participantId) {
  return apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/participants/${encodeURIComponent(participantId)}`, {
    method: 'DELETE',
  })
}

export async function listWishlist({ limit = 100, nextToken } = {}) {
  const data = await apiRequest(`/api/v1/me/wishlist${queryString({
    limit,
    next_token: nextToken,
  })}`)
  return {
    items: data.items.map(toFrontendWishlist),
    nextToken: data.next_token,
  }
}

export async function createWishlist(payload) {
  return toFrontendWishlist(await apiRequest('/api/v1/me/wishlist', {
    method: 'POST',
    body: payload,
  }))
}

export async function updateWishlist(wishlistItemId, payload) {
  return toFrontendWishlist(await apiRequest(`/api/v1/me/wishlist/${encodeURIComponent(wishlistItemId)}`, {
    method: 'PATCH',
    body: payload,
  }))
}

export function deleteWishlist(wishlistItemId) {
  return apiRequest(`/api/v1/me/wishlist/${encodeURIComponent(wishlistItemId)}`, {
    method: 'DELETE',
  })
}

export async function getMatchedWishlist(eventId) {
  const data = await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/matched-wishlist`)
  return {
    eventId: data.event_id,
    matchedUserName: data.matched_user_name,
    budget: Number(data.budget),
    items: data.items.map(toFrontendWishlist),
  }
}

export function drawNames(eventId) {
  return apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/draw`, {
    method: 'POST',
  })
}

export async function getAssignment(eventId) {
  const data = await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/assignment`)
  return {
    eventId: data.event_id,
    matchedUserId: data.matched_user_id,
    matchedUserName: data.matched_user_name,
    budget: Number(data.budget),
    revealed: data.revealed,
    revealedAt: data.revealed_at,
  }
}

export async function revealAssignment(eventId) {
  const data = await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/assignment/reveal`, {
    method: 'POST',
  })
  return {
    eventId: data.event_id,
    matchedUserId: data.matched_user_id,
    matchedUserName: data.matched_user_name,
    budget: Number(data.budget),
    revealed: data.revealed,
    revealedAt: data.revealed_at,
  }
}

export async function getSecretSanta(eventId) {
  const data = await apiRequest(`/api/v1/events/${encodeURIComponent(eventId)}/secret-santa`)
  return {
    eventId: data.event_id,
    secretSantaName: data.secret_santa_name,
    revealed: data.revealed,
    revealedAt: data.revealed_at,
  }
}

export async function getNotifications({ limit = 20, nextToken } = {}) {
  const data = await apiRequest(`/api/v1/notifications${queryString({
    limit,
    next_token: nextToken,
  })}`)
  return {
    items: data.items.map(toFrontendNotification),
    nextToken: data.next_token,
  }
}

export async function getUnreadCount() {
  const data = await apiRequest('/api/v1/notifications/unread-count')
  return data.unread_count
}

export function markNotificationRead(notificationId) {
  return apiRequest(`/api/v1/notifications/${encodeURIComponent(notificationId)}/read`, {
    method: 'POST',
  })
}

export function markAllNotificationsRead() {
  return apiRequest('/api/v1/notifications/read-all', {
    method: 'POST',
  })
}

export async function getMe() {
  return toFrontendProfile(await apiRequest('/api/v1/me'))
}

export async function updateMe(payload) {
  return toFrontendProfile(await apiRequest('/api/v1/me', {
    method: 'PATCH',
    body: payload,
  }))
}

export async function getSettings() {
  return toFrontendSettings(await apiRequest('/api/v1/me/settings'))
}

export async function updateSettings(payload) {
  const data = await apiRequest('/api/v1/me/settings', {
    method: 'PATCH',
    body: {
      exchange_reminders: payload.reminders,
      invitation_updates: payload.invitations,
      wishlist_updates: payload.wishlist,
    },
  })
  return toFrontendSettings(data)
}
