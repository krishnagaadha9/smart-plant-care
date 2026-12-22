import { useState } from 'react'
import { cancelSnooze, snooze } from './api.js'
import { showTime } from './dates.js'
import { newId } from './device.js'

const HOURS = [1, 2, 3]

/** Warns when alerts cannot appear, and offers to be reminded later. */
export default function ReminderBar({ reminders, hasDuePlants }) {
  const { state, setState, permission, allow } = reminders
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (!state) return null

  async function change(action) {
    setBusy(true)
    setError('')
    try {
      setState(await action())
    } catch (problem) {
      setError(problem.message)
    }
    setBusy(false)
  }

  return (
    <>
      {state.notifications_enabled && permission !== 'granted' && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-clay-soft p-4 text-clay">
          <p>
            {permission === 'default' && 'Alerts are not allowed in this browser yet, so the daily alert cannot appear.'}
            {permission === 'denied' &&
              'This browser blocks alerts from the app. Click the icon left of the address, then allow notifications.'}
            {permission === 'unsupported' && 'This browser cannot show alerts. Use Chrome or Edge on your computer.'}
          </p>
          {permission === 'default' && (
            <button className="button-main" onClick={allow}>
              Allow alerts
            </button>
          )}
        </div>
      )}
      {hasDuePlants && (
        <div className="mb-8 flex flex-wrap items-center gap-3">
          {state.snoozed_until ? (
            <>
              <p>Next reminder at {showTime(state.snoozed_until)}.</p>
              <button className="button-quiet" disabled={busy} onClick={() => change(cancelSnooze)}>
                Cancel snooze
              </button>
            </>
          ) : (
            <>
              <p id="snooze-label">Not now? Remind me again in</p>
              <div role="group" aria-labelledby="snooze-label" className="flex flex-wrap gap-2">
                {HOURS.map((hours) => (
                  <button
                    key={hours}
                    className="button-quiet"
                    disabled={busy}
                    onClick={() => change(() => snooze(hours, newId()))}
                  >
                    {hours} {hours === 1 ? 'hour' : 'hours'}
                  </button>
                ))}
              </div>
            </>
          )}
          {error && (
            <p role="alert" className="text-clay">
              {error}
            </p>
          )}
        </div>
      )}
    </>
  )
}
