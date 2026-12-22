import { useCallback, useEffect, useState } from 'react'
import { loadAccess, onSignedOut } from './api.js'
import App from './App.jsx'
import PinPage from './PinPage.jsx'

/** Shows the app, or the PIN page on a device that has not signed in. */
export default function Gate() {
  const [access, setAccess] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      setAccess(await loadAccess())
      setError('')
    } catch (problem) {
      setError(problem.message)
    }
  }, [])

  useEffect(() => {
    load()
    // A changed PIN signs this device out while the page is open.
    return onSignedOut(load)
  }, [load])

  if (access?.signed_in) return <App />
  return <PinPage open={access?.wifi_access === 'pin'} loading={!access && !error} error={error} onRetry={load} />
}
