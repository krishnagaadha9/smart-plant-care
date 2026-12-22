import { useCallback, useEffect, useState } from 'react'
import { loadSettings, saveSettings } from './api.js'
import Panel from './Panel.jsx'
import { showNotification } from './useReminders.js'
import WifiPanel from './WifiPanel.jsx'

const PERMISSION = {
  granted: 'Allowed in this browser',
  denied: 'Blocked in this browser. Click the icon left of the address, then allow notifications.',
  default: 'Not allowed yet',
  unsupported: 'Not possible in this browser. Use Chrome or Edge on your computer.',
}

function Switch({ label, checked, disabled, onChange }) {
  return (
    <label className="mt-4 flex min-h-11 items-center gap-3 font-medium">
      <input
        type="checkbox"
        role="switch"
        className="size-5 accent-forest"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      {label}
    </label>
  )
}

export default function SettingsPage({ reminders }) {
  const { permission, allow, check } = reminders
  const [settings, setSettings] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      setSettings(await loadSettings())
    } catch (problem) {
      setError(problem.message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function save(changes) {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      setSettings(await saveSettings(changes))
      setMessage('Saved.')
      check()
    } catch (problem) {
      setError(problem.message)
    }
    setBusy(false)
  }

  function saveTime(event) {
    event.preventDefault()
    save({ reminder_time: new FormData(event.target).get('reminder_time') })
  }

  function testBrowser() {
    setError('')
    setMessage('')
    const notification = showNotification('Test from My Plant Sanctuary', 'Alerts work in this browser.', `test-${Date.now()}`)
    notification.onshow = () => setMessage('Test alert sent. If you did not see it, check Notifications in System Settings.')
    notification.onerror = () => setError('The computer refused to show the alert.')
  }

  if (!settings) return error ? <p role="alert">{error}</p> : <p>Loading settings…</p>

  return (
    <div className="mx-auto grid max-w-3xl gap-6">
      <Panel title="Reminder time">
        <form onSubmit={saveTime} className="mt-4 flex flex-wrap items-end gap-3">
          <label className="font-medium">
            Every day at (India time)
            <input
              key={settings.reminder_time}
              type="time"
              name="reminder_time"
              required
              defaultValue={settings.reminder_time}
              className="field font-normal"
            />
          </label>
          <button className="button-main" disabled={busy}>
            Save time
          </button>
        </form>
        <p className="mt-3 text-sm text-moss">You get one reminder for all plants due that day, and none when nothing is due.</p>
      </Panel>

      <Panel title="Alerts on this computer">
        <Switch
          label="Show the daily alert"
          checked={settings.notifications_enabled}
          disabled={busy}
          onChange={(on) => save({ notifications_enabled: on })}
        />
        <p className="mt-2">{PERMISSION[permission]}</p>
        <p className="mt-2 text-sm text-moss">
          Keep this tab open and pinned. The computer must be awake. A missed alert appears when you come back.
        </p>
        <div className="mt-4">
          {permission === 'default' && (
            <button className="button-main" onClick={allow}>
              Allow alerts
            </button>
          )}
          {permission === 'granted' && (
            <button className="button-quiet" onClick={testBrowser}>
              Send a test alert
            </button>
          )}
        </div>
      </Panel>

      <WifiPanel />

      <div role="status">{message && <p className="rounded-lg bg-sage-100 p-4 text-forest">{message}</p>}</div>
      {error && (
        <p role="alert" className="rounded-lg bg-clay-soft p-4 text-clay">
          {error}
        </p>
      )}
    </div>
  )
}
