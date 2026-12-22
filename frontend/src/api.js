import { onThisComputer } from './device.js'

const SIGNED_OUT = 'plant-signed-out'

export function onSignedOut(action) {
  window.addEventListener(SIGNED_OUT, action)
  return () => window.removeEventListener(SIGNED_OUT, action)
}

async function request(path, method = 'GET', body) {
  const isFile = body instanceof Blob
  let response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body && { 'Content-Type': isFile ? body.type : 'application/json' },
      body: isFile ? body : body && JSON.stringify(body),
    })
  } catch {
    throw new Error(
      onThisComputer
        ? 'The app is not running. Start it again, then retry.'
        : 'Cannot reach the app. Check that this device is on the home Wi-Fi, and that the computer with the app is awake.',
    )
  }
  if (response.ok) return response.json()
  if (response.status === 401) window.dispatchEvent(new Event(SIGNED_OUT))

  const { detail } = await response.json().catch(() => ({}))
  if (typeof detail === 'string') throw new Error(detail)
  if (Array.isArray(detail)) {
    throw new Error(detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join('. '))
  }
  throw new Error(`Something went wrong (error ${response.status}). Nothing was saved.`)
}

export const loadAccess = () => request('/access')
export const signIn = (pin) => request('/access/sign-in', 'POST', { pin })
export const openToWifi = (pin) => request('/access', 'PUT', { pin })
export const closeToWifi = () => request('/access', 'DELETE')

export const loadToday = () => request('/today')
export const loadPlants = () => request('/plants')
export const addPlant = (details) => request('/plants', 'POST', details)
export const savePlant = (id, changes) => request(`/plants/${id}`, 'PATCH', changes)
export const savePhoto = (id, file) => request(`/plants/${id}/photo`, 'POST', file)
export const saveCare = (id, record) => request(`/plants/${id}/events`, 'POST', record)
export const undoEvent = (id) => request(`/events/${id}/undo`, 'POST')

export const loadReminders = () => request('/reminders/pending')
export const claimAlert = (id) => request(`/reminders/${id}/claim`, 'POST')
export const confirmAlert = (id) => request(`/reminders/${id}/ack`, 'POST')
export const snooze = (hours, requestId) =>
  request('/reminders/snooze', 'POST', { hours, request_id: requestId })
export const cancelSnooze = () => request('/reminders/snooze', 'DELETE')
export const loadSettings = () => request('/settings')
export const saveSettings = (changes) => request('/settings', 'PUT', changes)
