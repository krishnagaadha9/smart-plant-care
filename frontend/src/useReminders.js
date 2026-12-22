import { useCallback, useEffect, useState } from 'react'
import { claimAlert, confirmAlert, loadReminders } from './api.js'
import { newId, onThisComputer } from './device.js'

const POLL_MS = 30_000

/** 'granted', 'denied', 'default' (not asked yet) or 'unsupported'. */
const readPermission = () => ('Notification' in window ? Notification.permission : 'unsupported')

function openToday() {
  window.focus()
  window.location.hash = '#today'
}

export function showNotification(title, body, tag) {
  // Do not set requireInteraction: Chrome on a Mac then sends it through a helper app that needs
  // its own permission in System Settings.
  const notification = new Notification(title, { body, tag })
  notification.onclick = () => {
    openToday()
    notification.close()
  }
  return notification
}

async function deliver({ id, plants }) {
  const { claimed } = await claimAlert(id)
  if (!claimed) return
  const count = plants.length
  const title = `${count} ${count === 1 ? 'plant needs' : 'plants need'} a soil check`
  const notification = showNotification(title, `${plants.join(', ')}. Feel the soil before you water.`, `plants-${id}`)
  // If the system refuses to show it, the claim runs out and it is tried again.
  notification.onshow = () => confirmAlert(id).catch(() => {})
}

/**
 * Asks the app every 30 seconds whether an alert is due, and shows it as a system notification.
 * Browsers allow that only on localhost and https, so other devices on the Wi-Fi do not ask.
 */
export default function useReminders(view) {
  const [state, setState] = useState(null)
  const [permission, setPermission] = useState(readPermission)

  const check = useCallback(async () => {
    if (!onThisComputer) return
    setPermission(readPermission())
    try {
      const latest = await loadReminders()
      setState(latest)
      if (latest.alert && latest.notifications_enabled && readPermission() === 'granted') {
        await deliver(latest.alert)
      }
    } catch {
      // The page itself reports when the app is not running. The next check tries again.
    }
  }, [])

  useEffect(() => {
    check()
  }, [check, view])

  useEffect(() => {
    if (!onThisComputer) return
    const timer = setInterval(check, POLL_MS)
    // Edge does not put a tab to sleep while it holds a lock. The name differs for each tab.
    const release = new AbortController()
    navigator.locks
      ?.request(`plant-alerts-${newId()}`, () => new Promise((resolve) => {
        release.signal.addEventListener('abort', resolve)
      }))
      .catch(() => {})
    return () => {
      clearInterval(timer)
      release.abort()
    }
  }, [check])

  async function allow() {
    setPermission(await Notification.requestPermission())
    check()
  }

  return { state, setState, permission, allow, check }
}
