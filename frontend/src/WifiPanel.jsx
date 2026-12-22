import { useEffect, useState } from 'react'
import { closeToWifi, loadAccess, openToWifi } from './api.js'
import Panel from './Panel.jsx'

const STATE = {
  closed: 'Closed. Only this computer can open the app.',
  pin: 'Open with a PIN. Devices on the same Wi-Fi can use the app and change records and photos.',
  open: 'Open without a PIN. Anyone on the same Wi-Fi can use the app and change records and photos.',
}

/** Opens the app to other devices on the Wi-Fi, with a PIN or without. Shown only on the computer that runs it. */
export default function WifiPanel() {
  const [access, setAccess] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    loadAccess().then(setAccess, (problem) => setError(problem.message))
  }, [])

  async function change(action, done) {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      setAccess(await action())
      setMessage(done)
    } catch (problem) {
      setError(problem.message)
    }
    setBusy(false)
  }

  async function savePin(event) {
    event.preventDefault()
    const form = event.target
    await change(() => openToWifi(new FormData(form).get('pin')), 'PIN saved. Other devices must enter it once.')
    form.reset()
  }

  const state = access?.wifi_access
  const isOpen = state !== 'closed'

  return (
    <Panel title="Phones and other computers">
      {access && (
        <>
          <p className="mt-3">
            {STATE[state]}
          </p>
          {isOpen && access.addresses.length > 0 && (
            <>
              <p className="mt-4 font-medium">Type this in the other device’s browser:</p>
              <p className="mt-1 text-lg font-semibold break-all text-forest select-all">{access.addresses[0]}</p>
              {access.addresses[1] && (
                <p className="mt-2 text-sm text-moss">
                  If that does not open, use <span className="break-all select-all">{access.addresses[1]}</span>. This
                  one can change when the Wi-Fi restarts.
                </p>
              )}
            </>
          )}
          <form onSubmit={savePin} className="mt-4 flex flex-wrap items-end gap-3">
            <label className="font-medium">
              {state === 'pin' ? 'New PIN (6 numbers)' : 'PIN (6 numbers)'}
              <input
                name="pin"
                required
                inputMode="numeric"
                pattern="[0-9]{6}"
                maxLength={6}
                autoComplete="off"
                title="6 numbers"
                className="field font-normal"
              />
            </label>
            <button className={state === 'pin' ? 'button-quiet' : 'button-main'} disabled={busy}>
              {state === 'pin' ? 'Change PIN' : 'Open with this PIN'}
            </button>
          </form>
          <div className="mt-3 -ml-2 flex flex-wrap gap-x-4">
            {state !== 'open' && (
              <button
                type="button"
                className="button-text text-moss"
                disabled={busy}
                onClick={() => change(() => openToWifi(null), 'Open to everyone on the Wi-Fi.')}
              >
                Open without a PIN
              </button>
            )}
            {isOpen && (
              <button
                type="button"
                className="button-text text-clay"
                disabled={busy}
                onClick={() => change(closeToWifi, 'Closed to other devices.')}
              >
                Close to other devices
              </button>
            )}
          </div>
          <p className="mt-3 text-sm text-moss">
            This also applies on any other Wi-Fi this computer joins, so use a PIN or close access when you take it out. The daily alert appears only on this computer.
          </p>
        </>
      )}
      <div role="status">{message && <p className="mt-4 rounded-lg bg-sage-100 p-3 text-forest">{message}</p>}</div>
      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-clay-soft p-3 text-clay">
          {error}
        </p>
      )}
    </Panel>
  )
}
