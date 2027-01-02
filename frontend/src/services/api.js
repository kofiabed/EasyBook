const API_BASE = import.meta.env.VITE_API_URL || '/api'
const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL || ''
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY || ''

async function jsonRequest(url, options = {}) {
  let response
  try {
    response = await fetch(url, options)
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error('Could not connect to the authentication service. Check your internet connection and Supabase project URL, then try again.')
    }
    throw error
  }
  const result = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = [result.error_description, result.message, result.msg, result.error]
      .find((value) => typeof value === 'string' && value.trim())
    throw new Error(detail || `Request failed (${response.status}). Please try again.`)
  }
  return result
}

function authHeaders(token) {
  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) throw new Error('Supabase settings are missing. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in Vercel Project Settings → Environment Variables, then redeploy.')
  return { apikey: SUPABASE_ANON_KEY, Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }
}

export async function registerAccount({ name, email, password }) {
  return jsonRequest(`${SUPABASE_URL}/auth/v1/signup`, { method: 'POST', headers: authHeaders(SUPABASE_ANON_KEY), body: JSON.stringify({ email, password, data: { full_name: name } }) })
}

export async function loginAccount({ email, password }) {
  return jsonRequest(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, { method: 'POST', headers: authHeaders(SUPABASE_ANON_KEY), body: JSON.stringify({ email, password }) })
}

export async function resetPassword(email) {
  return jsonRequest(`${SUPABASE_URL}/auth/v1/recover`, { method: 'POST', headers: authHeaders(SUPABASE_ANON_KEY), body: JSON.stringify({ email, redirect_to: window.location.origin }) })
}

export async function logoutAccount(token) {
  if (!token) return
  await jsonRequest(`${SUPABASE_URL}/auth/v1/logout`, { method: 'POST', headers: authHeaders(token) })
}

async function api(path, token, options = {}) {
  if (!token) throw new Error('Please sign in again.')
  return jsonRequest(`${API_BASE}${path}`, { ...options, headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', ...options.headers } })
}

export const getProfile = (token) => api('/me', token)
export const getAppointments = (token) => api('/appointments', token)
export const getAvailability = (token, date) => api(`/availability?date=${encodeURIComponent(date)}`, token)
export const createAppointment = (token, data) => api('/appointments', token, { method: 'POST', body: JSON.stringify(data) })
export const cancelAppointment = (token, id, admin = false) => api(`${admin ? '/admin' : ''}/appointments/${id}/cancel`, token, { method: 'PATCH' })
export const completeAppointment = (token, id) => api(`/admin/appointments/${id}/complete`, token, { method: 'PATCH' })
export const rescheduleAppointment = (token, id, data) => api(`/appointments/${id}/reschedule`, token, { method: 'PATCH', body: JSON.stringify(data) })
export const getAdminAppointments = (token, query = '') => api(`/admin/appointments${query}`, token)
export const getAdminCustomers = (token) => api('/admin/customers', token)

export function mapAppointment(row) {
  const profile = row.customer || row.profiles || {}
  const status = row.status?.[0]?.toUpperCase() + row.status?.slice(1)
  return { id: row.id, reference: row.booking_reference, customer: profile.full_name || row.customer_name || '', email: profile.email || row.customer_email || '', date: row.appointment_date, time: toDisplayTime(row.start_time), rawTime: row.start_time?.slice(0, 5), purpose: row.purpose, notes: row.notes || '', status, statusClass: row.status }
}

export function toDisplayTime(value) {
  if (!value) return ''
  const [hour, minute] = value.slice(0, 5).split(':').map(Number)
  const suffix = hour >= 12 ? 'PM' : 'AM'
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${suffix}`
}

export function to24Hour(value) {
  const match = /^(\d{1,2}):(\d{2})\s(AM|PM)$/i.exec(value)
  if (!match) return value
  let hour = Number(match[1]) % 12
  if (match[3].toUpperCase() === 'PM') hour += 12
  return `${String(hour).padStart(2, '0')}:${match[2]}`
}
