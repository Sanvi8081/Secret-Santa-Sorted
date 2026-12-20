import {
  confirmResetPassword,
  confirmSignUp,
  fetchAuthSession,
  getCurrentUser,
  resendSignUpCode,
  resetPassword,
  signIn,
  signOut,
  signUp,
} from 'aws-amplify/auth'

const normalizeEmail = (email) => email.trim().toLowerCase()

export async function registerUser({ name, email, password }) {
  const normalizedEmail = normalizeEmail(email)
  return signUp({
    username: normalizedEmail,
    password,
    options: { userAttributes: { email: normalizedEmail, name: name.trim() } },
  })
}

export function verifySignUpEmail({ email, code }) {
  return confirmSignUp({ username: normalizeEmail(email), confirmationCode: code.trim() })
}

export function resendSignUpEmailCode(email) {
  return resendSignUpCode({ username: normalizeEmail(email) })
}

export function loginWithEmail(email, password) {
  return signIn({ username: normalizeEmail(email), password })
}

export function beginPasswordReset(email) {
  return resetPassword({ username: normalizeEmail(email) })
}

export function completePasswordReset({ email, code, password }) {
  return confirmResetPassword({
    username: normalizeEmail(email),
    confirmationCode: code.trim(),
    newPassword: password,
  })
}

export function logoutUser() {
  return signOut()
}

export async function getAuthenticatedUser() {
  const session = await fetchAuthSession()
  if (!session.tokens?.idToken) return null
  return getCurrentUser()
}

export async function getCognitoIdToken({ forceRefresh = false } = {}) {
  const session = await fetchAuthSession(forceRefresh ? { forceRefresh: true } : undefined)
  return session.tokens?.idToken?.toString() || null
}

export function isUnconfirmedUserError(error) {
  return error?.name === 'UserNotConfirmedException'
}

export function friendlyAuthError(error) {
  const messages = {
    UsernameExistsException: 'An account with this email already exists. Try logging in instead.',
    InvalidPasswordException: 'Choose a stronger password that meets the account requirements.',
    CodeMismatchException: 'That verification code is incorrect. Check the email and try again.',
    ExpiredCodeException: 'That code has expired. Request a new code and try again.',
    InvalidParameterException: 'The email, code, or password is invalid. Check the details and try again.',
    UserNotConfirmedException: 'Please verify your email address before logging in.',
    NotAuthorizedException: 'The email or password is incorrect, or this action is not allowed.',
    UserNotFoundException: 'We couldn’t find an account with that email address.',
    TooManyRequestsException: 'Too many attempts. Please wait a little and try again.',
    LimitExceededException: 'Too many codes have been requested. Please wait before trying again.',
    AliasExistsException: 'This email address is already linked to an account.',
  }
  return messages[error?.name] || 'We couldn’t complete that request. Please check your details and try again.'
}
